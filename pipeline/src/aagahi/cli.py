"""Aagahi command-line interface. Every pipeline step is a plain CLI command (D-020: orchestrator-agnostic)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import typer

from aagahi import __version__
from aagahi.aqi import aqi_from
from aagahi.config import load_city
from aagahi.run import run_hourly

app = typer.Typer(help="Aagahi: explainable air-quality forecasting for Delhi-NCR.", no_args_is_help=True)


@app.command()
def version() -> None:
    """Print the package version."""
    typer.echo(__version__)


@app.command("check-config")
def check_config(city: str = "delhi-ncr") -> None:
    """Load and validate a city config (pinned model, sensors, unique stations)."""
    cfg = load_city(city)
    agencies: dict[str, int] = {}
    for s in cfg.stations:
        agencies[s.agency] = agencies.get(s.agency, 0) + 1
    typer.echo(
        f"{cfg.city}: {len(cfg.stations)} stations {agencies}; weather={cfg.weather_model}; "
        f"horizon={cfg.horizon_hours} h; delays={cfg.delay_minutes}"
    )


@app.command()
def aqi(pm25: float = typer.Option(None), pm10: float = typer.Option(None)) -> None:
    """PM-based Indian AQI from 24-h average concentrations (µg/m³)."""
    s = aqi_from(pm25=pm25, pm10=pm10)
    note = "  (Severe band upper breakpoint provisional: verify in B1)" if s.provisional else ""
    typer.echo(f"AQI {s.aqi} · {s.category} · driven by {s.pollutant}{note}")


@app.command("run-hourly")
def run_hourly_cmd(
    city: str = "delhi-ncr",
    out: Path = typer.Option(Path("build/run"), help="Local folder for this run's files"),
    upload: bool = typer.Option(False, "--upload/--no-upload", help="Push archive + live JSON to Hugging Face"),
) -> None:
    """The hourly job (B2): ingest, clean, baselines, archive, publish."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    status = run_hourly(load_city(city), out, upload)
    summary = {k: status[k] for k in ("state", "issued_at", "observations")}
    summary["sources"] = {
        k: v.get("ok") if isinstance(v, dict) and "ok" in v else v for k, v in status["sources"].items()
    }
    typer.echo(json.dumps(summary, indent=1))
    failed_uploads = [k for k in ("upload_data", "upload_live") if status["sources"].get(k, {}).get("ok") is False]
    if status["state"] == "failed" or failed_uploads:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
