"""CPCB Data Repository: raw 15-minute station files, one CSV per station per year (DATASETS S1, D-011).

Two plain JSON endpoints, no login (the website itself uses encrypted twins of the same endpoints):
    POST /caaqms-common/dataRepository/file-path            -> {"status": "success", "data": [{"filepath": ...}]}
    GET  /caaqms-common/dataRepository/download-excel-file?file_name=<filepath>   -> the CSV
Found by reading vayuayan 0.3.0 (MIT, github.com/saketlab/vayuayan) after our DevTools capture showed the
website's encrypted calls (OUTPUTS §3.3).

CPCB answers Indian IP addresses only (T1, OUTPUTS §2.3), so this runs on a laptop in India, not on GitHub Actions.

CSV facts (Anand Vihar 2024, OUTPUTS §3.3): a "Timestamp" column every 15 min plus 24 measurement columns with
units in their names; PM is measured hourly, so the four 15-min PM values of an hour are usually identical;
values are capped at 998 (T-1).
"""

from __future__ import annotations

import io
import logging
import re
import time

import polars as pl
import requests

from aagahi.config import Station
from aagahi.http import SourceError, make_session

log = logging.getLogger(__name__)

BASE = "https://airquality.cpcb.gov.in"
FILE_PATH_URL = f"{BASE}/caaqms-common/dataRepository/file-path"
DOWNLOAD_URL = f"{BASE}/caaqms-common/dataRepository/download-excel-file"


def download_candidates(filepath: str) -> list[tuple[str, dict | None]]:
    """Ways CPCB has served repository files (12 Dec 2026: the plain JSON download gave HTTP 404 from India).

    Tried in order by `probe`; the first one that returns a CSV is used for the whole backfill.
    """
    rel = filepath.lstrip("/")
    return [
        (DOWNLOAD_URL, {"file_name": filepath}),
        (DOWNLOAD_URL, {"file_name": rel}),
        (f"{BASE}/caaqms-common/dataRepository/download-file", {"file_name": filepath}),
        (f"{BASE}/dataRepository/download_file", {"file_name": rel}),  # legacy (Vonter fetch.py)
        (f"{BASE}/{rel}", None),  # static file under the site root
        (f"{BASE}/caaqms-common/{rel}", None),
    ]


JSON_HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}
IST = "Asia/Kolkata"

# CPCB column name -> our column name. Units are kept in the name where they are not µg/m³.
COLUMNS = {
    "PM2.5 (µg/m³)": "pm25",
    "PM10 (µg/m³)": "pm10",
    "NO (µg/m³)": "no",
    "NO2 (µg/m³)": "no2",
    "NOx (ppb)": "nox_ppb",
    "NH3 (µg/m³)": "nh3",
    "SO2 (µg/m³)": "so2",
    "CO (mg/m³)": "co_mg",
    "Ozone (µg/m³)": "o3",
    "Benzene (µg/m³)": "benzene",
    "Toluene (µg/m³)": "toluene",
    "Xylene (µg/m³)": "xylene",
    "AT (°C)": "temp_c",
    "RH (%)": "rh_pct",
    "WS (m/s)": "ws_ms",
    "WD (deg)": "wd_deg",
    "RF (mm)": "rain_mm",
    "SR (W/mt2)": "solar_wm2",
    "BP (mmHg)": "pressure_mmhg",
}


def payload_for(station: Station, year: int, frequency: str = "15M") -> dict:
    if not station.cpcb_id:
        raise ValueError(f"{station.id} has no cpcb_id")
    return {
        "station_id": station.cpcb_id,
        "station_name": station.cpcb_name,
        "state": station.cpcb_state,
        "city": station.cpcb_city,
        "year": str(year),
        "frequency": frequency,
        "dataType": "raw",
    }


def _post_json(session: requests.Session, url: str, payload: dict, tries: int = 3):
    """POST with a few retries (the shared retry adapter only retries GET)."""
    for attempt in range(1, tries + 1):
        try:
            r = session.post(url, json=payload, headers=JSON_HEADERS, timeout=(10, 60))
        except requests.RequestException as e:
            if attempt == tries:
                raise SourceError(f"{url}: {type(e).__name__}: {e}") from e
        else:
            if r.status_code == 204 or not r.content:
                return None  # CPCB: nothing matches the query
            if r.status_code == 200:
                return r.json()
            if attempt == tries or r.status_code < 500:
                raise SourceError(f"{url}: HTTP {r.status_code}: {r.text[:300]}")
        time.sleep(5 * attempt)
    return None


def file_entries(session: requests.Session, station: Station, year: int, frequency: str = "15M") -> list[dict]:
    """The repository files for one station-year ([] when CPCB has none)."""
    data = _post_json(session, FILE_PATH_URL, payload_for(station, year, frequency))
    if data is None:
        return []
    if not isinstance(data, dict) or data.get("status") != "success":
        raise SourceError(f"file-path: unexpected answer: {str(data)[:300]}")
    return [e for e in data.get("data") or [] if isinstance(e, dict) and e.get("filepath")]


def download(session: requests.Session, filepath: str, way: int = 0) -> bytes:
    url, params = download_candidates(filepath)[way]
    try:
        r = session.get(url, params=params, headers=JSON_HEADERS, timeout=(10, 300))
    except requests.RequestException as e:
        raise SourceError(f"download: {type(e).__name__}: {e}") from e
    if r.status_code != 200:
        raise SourceError(f"download: HTTP {r.status_code}: {r.text[:300]}")
    if not r.content.lstrip(b"\xef\xbb\xbf").startswith(b"Timestamp"):
        raise SourceError(f"download: not a CPCB CSV (starts with {r.content[:80]!r})")
    return r.content


def _slug(name: str) -> str:
    """'O Xylene (µg/m³)' -> 'o_xylene' (unmapped columns; units dropped, they are µg/m³ unless mapped)."""
    return re.sub(r"[^a-z0-9]+", "_", re.sub(r"\(.*?\)", "", name).lower()).strip("_")


def parse_raw_csv(content: bytes, station_id: str) -> pl.DataFrame:
    """CPCB raw CSV -> typed frame: station_id, time_ist, time_utc, then one Float64 column per measurement.

    Timestamps are read as Indian local time (IST, UTC+5:30). TO VERIFY in B1 against our OpenAQ archive:
    whether a timestamp marks the start or the end of its 15-minute period.
    """
    df = pl.read_csv(io.BytesIO(content), infer_schema_length=0, encoding="utf8-lossy")
    if "Timestamp" not in df.columns:
        raise SourceError(f"no Timestamp column: {df.columns[:5]}")
    rename = {c: COLUMNS.get(c, _slug(c)) for c in df.columns if c != "Timestamp"}
    values = [pl.col(c).cast(pl.Float64, strict=False).alias(n) for c, n in rename.items()]
    t = pl.col("Timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S", strict=False)
    out = df.select(t.alias("time_ist"), *values).filter(pl.col("time_ist").is_not_null())
    return out.with_columns(
        pl.lit(station_id).alias("station_id"),
        pl.col("time_ist").dt.replace_time_zone(IST).dt.convert_time_zone("UTC").alias("time_utc"),
    ).select("station_id", "time_ist", "time_utc", *rename.values())


def session() -> requests.Session:
    s = make_session()
    s.headers["Referer"] = f"{BASE}/ccr/repository/data"
    return s
