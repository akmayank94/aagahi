"""B1 history download through the public CPCB website, driven by Playwright (D-011 amendment, 12 Dec 2026).

Why the website: CPCB removed every plain download route (6 tried from India, all HTTP 404, OUTPUTS §3.4); the only
remaining route is the website's encrypted one. Driving the real page downloads exactly what a person can download,
without extracting or reusing the site's encryption key.

How it runs (a laptop in India, visible browser):
1. The page asks for a captcha once. A person types it; the script waits. It never tries to solve it.
2. For each station: pick State / City / Station in the page's search dropdowns, choose 15M, Submit.
3. The result table has one row per year; click the download arrow of each wanted year, save the CSV,
   check it (file name has the year and the CPCB site id; parsable; timestamps inside that year), write parquet.
Polite pacing: a pause after every download and every station. Resumable through the same files as backfill.py.

Selectors come from two Playwright codegen recordings by Mayank (12 Dec 2026): ng-select dropdowns with a
"Search..." box, options with role=option, Submit button, row buttons named "arrow_downward".
"""

from __future__ import annotations

import csv
import difflib
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from aagahi.backfill import MANIFEST_FIELDS
from aagahi.config import CityConfig, Station
from aagahi.sources import cpcb

URL = "https://airquality.cpcb.gov.in/ccr/repository/data"
PAUSE_DOWNLOAD_S = 2.0
PAUSE_STATION_S = 3.0
CAPTCHA_WAIT_MS = 15 * 60 * 1000


# ---------- pure helpers (unit-tested) ----------


def norm(name: str) -> str:
    """'Sector - 125, Noida - UPPCB' and 'Sector-125, Noida - UPPCB' -> the same key."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def pick_option(options: list[str], target: str, cutoff: float = 0.85) -> str | None:
    """The option text that names `target`: exact after normalising, else the closest match above `cutoff`."""
    keyed = {norm(o): o for o in options if o.strip()}
    if norm(target) in keyed:
        return keyed[norm(target)]
    close = difflib.get_close_matches(norm(target), list(keyed), n=1, cutoff=cutoff)
    return keyed[close[0]] if close else None


def search_term(name: str) -> str:
    """A short term to type into the dropdown's search box: the first word with 3+ letters/digits."""
    for word in re.split(r"[\s,\-.()]+", name):
        if len(re.sub(r"[^A-Za-z0-9]", "", word)) >= 3:
            return word
    return name[:6]


def row_year(row_text: str) -> int | None:
    """Year of a result-table row ('Delhi Delhi Anand Vihar, Delhi - DPCC 15 Minutes 2024' -> 2024)."""
    years = re.findall(r"\b(20\d\d)\b", row_text)
    return int(years[-1]) if years else None


def check_filename(filename: str, year: int, cpcb_id: str) -> str:
    """'' if the downloaded file name fits the request, else a warning (file kept, warning logged)."""
    problems = []
    if f"_{year}_" not in filename:
        problems.append(f"year {year} not in name")
    if f"{cpcb_id}_" not in filename:
        problems.append(f"{cpcb_id} not in name")
    return "; ".join(problems)


# ---------- browser steps ----------


def wait_for_form(page, echo: Callable[[str], None]) -> None:
    """Wait until the form is usable: first the captcha OR the dropdowns appear; if it is the captcha, wait
    (up to 15 min) for a person to solve it; then wait for all three dropdowns.

    (Fix 12 Dec 2026: the first version checked for the captcha before the page had loaded, saw nothing,
    and looked for dropdowns that only appear after the captcha.)
    """
    captcha = page.get_by_role("textbox", name="Enter captcha")
    dropdown = page.locator("ng-select")
    captcha.or_(dropdown).first.wait_for(state="visible", timeout=90000)
    if captcha.count() and captcha.first.is_visible():
        echo(">>> Please type the captcha in the browser window and click Verify. Waiting...")
        captcha.first.wait_for(state="hidden", timeout=CAPTCHA_WAIT_MS)
        echo(">>> Captcha done, continuing.")
    dropdown.nth(2).wait_for(state="visible", timeout=60000)
    time.sleep(1)


def choose(page, index: int, target: str) -> str:
    """Pick `target` in the index-th ng-select (0 state, 1 city, 2 station). Returns the option text used."""
    selects = page.locator("ng-select")
    if selects.count() < 3:
        raise RuntimeError(f"expected 3 dropdowns, found {selects.count()} (page layout changed?)")
    selects.nth(index).locator(".ng-select-container").click()
    search = page.get_by_role("textbox", name="Search...").filter(visible=True)
    if search.count():
        search.first.fill(search_term(target))
    # Only options inside the open ng-select panel: the page also has a hidden native <select> (43 <option>s,
    # probably the language picker) that a plain get_by_role("option") finds first (fix 12 Dec 2026).
    panel = page.locator("ng-dropdown-panel")
    options = panel.get_by_role("option").filter(visible=True)
    options.first.wait_for(state="visible", timeout=20000)
    time.sleep(0.5)
    texts = [t.strip() for t in options.all_inner_texts()]
    best = pick_option(texts, target)
    if best is None and search.count():  # widen: clear the search and look at every option
        search.first.fill("")
        time.sleep(0.5)
        texts = [t.strip() for t in options.all_inner_texts()]
        best = pick_option(texts, target)
    if best is None:
        page.keyboard.press("Escape")
        raise LookupError(f"no option like {target!r} (saw {texts[:8]})")
    panel.get_by_role("option", name=best, exact=True).first.click()
    time.sleep(0.8)
    return best


def submit_and_read_rows(page, station_option: str) -> dict[int, int]:
    """Submit, wait for the table to show this station, return {year: row index}."""
    page.get_by_text("15M", exact=True).click()
    page.get_by_role("button", name="Submit").click()
    rows = page.locator("table tbody tr")
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        texts = rows.all_inner_texts() if rows.count() else []
        if texts and any(norm(station_option) in norm(t) for t in texts):
            out = {}
            for i, t in enumerate(texts):
                y = row_year(t) if norm(station_option) in norm(t) else None
                if y and y not in out:
                    out[y] = i
            return out
        time.sleep(1)
    return {}


def run_web_backfill(
    cfg: CityConfig,
    years: list[int],
    out: Path,
    only: list[str] | None = None,
    keep_csv: bool = False,
    echo: Callable[[str], None] = print,
) -> dict[str, int]:
    from playwright.sync_api import sync_playwright

    stations: list[Station] = [s for s in cfg.stations if s.cpcb_id and (not only or s.id in only)]
    stations.sort(key=lambda s: (s.cpcb_state or "", s.cpcb_city or "", s.cpcb_name or ""))
    out.mkdir(parents=True, exist_ok=True)
    (out / "csv").mkdir(exist_ok=True)
    manifest = out / "manifest.csv"
    new_file = not manifest.exists()
    this_year = datetime.now(UTC).year
    counts: dict[str, int] = {}

    def target(st: Station, y: int) -> Path:
        return out / "parquet" / f"station={st.id}" / f"year={y}.parquet"

    with sync_playwright() as pw, manifest.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS)
        if new_file:
            w.writeheader()
        browser = pw.chromium.launch(headless=False)
        page = browser.new_context(accept_downloads=True).new_page()
        page.goto(URL, timeout=90000)
        wait_for_form(page, echo)
        current = (None, None)

        for n, st in enumerate(stations, start=1):
            todo = [y for y in years if y == this_year or not target(st, y).exists()]
            if not todo:
                counts["skipped_existing"] = counts.get("skipped_existing", 0) + len(years)
                continue
            echo(f"[{n}/{len(stations)}] {st.cpcb_name}: years {todo[0]}-{todo[-1]}")
            for attempt in (1, 2):
                try:
                    wait_for_form(page, echo)
                    if current != (st.cpcb_state, st.cpcb_city):
                        choose(page, 0, st.cpcb_state)
                        choose(page, 1, st.cpcb_city)
                        current = (st.cpcb_state, st.cpcb_city)
                    option = choose(page, 2, st.cpcb_name)
                    year_rows = submit_and_read_rows(page, option)
                    break
                except Exception as e:  # noqa: BLE001 - one station must not stop the run
                    echo(f"   attempt {attempt} failed: {str(e)[:160]}")
                    current = (None, None)
                    page.goto(URL, timeout=90000)
                    year_rows = None
            if year_rows is None:
                counts["station_error"] = counts.get("station_error", 0) + 1
                continue

            for y in todo:
                row = {
                    "station_id": st.id,
                    "cpcb_id": st.cpcb_id,
                    "year": y,
                    "rows": 0,
                    "bytes": 0,
                    "filepath": "",
                    "error": "",
                    "at": datetime.now(UTC).isoformat(timespec="seconds"),
                }
                t0 = time.monotonic()
                if y not in year_rows:
                    row["status"] = "no_file"
                else:
                    try:
                        btn = (
                            page.locator("table tbody tr")
                            .nth(year_rows[y])
                            .get_by_role("button", name="arrow_downward")
                        )
                        with page.expect_download(timeout=300000) as info:
                            btn.click()
                        dl = info.value
                        row["filepath"] = dl.suggested_filename
                        tmp = out / "csv" / f"{st.cpcb_id}_{y}.csv"
                        dl.save_as(tmp)
                        content = tmp.read_bytes()
                        if not keep_csv:
                            tmp.unlink()
                        df = cpcb.parse_raw_csv(content, st.id)
                        if df.height and not (df["time_ist"].dt.year() == y).all():
                            raise ValueError(f"timestamps outside {y}")
                        target(st, y).parent.mkdir(parents=True, exist_ok=True)
                        df.write_parquet(target(st, y), compression="zstd")
                        row.update(
                            status="ok",
                            rows=df.height,
                            bytes=len(content),
                            error=check_filename(dl.suggested_filename, y, st.cpcb_id),
                        )
                    except Exception as e:  # noqa: BLE001
                        row.update(status="error", error=str(e)[:300])
                    time.sleep(PAUSE_DOWNLOAD_S)
                row["seconds"] = round(time.monotonic() - t0, 1)
                w.writerow(row)
                fh.flush()
                counts[row["status"]] = counts.get(row["status"], 0) + 1
                echo(f"   {y}: {row['status']} {row['rows']} rows {row['bytes'] / 1e6:.1f} MB {row['error'][:80]}")
            time.sleep(PAUSE_STATION_S)
        browser.close()
    return counts
