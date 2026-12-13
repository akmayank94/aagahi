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


@app.command("backfill-cpcb")
def backfill_cpcb_cmd(
    years: str = typer.Option("2017-2026", help="Years, e.g. 2017-2026 or 2024 or 2019,2024"),
    out: Path = typer.Option(Path("data/cpcb"), help="Local folder for the downloaded files"),
    station: list[str] = typer.Option(None, help="Only these station ids (repeatable); default: all"),
    keep_csv: bool = typer.Option(False, help="Also keep the original CSVs (about 3.5 MB each)"),
    probe: bool = typer.Option(False, help="Test one station-year step by step, download nothing else"),
    upload: bool = typer.Option(False, "--upload/--no-upload", help="Upload parquet + manifest to aagahi-data"),
    way: int = typer.Option(0, help="Download way found by --probe"),
    city: str = "delhi-ncr",
) -> None:
    """B1: download CPCB raw 15-minute history (run on a laptop in India: CPCB blocks foreign IPs)."""
    from aagahi.backfill import parse_years, run_backfill
    from aagahi.backfill import probe as run_probe
    from aagahi.storage import DATA_REPO
    from aagahi.storage import upload as hf_upload

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    cfg = load_city(city)
    if probe:
        found = run_probe(cfg, (station or ["anand-vihar-new-delhi-dpcc"])[0], parse_years(years)[-1], echo=typer.echo)
        raise typer.Exit(code=0 if found is not None else 1)
    counts = run_backfill(
        cfg, parse_years(years), out, only=station or None, keep_csv=keep_csv, echo=typer.echo, way=way
    )
    typer.echo(f"done: {counts}")
    if upload:
        repo = hf_upload(
            out,
            DATA_REPO,
            f"CPCB 15-min history {years}",
            path_in_repo="raw/cpcb_15min",
            allow_patterns=["parquet/**", "manifest.csv"],
        )
        typer.echo(f"uploaded to {repo}/raw/cpcb_15min")


@app.command("backfill-cpcb-web")
def backfill_cpcb_web_cmd(
    years: str = typer.Option("2017-2026", help="Years, e.g. 2017-2026 or 2024"),
    out: Path = typer.Option(Path("data/cpcb"), help="Local folder for the downloaded files"),
    station: list[str] = typer.Option(None, help="Only these station ids (repeatable); default: all"),
    keep_csv: bool = typer.Option(False, help="Also keep the original CSVs (about 3.5 MB each)"),
    upload: bool = typer.Option(False, "--upload/--no-upload", help="Upload parquet + manifest to aagahi-data"),
    city: str = "delhi-ncr",
) -> None:
    """B1: download CPCB history by driving the public website (you type the captcha once)."""
    from aagahi.backfill import parse_years
    from aagahi.backfill_web import run_web_backfill
    from aagahi.storage import DATA_REPO
    from aagahi.storage import upload as hf_upload

    cfg = load_city(city)
    counts = run_web_backfill(cfg, parse_years(years), out, only=station or None, keep_csv=keep_csv, echo=typer.echo)
    typer.echo(f"done: {counts}")
    if upload:
        repo = hf_upload(
            out,
            DATA_REPO,
            f"CPCB 15-min history {years}",
            path_in_repo="raw/cpcb_15min",
            allow_patterns=["parquet/**", "manifest.csv"],
        )
        typer.echo(f"uploaded to {repo}/raw/cpcb_15min")


@app.command()
def history(
    work: Path = typer.Option(Path("build/history"), help="Local working folder"),
    fetch: bool = typer.Option(True, "--fetch/--no-fetch", help="Download the CPCB archive from HF first"),
    upload: bool = typer.Option(False, "--upload/--no-upload", help="Upload processed data + report to aagahi-data"),
) -> None:
    """B1: hourly data, coverage, timestamp check and baseline scores from the CPCB archive."""
    import polars as pl

    from aagahi import history as h
    from aagahi.storage import DATA_REPO, download
    from aagahi.storage import upload as hf_upload

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    src = work / "src"
    if fetch:
        download(DATA_REPO, src, ["raw/cpcb_15min/parquet/**", "raw/openaq/**"])
    hourly = h.to_hourly(h.load_raw(src / "raw/cpcb_15min/parquet"))
    clean, counts = h.clean_hourly(hourly)
    cov = h.coverage(clean)
    oa_files = sorted((src / "raw/openaq").glob("date=*/*.parquet"))
    ts = h.timestamp_check(clean, pl.concat([pl.read_parquet(f) for f in oa_files])) if oa_files else []
    scores = h.score_baselines(clean)
    report = h.report_markdown(cov, counts, ts, scores, hourly.height)

    out = work / "out"
    (out / "processed").mkdir(parents=True, exist_ok=True)
    (out / "reports/b1").mkdir(parents=True, exist_ok=True)
    hourly.write_parquet(out / "processed/cpcb_hourly_wide.parquet", compression="zstd")
    clean.write_parquet(out / "processed/cpcb_hourly_clean.parquet", compression="zstd")
    cov.write_csv(out / "reports/b1/coverage.csv")
    scores.write_csv(out / "reports/b1/baselines_validation.csv")
    (out / "reports/b1/timestamp_check.json").write_text(json.dumps(ts, indent=1), encoding="utf-8")
    (out / "reports/b1/report.md").write_text(report, encoding="utf-8")
    typer.echo(report)
    if upload:
        hf_upload(out, DATA_REPO, "B1 history: hourly CPCB data + report")
        typer.echo("uploaded processed/ and reports/b1/ to aagahi-data")


@app.command("cams-history")
def cams_history(
    start: str = typer.Option("2024-11-01", help="First run date (UTC)"),
    end: str = typer.Option("2025-02-28", help="Last run date (UTC)"),
    chunk_days: int = typer.Option(15, help="Days per ADS request"),
    work: Path = typer.Option(Path("build/cams"), help="Local working folder"),
    upload: bool = typer.Option(False, "--upload/--no-upload", help="Upload station CAMS + report to aagahi-data"),
    city: str = "delhi-ncr",
) -> None:
    """B1: download CAMS forecasts as issued (Copernicus ADS) and score them on the validation winter."""
    from datetime import date

    import polars as pl

    from aagahi import history as h
    from aagahi.sources import cams_ads
    from aagahi.storage import DATA_REPO, download
    from aagahi.storage import upload as hf_upload

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_city(city)
    raw_dir, out = work / "zip", work / "out"
    raw_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for a, b in cams_ads.chunks(date.fromisoformat(start), date.fromisoformat(end), chunk_days):
        z = raw_dir / f"cams_{a}_{b}.zip"
        if not z.exists():
            typer.echo(f"ADS request {a}..{b}")
            cams_ads.retrieve(a, b, z)
        frames.append(cams_ads.to_station_frame(z, cfg))
        typer.echo(f"  {a}..{b}: {z.stat().st_size / 1e6:.1f} MB, {frames[-1].height} station rows")
    cams = pl.concat(frames)
    (out / "processed").mkdir(parents=True, exist_ok=True)
    (out / "reports/b1").mkdir(parents=True, exist_ok=True)
    cams.write_parquet(out / f"processed/cams_ads_stations_{start}_{end}.parquet", compression="zstd")

    src = download(DATA_REPO, work / "src", ["processed/cpcb_hourly_clean.parquet"])
    clean = pl.read_parquet(src / "processed/cpcb_hourly_clean.parquet")
    scores = h.score_cams(cams, clean)
    scores.write_csv(out / "reports/b1/cams_validation.csv")
    fair = h.score_cams_fair(h.add_ratio_correction(h.cams_pairs(cams, clean), cams))
    fair.write_csv(out / "reports/b1/cams_validation_fair.csv")
    md = [
        "# CAMS raw (as issued) vs CPCB hourly PM2.5, validation winter",
        "",
        f"Runs {start}..{end}, 00 UTC; usable from run + {h.CAMS_AVAILABLE_AFTER_H} h (assumption).",
        "",
        "| CAMS lead (h) | op lead (h) | n | MAE | bias | obs mean | CAMS mean |",
        "|---|---|---|---|---|---|---|",
    ]
    md += [
        f"| {r['lead_h']} | {r['op_lead_h']} | {r['n']} | {r['mae']} | {r['bias']} | {r['obs_mean']} | "
        f"{r['cams_mean']} |"
        for r in scores.iter_rows(named=True)
    ]
    md += [
        "",
        "## Fair comparison (all hours of the day per horizon) + 7-day ratio correction",
        "",
        "| lead (h) | n | CAMS raw MAE | raw bias | CAMS x ratio MAE | ratio bias |",
        "|---|---|---|---|---|---|",
    ]
    md += [
        f"| {r['lead_h']} | {r['n']} | {r['cams_raw_mae']} | {r['cams_raw_bias']} | {r['cams_ratio_mae']} | "
        f"{r['cams_ratio_bias']} |"
        for r in fair.iter_rows(named=True)
    ]
    report = "\n".join(md) + "\n"
    (out / "reports/b1/cams_validation.md").write_text(report, encoding="utf-8")
    typer.echo(report)
    if upload:
        hf_upload(out, DATA_REPO, f"B1: CAMS as issued {start}..{end} + validation score")
        typer.echo("uploaded")


if __name__ == "__main__":
    app()


@app.command("stations-scan")
def stations_scan_cmd(
    city: str = "delhi-ncr",
    out: str = typer.Option("stations_scan.json", help="Where to write the full result (JSON)."),
) -> None:
    """List agency monitors in the city box that are missing from the config, and configured ones gone quiet (D-034)."""
    import os

    from aagahi.stations_scan import scan, yaml_line

    cfg = load_city(city)
    r = scan(cfg)
    with open(out, "w") as f:
        json.dump(r, f, indent=2)
    lines = [
        "## Station scan (D-034)",
        f"- OpenAQ locations in the box: {r['openaq_found_in_box']}",
        f"- Active agency monitors: {r['active']} · configured: {r['configured']}",
        f"- New (not in config): {len(r['new'])}",
        f"- Configured but quiet for 24 h: {len(r['inactive'])} {', '.join(r['inactive'])}",
        "",
        "| Name | Agency | Lat | Lon | OpenAQ id | Last reading (UTC) |",
        "|---|---|---|---|---|---|",
        *[
            f"| {a['name']} | {a['agency']} | {a['lat']} | {a['lon']} | {a['openaq_id']} | {a['last_utc']} |"
            for a in r["new"]
        ],
        "",
        "Config lines:",
        "```yaml",
        *[yaml_line(a) for a in r["new"]],
        "```",
    ]
    text = "\n".join(lines)
    typer.echo(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(text + "\n")
