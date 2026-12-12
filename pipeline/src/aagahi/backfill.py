"""B1 history download: CPCB raw 15-minute files for every configured station and year.

Resumable: a station-year whose parquet already exists is skipped (except the current year, whose file still
grows). Every attempt is logged to manifest.csv, so missing years are visible, not silent.

Output (under --out):
    parquet/station=<id>/year=<yyyy>.parquet   one file per station-year (all measurement columns)
    csv/<cpcb_id>_<yyyy>.csv                    only with --keep-csv (about 3.5 MB each)
    manifest.csv                                station, year, status, rows, bytes, seconds, filepath, error
"""

from __future__ import annotations

import csv
import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from aagahi.config import CityConfig, Station
from aagahi.http import SourceError
from aagahi.sources import cpcb

log = logging.getLogger(__name__)

MANIFEST_FIELDS = ["station_id", "cpcb_id", "year", "status", "rows", "bytes", "seconds", "filepath", "error", "at"]


def parse_years(spec: str) -> list[int]:
    """'2017-2026' or '2024' or '2019,2024' -> sorted list of years."""
    years: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        years.update(range(int(a), int(b or a) + 1))
    return sorted(years)


def run_backfill(
    cfg: CityConfig,
    years: list[int],
    out: Path,
    only: list[str] | None = None,
    keep_csv: bool = False,
    pause_s: float = 1.0,
    echo: Callable[[str], None] = print,
    way: int = 0,
) -> dict[str, int]:
    stations: list[Station] = [s for s in cfg.stations if s.cpcb_id and (not only or s.id in only)]
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.csv"
    new_file = not manifest.exists()
    this_year = datetime.now(UTC).year
    counts: dict[str, int] = {}
    sess = cpcb.session()

    with manifest.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS)
        if new_file:
            w.writeheader()
        total = len(stations) * len(years)
        for i, (st, year) in enumerate(((s, y) for s in stations for y in years), start=1):
            target = out / "parquet" / f"station={st.id}" / f"year={year}.parquet"
            row = {
                "station_id": st.id,
                "cpcb_id": st.cpcb_id,
                "year": year,
                "rows": 0,
                "bytes": 0,
                "filepath": "",
                "error": "",
                "at": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            if target.exists() and year != this_year:
                counts["skipped_existing"] = counts.get("skipped_existing", 0) + 1
                continue
            t0 = time.monotonic()
            try:
                entries = cpcb.file_entries(sess, st, year)
                if not entries:
                    row["status"] = "no_file"
                else:
                    row["filepath"] = entries[0]["filepath"]
                    time.sleep(pause_s)
                    content = cpcb.download(sess, row["filepath"], way)
                    row["bytes"] = len(content)
                    df = cpcb.parse_raw_csv(content, st.id)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    df.write_parquet(target, compression="zstd")
                    if keep_csv:
                        (out / "csv").mkdir(exist_ok=True)
                        (out / "csv" / f"{st.cpcb_id}_{year}.csv").write_bytes(content)
                    row["rows"], row["status"] = df.height, "ok"
            except (SourceError, ValueError) as e:
                row["status"], row["error"] = "error", str(e)[:300]
            row["seconds"] = round(time.monotonic() - t0, 1)
            w.writerow(row)
            fh.flush()
            counts[row["status"]] = counts.get(row["status"], 0) + 1
            echo(
                f"[{i}/{total}] {st.id} {year}: {row['status']} {row['rows']} rows {row['bytes'] / 1e6:.1f} MB "
                f"{row['seconds']} s {row['error'][:80]}"
            )
            time.sleep(pause_s)
    return counts


def probe(cfg: CityConfig, station_id: str, year: int, echo: Callable[[str], None] = print) -> int | None:
    """One station-year, printing every step. Returns the index of the download way that works, or None.

    Run this first on a new machine or whenever CPCB changes its site.
    """
    st = next(s for s in cfg.stations if s.id == station_id)
    sess = cpcb.session()
    payload = cpcb.payload_for(st, year)
    echo(f"1. POST {cpcb.FILE_PATH_URL}\n   payload: {payload}")
    try:
        entries = cpcb.file_entries(sess, st, year)
    except SourceError as e:
        echo(f"   FAILED: {e}")
        return None
    echo(f"   answer: {len(entries)} file(s): {entries[:2]}")
    if not entries:
        return None
    fp = entries[0]["filepath"]
    echo("2. Download, trying each known way:")
    for way, (url, params) in enumerate(cpcb.download_candidates(fp)):
        echo(f"   way {way}: GET {url}" + (f" ?file_name={params['file_name']}" if params else ""))
        try:
            content = cpcb.download(sess, fp, way)
        except SourceError as e:
            echo(f"      no: {str(e)[:160]}")
            time.sleep(1)
            continue
        df = cpcb.parse_raw_csv(content, st.id)
        echo(
            f"      OK: {len(content) / 1e6:.1f} MB, {df.height} rows, {df['time_ist'].min()} -> {df['time_ist'].max()}"
        )
        echo(f"      PM2.5 non-empty: {df['pm25'].is_not_null().sum()} of {df.height}")
        echo(f"   => use --way {way}")
        return way
    echo("   None of the known ways worked (send this output to Claude).")
    return None
