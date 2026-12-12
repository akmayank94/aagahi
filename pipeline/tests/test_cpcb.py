"""CPCB repository client and backfill, on a real 11-row CSV sample and a fake session (no network)."""

from datetime import UTC, datetime
from pathlib import Path

import polars as pl
import pytest

from aagahi import backfill
from aagahi.config import load_city
from aagahi.sources import cpcb

SAMPLE = (Path(__file__).parent / "fixtures/cpcb_raw_sample.csv").read_bytes()
CFG = load_city("delhi-ncr")
ANAND = next(s for s in CFG.stations if s.id == "anand-vihar-new-delhi-dpcc")


def test_crosswalk_in_config():
    with_id = [s for s in CFG.stations if s.cpcb_id]
    assert len(with_id) == 55
    assert len({s.cpcb_id for s in with_id}) == 55
    assert ANAND.cpcb_id == "site_301" and ANAND.cpcb_name == "Anand Vihar, Delhi - DPCC"
    lodhi = {s.id: s.cpcb_id for s in CFG.stations if "lodhi" in s.id}
    assert lodhi == {"lodhi-road-delhi-iitm": "site_5395", "lodhi-road-new-delhi-imd": "site_109"}


def test_payload_matches_vayuayan_shape():
    assert cpcb.payload_for(ANAND, 2024) == {
        "station_id": "site_301",
        "station_name": "Anand Vihar, Delhi - DPCC",
        "state": "Delhi",
        "city": "Delhi",
        "year": "2024",
        "frequency": "15M",
        "dataType": "raw",
    }


def test_parse_raw_csv():
    df = cpcb.parse_raw_csv(SAMPLE, ANAND.id)
    assert df.height == 11
    assert df["pm25"].to_list()[:3] == [158.0, 158.0, 158.0] and df["pm10"][0] == 265.0
    assert df["time_ist"][0] == datetime(2024, 1, 1, 0, 0)
    assert df["time_utc"][0] == datetime(2023, 12, 31, 18, 30, tzinfo=UTC)  # IST = UTC + 5:30
    assert {"temp_c", "rh_pct", "ws_ms", "wd_deg", "co_mg", "o_xylene"} <= set(df.columns)
    assert df.schema["o_xylene"] == pl.Float64  # empty columns stay numeric


class FakeResponse:
    def __init__(self, status=200, json_data=None, content=b""):
        self.status_code, self._json = status, json_data
        self.content = content or (b"{}" if json_data is not None else b"")
        self.text = self.content.decode(errors="replace")

    def json(self):
        return self._json


class FakeSession:
    def __init__(self, years_with_files):
        self.years, self.calls = years_with_files, []

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append(("POST", json["year"]))
        if int(json["year"]) not in self.years:
            return FakeResponse(204)
        return FakeResponse(
            200, {"status": "success", "data": [{"filepath": f"x/{json['station_id']}_{json['year']}.csv"}]}
        )

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(("GET", params["file_name"]))
        return FakeResponse(200, content=SAMPLE)


def test_backfill_is_resumable_and_logs_missing_years(monkeypatch, tmp_path):
    fake = FakeSession({2023, 2024})
    monkeypatch.setattr(cpcb, "session", lambda: fake)
    counts = backfill.run_backfill(CFG, [2022, 2023, 2024], tmp_path, only=[ANAND.id], pause_s=0, echo=lambda m: None)
    assert counts == {"no_file": 1, "ok": 2}
    assert (tmp_path / "parquet/station=anand-vihar-new-delhi-dpcc/year=2024.parquet").exists()
    manifest = pl.read_csv(tmp_path / "manifest.csv")
    assert manifest["status"].to_list() == ["no_file", "ok", "ok"]

    counts = backfill.run_backfill(CFG, [2023, 2024], tmp_path, only=[ANAND.id], pause_s=0, echo=lambda m: None)
    assert counts == {"skipped_existing": 2}


def test_download_rejects_non_csv():
    class Html(FakeSession):
        def get(self, url, params=None, headers=None, timeout=None):
            return FakeResponse(200, content=b"<html>maintenance</html>")

    with pytest.raises(cpcb.SourceError, match="not a CPCB CSV"):
        cpcb.download(Html(set()), "x.csv")


def test_parse_years():
    assert backfill.parse_years("2017-2019") == [2017, 2018, 2019]
    assert backfill.parse_years("2024") == [2024]
    assert backfill.parse_years("2019,2024") == [2019, 2024]


def test_probe_finds_the_working_download_way(monkeypatch):
    class OnlyStatic(FakeSession):
        def get(self, url, params=None, headers=None, timeout=None):
            if params is None and url.endswith("/Raw_data/15Min/2024/site_301_15Min.csv"):
                return FakeResponse(200, content=SAMPLE)
            return FakeResponse(404, content=b'{"status":404}')

        def post(self, url, json=None, headers=None, timeout=None):
            return FakeResponse(
                200, {"status": "success", "data": [{"filepath": "/Raw_data/15Min/2024/site_301_15Min.csv"}]}
            )

    monkeypatch.setattr(cpcb, "session", lambda: OnlyStatic(set()))
    monkeypatch.setattr(backfill.time, "sleep", lambda s: None)
    lines = []
    assert backfill.probe(CFG, ANAND.id, 2024, echo=lines.append) == 4
    assert lines[-1] == "   => use --way 4"
