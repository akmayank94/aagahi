"""Find every working agency monitor in the Delhi-NCR box on OpenAQ (D-034).

The first station list (17 Nov 2026) used OpenAQ's 25 km radius search, which is OpenAQ's maximum radius,
so real Delhi monitors just outside it (Najafgarh, Narela) were missed. This scan uses the city's bounding
box instead and compares the result with the config:

- new:      active agency monitors that are not in the config yet (candidates to add);
- inactive: configured stations that did not report in the last 24 hours.

It never edits the config by itself; a person reviews the list first.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta

from aagahi.config import CityConfig
from aagahi.http import RateLimiter, SourceError, get_json, make_session

BASE = "https://api.openaq.org/v3"
AGENCY_RE = re.compile(r"-\s*(DPCC|CPCB|IMD|IITM|UPPCB|HSPCB)\s*$")
ACTIVE_WITHIN = timedelta(hours=24)


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC) if s else None


def slug(name: str) -> str:
    """Station id in the config's style: "Najafgarh, Delhi - DPCC" -> "najafgarh-delhi-dpcc"."""
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return re.sub(r"-+", "-", s)


def classify(payload: dict, now: datetime) -> list[dict]:
    """Agency monitors in an OpenAQ /locations payload that measured PM in the last 24 hours."""
    out = []
    for loc in payload.get("results", []):
        name = (loc.get("name") or "").strip()
        m = AGENCY_RE.search(name)
        if not m:
            continue  # low-cost sensors and unnamed locations stay out of ground truth (D-011)
        params = {((s.get("parameter") or {}).get("name")) for s in loc.get("sensors", [])}
        if not params & {"pm25", "pm10"}:
            continue
        last = _ts((loc.get("datetimeLast") or {}).get("utc"))
        if last is None or now - last > ACTIVE_WITHIN:
            continue
        c = loc.get("coordinates") or {}
        out.append(
            {
                "openaq_id": loc["id"],
                "name": name,
                "agency": m.group(1),
                "lat": round(float(c["latitude"]), 5),
                "lon": round(float(c["longitude"]), 5),
                "last_utc": last.isoformat(),
                "pm25": "pm25" in params,
                "pm10": "pm10" in params,
            }
        )
    return out


def compare(active: list[dict], cfg: CityConfig) -> dict:
    configured = {s.openaq_id for s in cfg.stations if s.openaq_id is not None}
    active_ids = {a["openaq_id"] for a in active}
    new = sorted((a for a in active if a["openaq_id"] not in configured), key=lambda a: a["name"])
    inactive = sorted(s.id for s in cfg.stations if s.openaq_id not in active_ids)
    return {"active": len(active), "configured": len(configured), "new": new, "inactive": inactive}


def yaml_line(a: dict) -> str:
    """A config line for a new station (CPCB crosswalk filled in later, D-011)."""
    return (
        f'  - {{id: {slug(a["name"])}, name: "{a["name"]}", agency: {a["agency"]}, lat: {a["lat"]:.5f}, '
        f"lon: {a['lon']:.5f}, openaq_id: {a['openaq_id']}, cpcb_id: null, cpcb_name: null, cpcb_city: null, "
        f"cpcb_state: null}}  # added by stations-scan (D-034)"
    )


def scan(cfg: CityConfig, now: datetime | None = None) -> dict:
    key = os.environ.get("OPENAQ_API_KEY")
    if not key:
        raise SourceError("OPENAQ_API_KEY is not set")
    now = now or datetime.now(UTC)
    b = cfg.raw["station_area"]
    payload = get_json(
        make_session(),
        f"{BASE}/locations",
        headers={"X-API-Key": key},
        limiter=RateLimiter(per_minute=55),
        params={"bbox": f"{b['west']},{b['south']},{b['east']},{b['north']}", "limit": 1000},
    )
    found = payload.get("meta", {}).get("found")
    result = compare(classify(payload, now), cfg)
    result["openaq_found_in_box"] = found
    result["checked_at"] = now.isoformat()
    return result
