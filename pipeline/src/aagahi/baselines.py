"""v0.1 forecasts: the baselines every model must later beat (D-021, M1), published honestly as baselines (D-030).

- `persistence`: the latest valid hourly observation, held flat for 72 hours.
- `cams_raw`: the CAMS global forecast at the station's coordinates (Open-Meteo interpolation), as fetched now.
- `cams_ratio`: cams_raw x the station's obs/CAMS ratio over the last 7 days (D-032, the v0.1 headline).
  Validation winter 2024-25: bias -62 -> -2.5 µg/m³, 24 h MAE 76.2 -> 61.7, best of all baselines (OUTPUTS §3.6).

Both are written to the forecast archive every hour, so they can be scored prospectively later.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import polars as pl

from aagahi.aqi import CATEGORIES, aqi_from
from aagahi.contracts import UTC_DT

IST = "Asia/Kolkata"
MAX_PERSISTENCE_AGE_H = 12  # older than this, persistence is not issued for that station
MIN_HOURS_FOR_24H = 16  # CPCB: a 24-hour average needs at least 16 hourly values


def issue_hour(now: datetime) -> datetime:
    return now.replace(minute=0, second=0, microsecond=0)


def latest_obs(obs: pl.DataFrame) -> pl.DataFrame:
    """Latest valid value per station and pollutant."""
    return (
        obs.sort("time_utc")
        .group_by("station_id", "pollutant")
        .agg(pl.col("time_utc").last().alias("obs_time"), pl.col("value").last().alias("obs_value"))
    )


def persistence(obs: pl.DataFrame, issued: datetime, horizon: int = 72) -> pl.DataFrame:
    last = latest_obs(obs).filter(
        pl.col("obs_time") >= pl.lit(issued - timedelta(hours=MAX_PERSISTENCE_AGE_H)).cast(UTC_DT)
    )
    leads = pl.DataFrame({"lead_h": list(range(1, horizon + 1))}, schema={"lead_h": pl.Int32})
    return (
        last.join(leads, how="cross")
        .with_columns(
            (pl.lit(issued).cast(UTC_DT) + pl.duration(hours=pl.col("lead_h"))).alias("valid_time"),
            pl.col("obs_value").alias("value"),
            pl.lit("persistence").alias("model"),
        )
        .select("station_id", "pollutant", "valid_time", "lead_h", "model", "value")
    )


def cams_raw(cams: pl.DataFrame, issued: datetime, horizon: int = 72) -> pl.DataFrame:
    issued_l = pl.lit(issued).cast(UTC_DT)
    long = cams.unpivot(
        index=["station_id", "time_utc"],
        on=["cams_pm25", "cams_pm10"],
        variable_name="var",
        value_name="value",
    ).with_columns(pl.col("var").str.replace("cams_", "").alias("pollutant"))
    return (
        long.with_columns(((pl.col("time_utc") - issued_l).dt.total_hours()).cast(pl.Int32).alias("lead_h"))
        .filter(pl.col("lead_h").is_between(1, horizon) & pl.col("value").is_not_null())
        .rename({"time_utc": "valid_time"})
        .with_columns(pl.lit("cams_raw").alias("model"))
        .select("station_id", "pollutant", "valid_time", "lead_h", "model", "value")
    )


RATIO_HOURS = 168
RATIO_MIN_PAIRS = 24
RATIO_CLIP = (0.5, 4.0)


def station_ratios(obs: pl.DataFrame, cams: pl.DataFrame, issued: datetime) -> pl.DataFrame:
    """obs/CAMS ratio per station and pollutant over the last 7 days (D-032).

    CAMS values are at :00 UTC; OpenAQ hours for Indian stations start at :30 UTC (IST hours), so the CAMS value
    at 18:00 UTC is paired with the hour 17:30-18:30 UTC (same rule as the validation score). A station needs
    >= 24 pairs; otherwise it gets the median ratio of the other stations (source "city"), or 1.0 ("none").
    Ratios are clipped to RATIO_CLIP.
    """
    since = pl.lit(issued - timedelta(hours=RATIO_HOURS)).cast(UTC_DT)
    long = cams.unpivot(
        index=["station_id", "time_utc"], on=["cams_pm25", "cams_pm10"], variable_name="var", value_name="cams"
    ).with_columns(
        pl.col("var").str.replace("cams_", "").alias("pollutant"),
        (pl.col("time_utc") - pl.duration(minutes=30)).alias("time_utc"),
    )
    j = (
        obs.filter(pl.col("time_utc") >= since)
        .join(long, on=["station_id", "pollutant", "time_utc"])
        .drop_nulls("cams")
    )
    per = j.group_by("station_id", "pollutant").agg(
        pl.col("value").sum().alias("so"), pl.col("cams").sum().alias("sc"), pl.len().alias("pairs")
    )
    per = per.filter((pl.col("pairs") >= RATIO_MIN_PAIRS) & (pl.col("sc") > 0)).with_columns(
        (pl.col("so") / pl.col("sc")).clip(*RATIO_CLIP).alias("ratio"), pl.lit("station").alias("source")
    )
    stations = cams.select("station_id").unique()
    rows = []
    for pol in ("pm25", "pm10"):
        own = per.filter(pl.col("pollutant") == pol).select("station_id", "ratio", "pairs", "source")
        city = own["ratio"].median() if own.height else None
        rest = stations.join(own, on="station_id", how="anti").with_columns(
            pl.lit(city if city is not None else 1.0).alias("ratio"),
            pl.lit(0, pl.UInt32).alias("pairs"),
            pl.lit("city" if city is not None else "none").alias("source"),
        )
        rows.append(
            pl.concat([own.with_columns(pl.col("pairs").cast(pl.UInt32)), rest]).with_columns(
                pl.lit(pol).alias("pollutant")
            )
        )
    return pl.concat(rows).select("station_id", "pollutant", "ratio", "pairs", "source").sort("station_id", "pollutant")


def build_forecasts(
    obs: pl.DataFrame, cams: pl.DataFrame | None, issued: datetime, ratios: pl.DataFrame | None = None
) -> pl.DataFrame:
    parts = [persistence(obs, issued)] if obs.height else []
    if cams is not None and cams.height:
        raw = cams_raw(cams, issued)
        parts.append(raw)
        if ratios is not None and ratios.height:
            parts.append(
                raw.join(ratios.select("station_id", "pollutant", "ratio"), on=["station_id", "pollutant"])
                .with_columns((pl.col("value") * pl.col("ratio")).alias("value"), pl.lit("cams_ratio").alias("model"))
                .select(raw.columns)
            )
    if not parts:
        return pl.DataFrame(
            schema={
                "station_id": pl.Utf8,
                "pollutant": pl.Utf8,
                "valid_time": UTC_DT,
                "lead_h": pl.Int32,
                "model": pl.Utf8,
                "value": pl.Float64,
                "issued_at": UTC_DT,
            }
        )
    return pl.concat(parts).with_columns(pl.lit(issued).cast(UTC_DT).alias("issued_at"))


def observed_24h(obs: pl.DataFrame, issued: datetime) -> pl.DataFrame:
    """24-hour mean per station/pollutant over the last 24 hours, only if >= 16 hours are present (CPCB rule)."""
    since = pl.lit(issued - timedelta(hours=24)).cast(UTC_DT)
    return (
        obs.filter(pl.col("time_utc") >= since)
        .group_by("station_id", "pollutant")
        .agg(pl.col("value").mean().alias("mean_24h"), pl.len().alias("hours"))
        .filter(pl.col("hours") >= MIN_HOURS_FOR_24H)
    )


def daily_aqi(fc: pl.DataFrame, model: str, issued: datetime, days: int = 3) -> pl.DataFrame:
    """PM-based AQI per station for today/tomorrow/day after (IST calendar days), from daily mean forecasts.

    A day needs at least 16 forecast hours, so "today" may be missing late in the evening.
    """
    sub = fc.filter(pl.col("model") == model).with_columns(
        pl.col("valid_time").dt.convert_time_zone(IST).dt.date().alias("date_ist")
    )
    daily = (
        sub.group_by("station_id", "date_ist", "pollutant")
        .agg(pl.col("value").mean().alias("mean"), pl.len().alias("hours"))
        .filter(pl.col("hours") >= MIN_HOURS_FOR_24H)
        .pivot(on="pollutant", index=["station_id", "date_ist"], values="mean")
        .sort("station_id", "date_ist")
    )
    rows = []
    for r in daily.iter_rows(named=True):
        pm25, pm10 = r.get("pm25"), r.get("pm10")
        if pm25 is None and pm10 is None:
            continue
        s = aqi_from(pm25=pm25, pm10=pm10)
        rows.append(
            {
                "station_id": r["station_id"],
                "date_ist": r["date_ist"],
                "aqi": s.aqi,
                "category": s.category,
                "driver": s.pollutant,
                "pm25": pm25,
                "pm10": pm10,
            }
        )
    out = pl.DataFrame(
        rows,
        schema={
            "station_id": pl.Utf8,
            "date_ist": pl.Date,
            "aqi": pl.Int64,
            "category": pl.Enum(CATEGORIES),
            "driver": pl.Utf8,
            "pm25": pl.Float64,
            "pm10": pl.Float64,
        },
    )
    return out.group_by("station_id", maintain_order=True).head(days)
