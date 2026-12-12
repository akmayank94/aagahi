"""B1: turn the CPCB 15-minute archive into clean hourly data, measure coverage, check timestamps, score baselines.

Steps (all on GitHub Actions; reads and writes the HF dataset `<ns>/aagahi-data`):
1. hourly: mean of the 15-min values in each IST hour (PM is hourly inside 15-min files, T-20), with the count
   of valid slots; then the hourly cleaning rules of contracts.clean_observations (range, fillers, stuck runs).
2. coverage: share of hours with a valid PM2.5 value, per station and year.
3. timestamp check: CPCB hourly vs our live OpenAQ archive for the hours both have, at shifts -2..+2 h.
   The shift with (near) zero difference tells how CPCB labels its periods.
4. baselines on the VALIDATION winter only (2024-11-01 .. 2025-02-28 IST); the 2025-26 winter is the held-out
   test (D-006, M4) and is not touched here. Issue times every hour; the latest usable observation is
   DELAY_H hours before issue (D-028: data arrives ~170 min late).
     persistence  pred(v) = obs(v - h - DELAY_H)
     diurnal      pred(v) = obs(v - 24k), smallest k with 24k >= h + DELAY_H  (same hour, latest usable day)
     weekly       pred(v) = obs(v - 168)                                       (same hour last week)
   Scored as MAE in µg/m³ of hourly PM2.5 at leads 1, 6, 12, 24, 48, 72 h.
"""

from __future__ import annotations

import json
import logging
import math
from datetime import date
from pathlib import Path

import polars as pl

from aagahi.contracts import clean_observations

log = logging.getLogger(__name__)

IST = "Asia/Kolkata"
DELAY_H = 3  # 170 min rounded up to whole hours: the hour that ended < 3 h ago is not yet available
LEADS = (1, 6, 12, 24, 48, 72)
VALIDATION = (date(2024, 11, 1), date(2025, 2, 28))  # IST dates, inclusive
KEEP = ["pm25", "pm10", "temp_c", "rh_pct", "ws_ms", "wd_deg"]


def load_raw(parquet_root: Path) -> pl.LazyFrame:
    """All station-year files under parquet/station=*/year=*.parquet, only the columns we use."""
    files = sorted(parquet_root.glob("station=*/year=*.parquet"))
    if not files:
        raise FileNotFoundError(f"no parquet files under {parquet_root}")
    frames = []
    for f in files:
        lf = pl.scan_parquet(f)
        cols = lf.collect_schema().names()
        frames.append(
            lf.select(
                "station_id",
                "time_ist",
                *[pl.col(c) if c in cols else pl.lit(None, pl.Float64).alias(c) for c in KEEP],
            )
        )
    return pl.concat(frames, how="vertical_relaxed")


def to_hourly(raw: pl.LazyFrame) -> pl.DataFrame:
    """15-min -> hourly means per station and IST hour, with n_pm25 = valid 15-min PM2.5 slots in the hour."""
    return (
        raw.with_columns(pl.col("time_ist").dt.truncate("1h").alias("hour_ist"))
        .group_by("station_id", "hour_ist")
        .agg(
            *[pl.col(c).mean() for c in KEEP],
            pl.col("pm25").is_not_null().sum().alias("n_pm25"),
            pl.col("pm10").is_not_null().sum().alias("n_pm10"),
        )
        .with_columns(pl.col("hour_ist").dt.replace_time_zone(IST).dt.convert_time_zone("UTC").alias("time_utc"))
        .sort("station_id", "hour_ist")
        .collect()
    )


def clean_hourly(hourly: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """Apply the hourly cleaning rules to PM2.5 and PM10 separately; return a long frame + counts."""
    out, counts = [], {}
    for pol in ("pm25", "pm10"):
        long = hourly.select(
            "station_id", "time_utc", pl.lit(pol).alias("pollutant"), pl.col(pol).alias("value")
        ).drop_nulls("value")
        clean, c = clean_observations(long)
        counts[pol] = c
        out.append(clean)
    return pl.concat(out), counts


def coverage(clean: pl.DataFrame) -> pl.DataFrame:
    """Share of hours with a valid PM2.5 value per station and year (IST year)."""
    pm = clean.filter(pl.col("pollutant") == "pm25").with_columns(
        pl.col("time_utc").dt.convert_time_zone(IST).dt.year().alias("year")
    )
    hours = pm.group_by("station_id", "year").agg(pl.len().alias("hours"))
    return hours.with_columns(
        (pl.col("hours") / pl.col("year").map_elements(lambda y: 8784 if y % 4 == 0 else 8760, pl.Int64) * 100)
        .round(1)
        .alias("pct")
    ).sort("station_id", "year")


def timestamp_check(cpcb_clean: pl.DataFrame, openaq_obs: pl.DataFrame) -> list[dict]:
    """Mean |CPCB - OpenAQ| PM2.5 for shifts of the CPCB clock by -2..+2 hours, on the hours both have."""
    a = cpcb_clean.filter(pl.col("pollutant") == "pm25").select("station_id", "time_utc", pl.col("value").alias("c"))
    b = (
        openaq_obs.filter(pl.col("pollutant") == "pm25")
        .unique(["station_id", "time_utc"], keep="last")
        .select("station_id", "time_utc", pl.col("value").alias("o"))
    )
    res = []
    for shift in range(-2, 3):
        j = a.with_columns(pl.col("time_utc") + pl.duration(hours=shift)).join(b, on=["station_id", "time_utc"])
        if j.height:
            d = (j["c"] - j["o"]).abs()
            res.append(
                {
                    "shift_h": shift,
                    "pairs": j.height,
                    "mae": round(d.mean(), 2),
                    "exact_share": round((d < 0.51).mean(), 3),
                }
            )
    return res


def _grid(clean: pl.DataFrame, pollutant: str) -> pl.DataFrame:
    """Complete hourly grid per station (missing hours = null), for shift-based baselines."""
    s = clean.filter(pl.col("pollutant") == pollutant).select("station_id", "time_utc", "value")
    bounds = s.group_by("station_id").agg(pl.col("time_utc").min().alias("t0"), pl.col("time_utc").max().alias("t1"))
    grid = bounds.select(
        "station_id", pl.datetime_ranges("t0", "t1", interval="1h", time_zone="UTC").alias("time_utc")
    ).explode("time_utc")
    return grid.join(s, on=["station_id", "time_utc"], how="left").sort("station_id", "time_utc")


def score_baselines(clean: pl.DataFrame, window=VALIDATION, pollutant: str = "pm25") -> pl.DataFrame:
    """MAE of each baseline by lead on the window (IST dates), pooled over stations and valid times."""
    g = _grid(clean, pollutant)
    rows = []
    for h in LEADS:
        k = math.ceil((h + DELAY_H) / 24)
        preds = g.with_columns(
            pl.col("value").shift(h + DELAY_H).over("station_id").alias("persistence"),
            pl.col("value").shift(24 * k).over("station_id").alias("diurnal"),
            pl.col("value").shift(168).over("station_id").alias("weekly"),
        )
        d = pl.col("time_utc").dt.convert_time_zone(IST).dt.date()
        win = preds.filter(d.is_between(*window) & pl.col("value").is_not_null())
        for m in ("persistence", "diurnal", "weekly"):
            ok = win.filter(pl.col(m).is_not_null())
            rows.append(
                {
                    "lead_h": h,
                    "model": m,
                    "n": ok.height,
                    "mae": round((ok["value"] - ok[m]).abs().mean(), 1) if ok.height else None,
                }
            )
    return pl.DataFrame(rows)


def report_markdown(cov: pl.DataFrame, counts: dict, ts: list[dict], scores: pl.DataFrame, n_hourly: int) -> str:
    piv = cov.pivot(on="year", index="station_id", values="pct").sort("station_id")
    years = [c for c in piv.columns if c != "station_id"]
    lines = [
        "# B1 history report",
        "",
        f"Hourly rows built: {n_hourly:,}",
        "",
        "## Cleaning (hourly)",
        "",
        "```",
        json.dumps(counts, indent=1),
        "```",
        "",
        "## Timestamp check (CPCB shifted vs OpenAQ live archive, PM2.5)",
        "",
    ]
    lines += ["| shift (h) | pairs | MAE | share within 0.5 |", "|---|---|---|---|"]
    lines += [f"| {r['shift_h']} | {r['pairs']} | {r['mae']} | {r['exact_share']} |" for r in ts] or [
        "| none | 0 | | |"
    ]
    lines += ["", f"## Baselines, validation winter {VALIDATION[0]}..{VALIDATION[1]} (hourly PM2.5, MAE µg/m³)", ""]
    sp = scores.pivot(on="model", index="lead_h", values="mae").sort("lead_h")
    lines += ["| lead (h) | " + " | ".join(sp.columns[1:]) + " |", "|---" * len(sp.columns) + "|"]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in sp.iter_rows()]
    lines += ["", "## PM2.5 coverage (% of hours with a valid value)", ""]
    lines += ["| station | " + " | ".join(years) + " |", "|---" * (len(years) + 1) + "|"]
    for r in piv.iter_rows(named=True):
        lines.append(
            f"| {r['station_id']} | " + " | ".join("" if r[y] is None else f"{r[y]:.0f}" for y in years) + " |"
        )
    return "\n".join(lines) + "\n"


CAMS_AVAILABLE_AFTER_H = 12  # assumption: a 00 UTC CAMS run is usable from 12 UTC (to verify; conservative)


def score_cams(cams: pl.DataFrame, clean: pl.DataFrame, window=VALIDATION, avail_h: int = CAMS_AVAILABLE_AFTER_H):
    """MAE and mean bias of raw CAMS PM2.5 (as issued) against CPCB hourly PM2.5 on the validation window.

    CAMS values are instantaneous at :00 UTC; CPCB hours start at :30 UTC (IST hours), so a CAMS value at
    18:00 UTC is compared with the CPCB hour 17:30-18:30 UTC. `op_lead_h` = hours ahead of the moment the run
    could actually be used (run time + avail_h), comparable to the leads of the other baselines.
    """
    obs = clean.filter(pl.col("pollutant") == "pm25").select("station_id", "time_utc", pl.col("value").alias("obs"))
    j = cams.with_columns((pl.col("valid_utc") - pl.duration(minutes=30)).alias("time_utc")).join(
        obs, on=["station_id", "time_utc"]
    )
    d = pl.col("valid_utc").dt.convert_time_zone(IST).dt.date()
    j = j.filter(d.is_between(*window)).with_columns((pl.col("lead_h") - avail_h).alias("op_lead_h"))
    return (
        j.group_by("lead_h", "op_lead_h")
        .agg(
            pl.len().alias("n"),
            (pl.col("cams_pm25") - pl.col("obs")).abs().mean().round(1).alias("mae"),
            (pl.col("cams_pm25") - pl.col("obs")).mean().round(1).alias("bias"),
            pl.col("obs").mean().round(1).alias("obs_mean"),
            pl.col("cams_pm25").mean().round(1).alias("cams_mean"),
        )
        .sort("lead_h")
    )


RATIO_DAYS = 7
RATIO_CLIP = (0.5, 4.0)


def cams_pairs(cams: pl.DataFrame, clean: pl.DataFrame) -> pl.DataFrame:
    """CAMS rows joined to the CPCB hour around each CAMS valid time (CAMS :00 UTC <-> CPCB hour from :30)."""
    obs = clean.filter(pl.col("pollutant") == "pm25").select("station_id", "time_utc", pl.col("value").alias("obs"))
    return cams.with_columns((pl.col("valid_utc") - pl.duration(minutes=30)).alias("time_utc")).join(
        obs, on=["station_id", "time_utc"]
    )


def add_ratio_correction(pairs: pl.DataFrame, cams: pl.DataFrame) -> pl.DataFrame:
    """cams_ratio = CAMS x (station's obs/CAMS ratio over the previous RATIO_DAYS runs, fresh leads 0-21 h).

    Uses only runs r-7..r-1 whose valid times end by r + 21 h - 1 day < r + 9 h, i.e. before a run issued at
    r + 12 h could be used with a 3 h data delay: no look-ahead. Ratio clipped to RATIO_CLIP.
    """
    daily = (
        pairs.filter(pl.col("lead_h") <= 21)
        .group_by("station_id", "run_utc")
        .agg(pl.col("obs").sum().alias("so"), pl.col("cams_pm25").sum().alias("sc"), pl.len().alias("k"))
        .sort("station_id", "run_utc")
    )
    runs = cams.select("station_id", "run_utc").unique().sort("station_id", "run_utc")
    full = runs.join(daily, on=["station_id", "run_utc"], how="left").fill_null(0)
    roll = full.with_columns(
        *[
            pl.col(c).rolling_sum(RATIO_DAYS, min_samples=1).shift(1).over("station_id").alias(c + "_7")
            for c in ("so", "sc", "k")
        ]
    ).with_columns(
        pl.when((pl.col("k_7") >= 8) & (pl.col("sc_7") > 0))
        .then((pl.col("so_7") / pl.col("sc_7")).clip(*RATIO_CLIP))
        .otherwise(None)
        .alias("ratio")
    )
    return pairs.join(
        roll.select("station_id", "run_utc", "ratio"), on=["station_id", "run_utc"], how="left"
    ).with_columns((pl.col("cams_pm25") * pl.col("ratio")).alias("cams_ratio"))


def score_cams_fair(
    pairs: pl.DataFrame, window=VALIDATION, avail_h: int = CAMS_AVAILABLE_AFTER_H, leads=(6, 12, 24, 48, 72)
) -> pl.DataFrame:
    """Fair MAE at forecast horizon h for a product issued every hour: pool the CAMS leads that serve horizon h
    across all issue hours of a run's usable day, i.e. leads h+avail_h .. h+avail_h+21 (3-hourly), so every
    time of day is included exactly like in the hourly baselines. Only pairs where cams_ratio exists are used,
    so raw and corrected are scored on the same rows.
    """
    d = pl.col("valid_utc").dt.convert_time_zone(IST).dt.date()
    p = pairs.filter(d.is_between(*window) & pl.col("cams_ratio").is_not_null())
    rows = []
    for h in leads:
        s = p.filter(pl.col("lead_h").is_between(h + avail_h, h + avail_h + 21))
        rows.append(
            {
                "lead_h": h,
                "n": s.height,
                "cams_raw_mae": round((s["cams_pm25"] - s["obs"]).abs().mean(), 1) if s.height else None,
                "cams_raw_bias": round((s["cams_pm25"] - s["obs"]).mean(), 1) if s.height else None,
                "cams_ratio_mae": round((s["cams_ratio"] - s["obs"]).abs().mean(), 1) if s.height else None,
                "cams_ratio_bias": round((s["cams_ratio"] - s["obs"]).mean(), 1) if s.height else None,
            }
        )
    return pl.DataFrame(rows)
