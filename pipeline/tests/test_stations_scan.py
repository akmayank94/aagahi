from datetime import UTC, datetime

from aagahi.config import load_city
from aagahi.stations_scan import classify, compare, slug, yaml_line

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


def loc(i, name, last="2026-12-13T09:00:00Z", params=("pm25",)):
    return {
        "id": i,
        "name": name,
        "coordinates": {"latitude": 28.57, "longitude": 76.93},
        "datetimeLast": {"utc": last} if last else None,
        "sensors": [{"parameter": {"name": p}} for p in params],
    }


def test_classify_keeps_only_active_agency_pm_monitors():
    payload = {
        "results": [
            loc(1, "Najafgarh, Delhi - DPCC"),
            loc(2, "AirGradient 1234"),  # low-cost sensor: not ground truth
            loc(3, "Old site - CPCB", last="2026-12-10T00:00:00Z"),  # quiet for 3 days
            loc(4, "Ozone only - IMD", params=("o3",)),
        ]
    }
    out = classify(payload, NOW)
    assert [a["openaq_id"] for a in out] == [1]
    assert out[0]["agency"] == "DPCC"


def test_compare_finds_new_and_quiet_stations():
    cfg = load_city("delhi-ncr")
    first = cfg.stations[0]
    active = [{"openaq_id": first.openaq_id, "name": first.name}, {"openaq_id": -5, "name": "Narela, Delhi - DPCC"}]
    r = compare(active, cfg)
    assert [a["openaq_id"] for a in r["new"]] == [-5]
    assert first.id not in r["inactive"]
    assert len(r["inactive"]) == r["configured"] - 1


def test_slug_and_yaml_line_match_config_style():
    assert slug("Najafgarh, Delhi - DPCC") == "najafgarh-delhi-dpcc"
    line = yaml_line({"name": "Najafgarh, Delhi - DPCC", "agency": "DPCC", "lat": 28.57, "lon": 76.93, "openaq_id": 9})
    assert line.startswith("  - {id: najafgarh-delhi-dpcc,") and "openaq_id: 9" in line
