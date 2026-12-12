"""History job on synthetic CPCB-like files with known answers (no network)."""

from datetime import datetime, timedelta

import polars as pl
import pytest

from aagahi import history as h


def write_station(root, station, start, days, value_fn):
    """15-min rows in IST with PM repeated within each hour (like real CPCB files)."""
    rows = []
    t = start
    for _ in range(days * 96):
        v = value_fn(t.replace(minute=0))
        rows.append((station, t, v, v * 1.6 if v is not None else None, 15.0, 70.0, 1.0, 180.0))
        t += timedelta(minutes=15)
    df = pl.DataFrame(
        rows,
        orient="row",
        schema={
            "station_id": pl.Utf8,
            "time_ist": pl.Datetime("us"),
            "pm25": pl.Float64,
            "pm10": pl.Float64,
            "temp_c": pl.Float64,
            "rh_pct": pl.Float64,
            "ws_ms": pl.Float64,
            "wd_deg": pl.Float64,
        },
    )
    p = root / f"station={station}" / f"year={start.year}.parquet"
    p.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(p)


@pytest.fixture
def archive(tmp_path):
    start = datetime(2024, 11, 1)
    # station a: PM2.5 = 100 + hour of day (repeats daily) -> diurnal baseline is perfect
    write_station(tmp_path, "a", start, 30, lambda t: 100.0 + t.hour)
    # station b: constant 200 except a 10-hour gap on day 3
    gap = (datetime(2024, 11, 3, 5), datetime(2024, 11, 3, 15))
    write_station(tmp_path, "b", start, 30, lambda t: None if gap[0] <= t < gap[1] else 200.0)
    return tmp_path


def test_hourly_and_coverage(archive):
    hourly = h.to_hourly(h.load_raw(archive))
    assert hourly.height == 2 * 30 * 24
    a0 = hourly.filter(pl.col("station_id") == "a").row(0, named=True)
    assert a0["pm25"] == 100.0 and a0["n_pm25"] == 4
    assert a0["time_utc"] == datetime(2024, 10, 31, 18, 30, tzinfo=a0["time_utc"].tzinfo)
    clean, counts = h.clean_hourly(hourly)
    # station b is constant -> its runs of identical hours are removed by the stuck rule (as designed)
    assert counts["pm25"]["stuck"] > 0
    cov = h.coverage(clean)
    assert cov.filter(pl.col("station_id") == "a")["hours"][0] == 720


def test_baselines_known_answers(archive):
    clean, _ = h.clean_hourly(h.to_hourly(h.load_raw(archive)))
    s = h.score_baselines(
        clean.filter(pl.col("station_id") == "a"), window=(datetime(2024, 11, 10).date(), datetime(2024, 11, 30).date())
    )
    get = {(r["lead_h"], r["model"]): r["mae"] for r in s.iter_rows(named=True)}
    assert get[(24, "diurnal")] == 0.0 and get[(72, "weekly")] == 0.0
    # persistence at lead 1 uses the value 4 h earlier: |hour - (hour-4)| = 4 except across midnight (20)
    assert get[(1, "persistence")] == pytest.approx((20 * 4 + 4 * 20) / 24, abs=0.1)


def test_timestamp_check_finds_the_shift(archive):
    clean, _ = h.clean_hourly(h.to_hourly(h.load_raw(archive)))
    a = clean.filter((pl.col("station_id") == "a") & (pl.col("pollutant") == "pm25"))
    openaq = a.with_columns(pl.col("time_utc") + pl.duration(hours=1))  # OpenAQ labels 1 h later
    res = {r["shift_h"]: r for r in h.timestamp_check(clean, openaq)}
    assert res[1]["mae"] == 0.0 and res[1]["exact_share"] == 1.0
    assert res[0]["mae"] > 0


def test_report_renders(archive):
    hourly = h.to_hourly(h.load_raw(archive))
    clean, counts = h.clean_hourly(hourly)
    md = h.report_markdown(h.coverage(clean), counts, [], h.score_baselines(clean), hourly.height)
    assert "## Baselines" in md and "| a |" in md
