"""CAMS ADS parsing and scoring on a fake netCDF shaped like the T5 download (no network)."""

import zipfile
from datetime import date, datetime

import numpy as np
import polars as pl
import pytest

xr = pytest.importorskip("xarray")
pytest.importorskip("netCDF4")
pytest.importorskip("scipy")

from aagahi import history as h  # noqa: E402
from aagahi.config import load_city  # noqa: E402
from aagahi.sources import cams_ads  # noqa: E402

CFG = load_city("delhi-ncr")


def fake_zip(tmp_path, runs, value_ug=150.0):
    lat = np.arange(29.6, 27.79, -0.4)  # north to south, like ADS
    lon = np.arange(76.4, 78.01, 0.4)
    fp = np.array([np.timedelta64(h, "h") for h in cams_ads.LEADS])
    shape = (len(fp), len(runs), len(lat), len(lon))
    kg = np.full(shape, value_ug * 1e-9)
    ds = xr.Dataset(
        {
            "pm2p5": (("forecast_period", "forecast_reference_time", "latitude", "longitude"), kg),
            "pm10": (("forecast_period", "forecast_reference_time", "latitude", "longitude"), kg * 1.7),
        },
        coords={
            "forecast_period": fp,
            "forecast_reference_time": np.array(runs, dtype="datetime64[ns]"),
            "latitude": lat,
            "longitude": lon,
        },
    )
    nc = tmp_path / "data_sfc.nc"
    ds.to_netcdf(nc)
    z = tmp_path / "cams.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(nc, "data_sfc.nc")
    return z


def test_chunks():
    c = cams_ads.chunks(date(2024, 11, 1), date(2024, 11, 20), 15)
    assert c == [(date(2024, 11, 1), date(2024, 11, 15)), (date(2024, 11, 16), date(2024, 11, 20))]


def test_station_frame_converts_units_and_times(tmp_path):
    z = fake_zip(tmp_path, ["2024-12-01T00:00"])
    df = cams_ads.to_station_frame(z, CFG)
    assert df.height == len(CFG.stations) * len(cams_ads.LEADS)
    assert df["cams_pm25"].min() == pytest.approx(150.0) and df["cams_pm10"].max() == pytest.approx(255.0)
    r = df.filter(pl.col("lead_h") == 36).row(0, named=True)
    assert r["valid_utc"] == datetime(2024, 12, 2, 12, tzinfo=r["valid_utc"].tzinfo)


def test_score_cams_aligns_half_hour_and_reports_bias(tmp_path):
    cams = cams_ads.to_station_frame(fake_zip(tmp_path, ["2024-12-01T00:00"]), CFG)
    st = CFG.stations[0].id
    # CPCB hour starting 11:30 UTC = the hour around CAMS 12:00 UTC (lead 12 and 36 of this run)
    obs = pl.DataFrame(
        {
            "station_id": [st, st],
            "pollutant": ["pm25", "pm25"],
            "time_utc": [datetime(2024, 12, 1, 11, 30), datetime(2024, 12, 2, 11, 30)],
            "value": [250.0, 200.0],
        },
        schema_overrides={"time_utc": pl.Datetime("us", "UTC")},
    )
    s = {r["lead_h"]: r for r in h.score_cams(cams, obs).iter_rows(named=True)}
    assert s[12]["mae"] == 100.0 and s[12]["bias"] == -100.0 and s[12]["op_lead_h"] == 0
    assert s[36]["mae"] == 50.0 and s[36]["op_lead_h"] == 24
