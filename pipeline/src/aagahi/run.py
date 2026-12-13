"""The hourly job (B2): ingest -> clean + validate -> baselines -> archive -> publish.

A failing source never stops the run: it is recorded in status.json and the site shows a banner (M7, D-026).
The run fails (non-zero exit) only when there is nothing honest to publish: no observations AND no CAMS.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from aagahi.baselines import build_forecasts, issue_hour, station_ratios
from aagahi.config import CityConfig
from aagahi.contracts import CAMS, OBS, WEATHER, clean_observations, validate
from aagahi.publish import build_payloads, write_payloads
from aagahi.sources import openaq, openmeteo
from aagahi.storage import DATA_REPO, LIVE_REPO, archive_paths, upload, write_archive

log = logging.getLogger(__name__)


def _step(name: str, report: dict, fn):
    t0 = time.monotonic()
    try:
        result = fn()
        report[name] = {"ok": True, "seconds": round(time.monotonic() - t0, 1)}
        return result
    except Exception as e:  # noqa: BLE001 - one broken source must not stop the run
        log.exception("%s failed", name)
        report[name] = {
            "ok": False,
            "seconds": round(time.monotonic() - t0, 1),
            "error": f"{type(e).__name__}: {e}"[:400],
        }
        return None


def run_hourly(cfg: CityConfig, out: Path, do_upload: bool, now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    issued = issue_hour(now)
    report: dict = {}

    got = _step("openaq", report, lambda: openaq.fetch_observations(cfg, now))
    obs_raw, oa_report = got if got else (pl.DataFrame(schema=openaq.OBS_SCHEMA), {})
    if got:
        report["openaq"].update(oa_report)
    obs, cleaning = clean_observations(obs_raw)
    report["cleaning"] = cleaning
    obs = _step("validate_obs", report, lambda: validate(obs, OBS))
    obs = obs if obs is not None else pl.DataFrame(schema=openaq.OBS_SCHEMA)

    weather = _step("weather", report, lambda: validate(openmeteo.fetch_weather(cfg), WEATHER))
    cams = _step("cams", report, lambda: validate(openmeteo.fetch_cams(cfg), CAMS))

    ratios = station_ratios(obs, cams, issued) if (cams is not None and obs.height) else None
    if ratios is not None:
        r25 = ratios.filter(pl.col("pollutant") == "pm25")
        report["cams_ratio"] = {
            "pm25_median": round(r25["ratio"].median(), 2),
            "pm25_min": round(r25["ratio"].min(), 2),
            "pm25_max": round(r25["ratio"].max(), 2),
            "stations_own_ratio": int((r25["source"] == "station").sum()),
        }
    fc = build_forecasts(obs, cams, issued, ratios)
    report["forecast_rows"] = fc.height

    if out.exists():
        shutil.rmtree(out)
    data_dir, live_dir = out / "data", out / "live"
    write_archive(
        {"obs": obs_raw, "weather": weather, "cams": cams, "forecast": fc, "ratios": ratios}, issued, data_dir
    )
    payloads = build_payloads(cfg, obs, fc, issued, now, report, ratios)
    write_payloads(payloads, live_dir)
    status = payloads["latest/status.json"]
    status["run"] = {
        "github_run_id": os.environ.get("GITHUB_RUN_ID"),
        "trigger": os.environ.get("GITHUB_EVENT_NAME"),
    }
    (live_dir / "latest/status.json").write_text(json.dumps(status, separators=(",", ":")), encoding="utf-8")
    run_path = data_dir / archive_paths(issued)["run"]
    run_path.parent.mkdir(parents=True, exist_ok=True)
    run_path.write_text(json.dumps(status, indent=1), encoding="utf-8")

    if do_upload:
        msg = f"run {issued:%Y-%m-%d %H:%M} UTC · {status['state']}"
        _step("upload_data", report, lambda: upload(data_dir, DATA_REPO, msg))
        if status["state"] != "failed":
            _step("upload_live", report, lambda: upload(live_dir, LIVE_REPO, msg))
    status["sources"] = report
    return status
