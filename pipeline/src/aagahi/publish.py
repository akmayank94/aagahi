"""Build the small JSON files the website and the agent read (D-016: one source of truth for both).

latest/status.json         run health, data ages, which sources worked (M7 banner)
latest/stations.json       every station: current 24-h AQI + the next days' forecast AQI
latest/forecast/<id>.json  hourly detail for one station: observed last 26 h + 72 h forecasts
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import polars as pl

from aagahi import __version__
from aagahi.aqi import aqi_from
from aagahi.baselines import daily_aqi, latest_obs, observed_24h
from aagahi.config import CityConfig

HEADLINE_MODEL = "cams_ratio"  # D-032
HEADLINE_LABEL = (
    "Baseline forecast: the CAMS global model, adjusted to this station's readings over the last 7 days. "
    "Aagahi's own model is in training."
)


def iso(t: datetime | None) -> str | None:
    if t is None:
        return None
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _r(x: float | None, nd: int = 1) -> float | None:
    return None if x is None else round(float(x), nd)


OBSERVED_HOURS_PUBLISHED = 48


def build_payloads(
    cfg: CityConfig,
    obs: pl.DataFrame,
    fc: pl.DataFrame,
    issued: datetime,
    now: datetime,
    report: dict,
    ratios: pl.DataFrame | None = None,
) -> dict[str, dict]:
    """Return {relative path: JSON-able dict}."""
    ratio_by = (
        {(r["station_id"], r["pollutant"]): r for r in ratios.iter_rows(named=True)} if ratios is not None else {}
    )
    latest = {(r["station_id"], r["pollutant"]): r for r in latest_obs(obs).iter_rows(named=True)} if obs.height else {}
    o24 = {(r["station_id"], r["pollutant"]): r["mean_24h"] for r in observed_24h(obs, issued).iter_rows(named=True)}
    days = daily_aqi(fc, HEADLINE_MODEL, issued) if fc.height else pl.DataFrame()
    days_by = {}
    for r in days.iter_rows(named=True):
        days_by.setdefault(r["station_id"], []).append(
            {
                "date": r["date_ist"].isoformat(),
                "aqi": r["aqi"],
                "category": r["category"],
                "driver": r["driver"],
                "pm25": _r(r["pm25"]),
                "pm10": _r(r["pm10"]),
            }
        )

    out: dict[str, dict] = {}
    stations = []
    for s in cfg.stations:
        now_block = {}
        for p in ("pm25", "pm10"):
            if (s.id, p) in latest:
                lo = latest[(s.id, p)]
                now_block[p] = {
                    "value": _r(lo["obs_value"]),
                    "time": iso(lo["obs_time"]),
                    "mean_24h": _r(o24.get((s.id, p))),
                }
        pm25_24, pm10_24 = o24.get((s.id, "pm25")), o24.get((s.id, "pm10"))
        if pm25_24 is not None or pm10_24 is not None:
            sub = aqi_from(pm25=pm25_24, pm10=pm10_24)
            now_block["aqi_24h"] = {"aqi": sub.aqi, "category": sub.category, "driver": sub.pollutant}
        stations.append(
            {
                "id": s.id,
                "name": s.name,
                "agency": s.agency,
                "lat": s.lat,
                "lon": s.lon,
                "now": now_block,
                "days": days_by.get(s.id, []),
                "cams_correction": {
                    p: {"factor": round(ratio_by[(s.id, p)]["ratio"], 2), "source": ratio_by[(s.id, p)]["source"]}
                    for p in ("pm25", "pm10")
                    if (s.id, p) in ratio_by
                },
            }
        )

        f = fc.filter(pl.col("station_id") == s.id)
        hours: dict = {}
        if f.height:  # one shared time axis; a series without a value at some hour gets null there
            wide = (
                f.with_columns((pl.col("model") + "_" + pl.col("pollutant")).alias("series"))
                .pivot(on="series", index="valid_time", values="value")
                .sort("valid_time")
            )
            hours["time"] = [iso(t) for t in wide["valid_time"]]
            for c in sorted(c for c in wide.columns if c != "valid_time"):
                hours[c] = [_r(v) for v in wide[c]]
        since = pl.lit(issued - timedelta(hours=OBSERVED_HOURS_PUBLISHED)).cast(pl.Datetime("us", "UTC"))
        o = obs.filter((pl.col("station_id") == s.id) & (pl.col("time_utc") >= since)).sort("time_utc")
        observed = {
            p: {"time": [iso(t) for t in g["time_utc"]], "value": [_r(v) for v in g["value"]]}
            for (p,), g in o.group_by("pollutant", maintain_order=True)
        }
        out[f"latest/forecast/{s.id}.json"] = {
            "station": {"id": s.id, "name": s.name, "agency": s.agency, "lat": s.lat, "lon": s.lon},
            "issued_at": iso(issued),
            "headline_model": HEADLINE_MODEL,
            "label": HEADLINE_LABEL,
            "hours": hours,
            "observed": observed,
            "days": days_by.get(s.id, []),
        }

    reporting = sum(1 for st in stations if st["now"])
    latest_t = obs["time_utc"].max() if obs.height else None
    state = "ok"
    if not report.get("openaq", {}).get("ok") or not report.get("cams", {}).get("ok"):
        state = "degraded"
    if not report.get("cams", {}).get("ok") and not obs.height:
        state = "failed"
    out["latest/stations.json"] = {
        "issued_at": iso(issued),
        "headline_model": HEADLINE_MODEL,
        "label": HEADLINE_LABEL,
        "stations": stations,
    }
    out["latest/status.json"] = {
        "schema": 1,
        "version": __version__,
        "state": state,
        "issued_at": iso(issued),
        "generated_at": iso(now),
        "headline_model": HEADLINE_MODEL,
        "label": HEADLINE_LABEL,
        "aqi_note": "PM-based Indian AQI (PM2.5 and PM10 only); CPCB's official AQI uses at least three pollutants.",
        "observations": {
            "latest_time_utc": iso(latest_t),
            "age_minutes": None if latest_t is None else round((now - latest_t).total_seconds() / 60),
            "stations_reporting": reporting,
            "stations_configured": len(cfg.stations),
        },
        "sources": report,
    }
    return out


def write_payloads(payloads: dict[str, dict], root: Path) -> list[Path]:
    paths = []
    for rel, data in payloads.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        paths.append(p)
    return paths
