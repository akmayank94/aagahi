"""OpenAQ v3: live hourly PM2.5 / PM10 for the configured agency stations (D-011).

Two steps per run:
1. One `/v3/locations` call over the city's station box (D-034) maps each configured location to its pm25/pm10 sensors.
2. `/v3/sensors/{id}/hours` for the last `hours_back` hours (7 days + 2 h, for the D-032 ratio), per sensor
   (about 112 calls, rate-limited; one page each).

Each row keeps the hour start (UTC) and the fetch time, so the real arrival delay can be measured (D-028, M7).
"""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime, timedelta

import polars as pl

from aagahi.config import CityConfig
from aagahi.http import RateLimiter, SourceError, get_json, make_session

log = logging.getLogger(__name__)

BASE = "https://api.openaq.org/v3"
POLLUTANTS = {"pm25": "pm25", "pm10": "pm10"}  # OpenAQ parameter name -> our name
OBS_SCHEMA = {
    "station_id": pl.Utf8,
    "pollutant": pl.Utf8,
    "time_utc": pl.Datetime("us", "UTC"),
    "value": pl.Float64,
    "coverage_pct": pl.Float64,
    "sensor_id": pl.Int64,
    "fetched_at": pl.Datetime("us", "UTC"),
    "source": pl.Utf8,
}


def _parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def sensor_map(locations_payload: dict, wanted_ids: set[int]) -> dict[int, dict[str, int]]:
    """{openaq location id: {"pm25": sensor_id, "pm10": sensor_id}} for the locations we track."""
    out: dict[int, dict[str, int]] = {}
    for loc in locations_payload.get("results", []):
        if loc.get("id") not in wanted_ids:
            continue
        for s in loc.get("sensors", []):
            name = (s.get("parameter") or {}).get("name")
            if name in POLLUTANTS:
                out.setdefault(loc["id"], {})[POLLUTANTS[name]] = s["id"]
    return out


def parse_hours(payload: dict) -> list[tuple[datetime, float, float | None]]:
    """(hour start UTC, mean value, coverage %) from a `/sensors/{id}/hours` response."""
    rows = []
    for item in payload.get("results", []):
        period = item.get("period") or {}
        start = _parse_ts((period.get("datetimeFrom") or {}).get("utc"))
        value = item.get("value")
        if start is None or value is None:
            continue
        cov = (item.get("coverage") or {}).get("percentCoverage")
        rows.append((start, float(value), None if cov is None else float(cov)))
    return rows


def _bbox(cfg: CityConfig) -> str:
    b = cfg.raw.get("station_area") or cfg.raw["bbox"]
    return f"{b['west']},{b['south']},{b['east']},{b['north']}"


def fetch_observations(cfg: CityConfig, now: datetime, hours_back: int = 170) -> tuple[pl.DataFrame, dict]:
    """Hourly observations for every configured station. Returns (rows, report)."""
    key = os.environ.get("OPENAQ_API_KEY")
    if not key:
        raise SourceError("OPENAQ_API_KEY is not set")
    session, headers, limiter = make_session(), {"X-API-Key": key}, RateLimiter(per_minute=55)

    locs = get_json(
        session,
        f"{BASE}/locations",
        headers=headers,
        limiter=limiter,
        params={"bbox": _bbox(cfg), "limit": 1000},
    )
    by_openaq = {s.openaq_id: s for s in cfg.stations if s.openaq_id is not None}
    sensors = sensor_map(locs, set(by_openaq))

    start = (now - timedelta(hours=hours_back)).replace(minute=0, second=0, microsecond=0)
    fetched_at = datetime.now(UTC)
    rows, failures = [], []
    for loc_id, by_pol in sensors.items():
        station = by_openaq[loc_id]
        for pollutant, sensor_id in by_pol.items():
            try:
                payload = get_json(
                    session,
                    f"{BASE}/sensors/{sensor_id}/hours",
                    headers=headers,
                    limiter=limiter,
                    params={"datetime_from": start.isoformat(), "datetime_to": now.isoformat(), "limit": 1000},
                )
            except SourceError as e:
                failures.append(f"{station.id}/{pollutant}: {e}"[:200])
                continue
            for t, v, cov in parse_hours(payload):
                rows.append((station.id, pollutant, t, v, cov, sensor_id, fetched_at, "openaq"))

    df = pl.DataFrame(rows, schema=OBS_SCHEMA, orient="row")
    report = {
        "stations_configured": len(cfg.stations),
        "stations_with_sensors": len(sensors),
        "stations_missing_sensors": sorted(s.id for i, s in by_openaq.items() if i not in sensors),
        "sensor_calls_failed": len(failures),
        "failures_sample": failures[:5],
        "rows": df.height,
    }
    log.info("openaq: %s", report)
    return df, report
