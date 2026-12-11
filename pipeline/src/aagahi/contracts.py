"""Data contracts (pandera) and cleaning rules (DATASETS T-7, T-14). Bad data is counted, never silently kept.

Cleaning rules for station observations, in order:
1. drop values <= 0 or >= 2000 µg/m³ (impossible or filler values);
2. drop exact 999 / 985 / 1000 (analyser-cap fillers, T-1);
3. drop "stuck" runs: the same value 6 or more hours in a row (frozen instrument).
"""

from __future__ import annotations

import pandera.polars as pa
import polars as pl

UTC_DT = pl.Datetime("us", "UTC")
FILLERS = (985.0, 999.0, 1000.0)
STUCK_HOURS = 6

OBS = pa.DataFrameSchema(
    {
        "station_id": pa.Column(pl.Utf8),
        "pollutant": pa.Column(pl.Utf8, pa.Check.isin(["pm25", "pm10"])),
        "time_utc": pa.Column(UTC_DT),
        "value": pa.Column(pl.Float64, pa.Check.in_range(0, 2000, include_min=False, include_max=False)),
    },
    unique=["station_id", "pollutant", "time_utc"],
    strict=False,
)

CAMS = pa.DataFrameSchema(
    {
        "station_id": pa.Column(pl.Utf8),
        "time_utc": pa.Column(UTC_DT),
        # µg/m³ from Open-Meteo. A value below 0.001 would mean kg/m³ slipped through (T-14).
        "cams_pm25": pa.Column(pl.Float64, pa.Check.in_range(0.001, 5000), nullable=True),
        "cams_pm10": pa.Column(pl.Float64, pa.Check.in_range(0.001, 5000), nullable=True),
    },
    unique=["station_id", "time_utc"],
    strict=False,
)

WEATHER = pa.DataFrameSchema(
    {
        "station_id": pa.Column(pl.Utf8),
        "time_utc": pa.Column(UTC_DT),
        "temperature_2m": pa.Column(pl.Float64, pa.Check.in_range(-20, 55), nullable=True),
        "relative_humidity_2m": pa.Column(pl.Float64, pa.Check.in_range(0, 100), nullable=True),
        "wind_speed_10m": pa.Column(pl.Float64, pa.Check.in_range(0, 200), nullable=True),
        "shortwave_radiation": pa.Column(pl.Float64, pa.Check.in_range(0, 1500), nullable=True),
    },
    unique=["station_id", "time_utc"],
    strict=False,
)


def clean_observations(df: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """Apply the cleaning rules; return the clean frame and counts per rule."""
    n0 = df.height
    df = df.unique(["station_id", "pollutant", "time_utc"], keep="last").sort("station_id", "pollutant", "time_utc")
    n_dupes = n0 - df.height

    bad_range = (pl.col("value") <= 0) | (pl.col("value") >= 2000)
    filler = pl.col("value").is_in(FILLERS)
    n_range = df.filter(bad_range).height
    n_filler = df.filter(~bad_range & filler).height
    df = df.filter(~bad_range & ~filler)

    run_id = (pl.col("value") != pl.col("value").shift(1)).fill_null(True).cum_sum()
    df = df.with_columns(run_id.over("station_id", "pollutant").alias("_run"))
    df = df.with_columns(pl.len().over("station_id", "pollutant", "_run").alias("_run_len"))
    n_stuck = df.filter(pl.col("_run_len") >= STUCK_HOURS).height
    df = df.filter(pl.col("_run_len") < STUCK_HOURS).drop("_run", "_run_len")

    return df, {
        "duplicates": n_dupes,
        "out_of_range": n_range,
        "fillers": n_filler,
        "stuck": n_stuck,
        "kept": df.height,
    }


def validate(df: pl.DataFrame, schema: pa.DataFrameSchema) -> pl.DataFrame:
    """Raise pandera's SchemaError on any violation (lazy=True collects all of them)."""
    return schema.validate(df, lazy=True)
