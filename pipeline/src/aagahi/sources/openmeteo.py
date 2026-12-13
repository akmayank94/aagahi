"""Open-Meteo: pinned GFS weather (D-027, D-029) and live CAMS global PM (D-013), one call each for all stations.

Open-Meteo accepts comma-separated coordinates and returns one result object per location, in the same order.
Every row records the fetch time: with our own archive this becomes the as-issued record the old archives lack
(ROADMAP §0, DATASETS T-18).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import polars as pl

from aagahi.config import CityConfig
from aagahi.http import SourceError, get_json, make_session

log = logging.getLogger(__name__)

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
CAMS_VARS = {"pm2_5": "cams_pm25", "pm10": "cams_pm10"}


def _coords(cfg: CityConfig) -> dict:
    return {
        "latitude": ",".join(f"{s.lat:.4f}" for s in cfg.stations),
        "longitude": ",".join(f"{s.lon:.4f}" for s in cfg.stations),
    }


def to_frame(payload, cfg: CityConfig, rename: dict[str, str], source: str) -> pl.DataFrame:
    """Turn a (multi-)location Open-Meteo response into rows: station_id, time_utc, <variables>."""
    results = payload if isinstance(payload, list) else [payload]
    if len(results) != len(cfg.stations):
        raise SourceError(f"{source}: expected {len(cfg.stations)} locations, got {len(results)}")
    fetched_at = datetime.now(UTC)
    frames = []
    for station, res in zip(cfg.stations, results, strict=True):
        hourly = res.get("hourly") or {}
        times = hourly.get("time") or []
        cols = {"time_utc": times}
        for src, dst in rename.items():
            vals = hourly.get(src)
            cols[dst] = [None] * len(times) if vals is None else vals
        frames.append(
            pl.DataFrame(cols, schema_overrides={dst: pl.Float64 for dst in rename.values()}).with_columns(
                pl.lit(station.id).alias("station_id")
            )
        )
    df = pl.concat(frames, how="vertical")
    return df.with_columns(
        pl.col("time_utc").str.to_datetime("%Y-%m-%dT%H:%M", time_zone="UTC"),
        pl.lit(fetched_at).dt.replace_time_zone("UTC").alias("fetched_at"),
        pl.lit(source).alias("source"),
    ).select(["station_id", "time_utc", *rename.values(), "fetched_at", "source"])


def fetch_weather(cfg: CityConfig) -> pl.DataFrame:
    params = {
        **_coords(cfg),
        "hourly": ",".join(cfg.weather_variables),
        "models": cfg.weather_model,
        "timezone": "GMT",
        "past_days": 1,
        "forecast_days": 4,
    }
    payload = get_json(make_session(), WEATHER_URL, params=params)
    df = to_frame(payload, cfg, {v: v for v in cfg.weather_variables}, f"open-meteo:{cfg.weather_model}")
    log.info("weather: %d rows", df.height)
    return df


def fetch_cams(cfg: CityConfig) -> pl.DataFrame:
    params = {
        **_coords(cfg),
        "hourly": ",".join(CAMS_VARS),
        "domains": "cams_global",  # pinned: never let the API switch to a regional model
        "timezone": "GMT",
        "past_days": 7,  # D-032: 7 days of CAMS to compare with observations
        "forecast_days": 4,
    }
    payload = get_json(make_session(), AIR_URL, params=params)
    df = to_frame(payload, cfg, CAMS_VARS, "open-meteo:cams_global")
    log.info("cams: %d rows", df.height)
    return df
