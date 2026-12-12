"""CAMS global forecasts AS ISSUED, from the Copernicus Atmosphere Data Store (D-013, DATASETS S11).

Same request as smoke test T5 (passed 17 Nov 2026): dataset `cams-global-atmospheric-composition-forecasts`,
00 UTC run, PM2.5 + PM10, netcdf_zip. Values arrive in kg/m³ (T-14) and are converted to µg/m³ here.
Lead times run 0..120 h every 3 h so that a 72 h forecast is covered for every issue hour of the day.

Credentials: CDSAPI_URL + CDSAPI_KEY environment variables (GitHub secrets), read by cdsapi itself.
"""

from __future__ import annotations

import logging
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path

import polars as pl

from aagahi.config import CityConfig
from aagahi.units import kg_m3_to_ug_m3

log = logging.getLogger(__name__)

DATASET = "cams-global-atmospheric-composition-forecasts"
LEADS = list(range(0, 121, 3))  # to 120 h: a 72 h forecast issued up to 24 h after run + 12 h needs CAMS lead 107
VARIABLES = {"pm2p5": "cams_pm25", "pm10": "cams_pm10"}
# Box around Delhi-NCR, wide enough that every station lies inside the 0.4° grid (interpolation, not extrapolation).
AREA = [29.6, 76.4, 27.8, 78.0]  # N, W, S, E


def chunks(start: date, end: date, days: int) -> list[tuple[date, date]]:
    out, d = [], start
    while d <= end:
        e = min(d + timedelta(days=days - 1), end)
        out.append((d, e))
        d = e + timedelta(days=1)
    return out


def request(start: date, end: date) -> dict:
    return {
        "date": [f"{start.isoformat()}/{end.isoformat()}"],
        "type": ["forecast"],
        "time": ["00:00"],
        "leadtime_hour": [str(h) for h in LEADS],
        "variable": ["particulate_matter_2.5um", "particulate_matter_10um"],
        "area": AREA,
        "data_format": "netcdf_zip",
    }


def retrieve(start: date, end: date, target: Path) -> Path:
    import cdsapi

    cdsapi.Client(quiet=True).retrieve(DATASET, request(start, end), str(target))
    return target


def to_station_frame(zip_path: Path, cfg: CityConfig) -> pl.DataFrame:
    """Open the netCDF(s) in the zip, interpolate bilinearly to every station, convert to µg/m³.

    Rows: station_id, run_utc, lead_h, valid_utc, cams_pm25, cams_pm10.
    """
    import numpy as np
    import xarray as xr

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
        files = sorted(Path(tmp).glob("*.nc"))
        if not files:
            raise ValueError(f"no .nc in {zip_path}")
        ds = xr.merge([xr.open_dataset(f).load() for f in files])
    ds = ds.sortby("latitude").sortby("longitude")  # grids come north-to-south; interpolation needs ascending

    run_dim = "forecast_reference_time"
    lead_dim = "forecast_period"
    lat = xr.DataArray([s.lat for s in cfg.stations], dims="station")
    lon = xr.DataArray([s.lon for s in cfg.stations], dims="station")
    pts = ds[list(VARIABLES)].interp(latitude=lat, longitude=lon, method="linear")

    runs = pts[run_dim].values.astype("datetime64[us]")
    lv = pts[lead_dim].values
    leads_h = (lv / np.timedelta64(1, "h")).astype(int) if np.issubdtype(lv.dtype, np.timedelta64) else lv.astype(int)
    frames = []
    for si, st in enumerate(cfg.stations):
        sub = pts.isel(station=si)
        pm25 = sub["pm2p5"].transpose(run_dim, lead_dim).values
        pm10 = sub["pm10"].transpose(run_dim, lead_dim).values
        rr, ll = np.meshgrid(np.arange(len(runs)), np.arange(len(leads_h)), indexing="ij")
        frames.append(
            pl.DataFrame(
                {
                    "station_id": [st.id] * rr.size,
                    "run_utc": runs[rr.ravel()],
                    "lead_h": leads_h[ll.ravel()],
                    "cams_pm25": pm25.ravel() * 1.0,
                    "cams_pm10": pm10.ravel() * 1.0,
                }
            )
        )
    df = pl.concat(frames)
    return (
        df.with_columns(
            pl.col("run_utc").cast(pl.Datetime("us")).dt.replace_time_zone("UTC"),
            pl.col("lead_h").cast(pl.Int32),
            (pl.col("cams_pm25") * kg_m3_to_ug_m3(1.0)).alias("cams_pm25"),
            (pl.col("cams_pm10") * kg_m3_to_ug_m3(1.0)).alias("cams_pm10"),
        )
        .with_columns((pl.col("run_utc") + pl.duration(hours=pl.col("lead_h"))).alias("valid_utc"))
        .filter(pl.col("cams_pm25").is_not_nan())
        .select("station_id", "run_utc", "lead_h", "valid_utc", "cams_pm25", "cams_pm10")
    )
