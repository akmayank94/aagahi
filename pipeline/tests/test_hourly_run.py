"""End-to-end test of the hourly job on fake API responses (no network)."""

import json
import math
from datetime import UTC, datetime, timedelta

import polars as pl
import pytest

from aagahi import baselines
from aagahi.config import load_city
from aagahi.contracts import clean_observations
from aagahi.run import run_hourly
from aagahi.sources import openaq, openmeteo

NOW = datetime(2026, 12, 12, 9, 40, tzinfo=UTC)  # 15:10 IST
CFG = load_city("delhi-ncr")
TRACKED = CFG.stations[:3]


def fake_locations():
    results = []
    for i, s in enumerate(TRACKED):
        sensors = [
            {"id": 1000 + i, "parameter": {"name": "pm25", "units": "µg/m³"}},
            {"id": 2000 + i, "parameter": {"name": "pm10", "units": "µg/m³"}},
            {"id": 3000 + i, "parameter": {"name": "no2", "units": "µg/m³"}},
        ]
        results.append({"id": s.openaq_id, "name": s.name, "sensors": sensors})
    results.append({"id": 999999, "name": "not ours", "sensors": [{"id": 1, "parameter": {"name": "pm25"}}]})
    return {"meta": {"found": len(results)}, "results": results}


def fake_hours(sensor_id: int):
    last = NOW.replace(minute=30) - timedelta(hours=3)  # data arrives ~3 h late; Indian hours start at :30 UTC
    items = []
    for h in range(24):
        t = last - timedelta(hours=h)
        v = 150.0 + 10 * math.sin(h) + (sensor_id % 7)
        items.append(
            {
                "value": v,
                "period": {
                    "label": "1hour",
                    "interval": "01:00:00",
                    "datetimeFrom": {"utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")},
                    "datetimeTo": {"utc": (t + timedelta(hours=1)).isoformat()},
                },
                "coverage": {"percentCoverage": 100.0},
            }
        )
    return {"results": items}


def fake_openmeteo(variables, past_days=1):
    start = NOW.replace(hour=0, minute=0) - timedelta(days=past_days)
    n = (past_days + 4) * 24
    times = [(start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(n)]
    base = {
        "temperature_2m": 18.0,
        "relative_humidity_2m": 70.0,
        "wind_speed_10m": 6.0,
        "shortwave_radiation": 200.0,
        "pm2_5": 75.0,  # about half of the fake observations (~150): CAMS too low, like the real one
        "pm10": 230.0,
    }
    return [
        {
            "latitude": s.lat,
            "longitude": s.lon,
            "hourly": {"time": times, **{v: [base[v] + (h % 24) for h in range(n)] for v in variables}},
        }
        for s in CFG.stations
    ]


@pytest.fixture
def fake_apis(monkeypatch):
    def oa_get(session, url, *, params=None, headers=None, limiter=None):
        if url.endswith("/locations"):
            return fake_locations()
        return fake_hours(int(url.split("/sensors/")[1].split("/")[0]))

    def om_get(session, url, *, params=None, headers=None, limiter=None):
        return fake_openmeteo(params["hourly"].split(","), params.get("past_days", 1))

    monkeypatch.setenv("OPENAQ_API_KEY", "test")
    monkeypatch.setattr(openaq, "get_json", oa_get)
    monkeypatch.setattr(openaq, "RateLimiter", lambda per_minute: None)
    monkeypatch.setattr(openmeteo, "get_json", om_get)


def test_full_run_writes_archive_and_live_json(fake_apis, tmp_path):
    status = run_hourly(CFG, tmp_path / "run", do_upload=False, now=NOW)
    assert status["state"] == "ok", status["sources"]
    assert status["observations"]["stations_reporting"] == 3
    assert status["observations"]["age_minutes"] == 190  # 09:40 now, latest hour starts 06:30

    data = tmp_path / "run/data"
    for rel in (
        "raw/openaq/date=2026-12-12/0900.parquet",
        "raw/weather_gfs/date=2026-12-12/0900.parquet",
        "raw/cams_openmeteo/date=2026-12-12/0900.parquet",
        "forecast_archive/date=2026-12-12/0900.parquet",
        "runs/date=2026-12-12/0900.json",
    ):
        assert (data / rel).exists(), rel
    fc = pl.read_parquet(data / "forecast_archive/date=2026-12-12/0900.parquet")
    assert set(fc["model"].unique()) == {"persistence", "cams_raw", "cams_ratio"}
    assert fc["lead_h"].min() == 1 and fc["lead_h"].max() == 72

    live = tmp_path / "run/live/latest"
    stations = json.loads((live / "stations.json").read_text())["stations"]
    assert len(stations) == len(CFG.stations)
    first = stations[0]
    assert first["now"]["aqi_24h"]["category"] in ("Very Poor", "Poor", "Severe", "Moderate")
    assert first["days"] and first["days"][0]["category"]
    detail = json.loads((live / f"forecast/{first['id']}.json").read_text())
    assert len(detail["hours"]["time"]) == 72 and len(detail["hours"]["cams_raw_pm25"]) == 72
    assert "persistence_pm25" in detail["hours"] and "cams_ratio_pm25" in detail["hours"]
    assert detail["headline_model"] == "cams_ratio"
    assert len({len(v) for v in detail["hours"].values()}) == 1  # every series on the same time axis
    # D-032: the 3 stations with data get their own factor (obs ~150 vs CAMS ~75-98 -> about 1.6-1.8),
    # stations without observations get the city median
    corr = first["cams_correction"]["pm25"]
    assert corr["source"] == "station" and 1.4 < corr["factor"] < 2.1
    assert stations[-1]["cams_correction"]["pm25"]["source"] == "city"
    assert status["sources"]["cams_ratio"]["stations_own_ratio"] == 3
    assert (data / "cams_ratios/date=2026-12-12/0900.parquet").exists()
    assert len(detail["observed"]["pm25"]["value"]) == 24
    # stations without OpenAQ data still get the CAMS forecast
    assert stations[-1]["now"] == {} and stations[-1]["days"]


def test_run_survives_openaq_outage(fake_apis, monkeypatch, tmp_path):
    def broken(*a, **k):
        raise openaq.SourceError("HTTP 503")

    monkeypatch.setattr(openaq, "get_json", broken)
    status = run_hourly(CFG, tmp_path / "run", do_upload=False, now=NOW)
    assert status["state"] == "degraded"
    assert status["sources"]["openaq"]["ok"] is False and status["sources"]["cams"]["ok"] is True


def test_cleaning_rules():
    t0 = datetime(2026, 12, 1, tzinfo=UTC)
    rows = [("a", "pm25", t0 + timedelta(hours=h), v) for h, v in enumerate([100, -5, 999, 120, 2500, 130])]
    rows += [("b", "pm25", t0 + timedelta(hours=h), 77.0) for h in range(7)]  # stuck sensor
    df = pl.DataFrame(
        rows,
        schema={"station_id": pl.Utf8, "pollutant": pl.Utf8, "time_utc": pl.Datetime("us", "UTC"), "value": pl.Float64},
        orient="row",
    )
    clean, counts = clean_observations(df)
    assert clean["value"].to_list() == [100, 120, 130]
    assert counts == {"duplicates": 0, "out_of_range": 2, "fillers": 1, "stuck": 7, "kept": 3}


def test_persistence_skips_stale_stations():
    issued = datetime(2026, 12, 12, 9, tzinfo=UTC)
    df = pl.DataFrame(
        {
            "station_id": ["fresh", "stale"],
            "pollutant": ["pm25", "pm25"],
            "time_utc": [issued - timedelta(hours=3), issued - timedelta(hours=20)],
            "value": [200.0, 90.0],
        },
        schema_overrides={"time_utc": pl.Datetime("us", "UTC")},
    )
    p = baselines.persistence(df, issued)
    assert p["station_id"].unique().to_list() == ["fresh"] and p.height == 72
