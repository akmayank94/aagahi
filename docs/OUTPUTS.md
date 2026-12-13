# OUTPUTS.md — Saans measured results

Only measured or run results go here. Each entry records: date, phase, what was run (notebook/script + git commit), data window, and the numbers. Claims on the resume or in the report may only quote numbers from this file.

**Test-run counter** (final-exam season, 2025–26 winter hold-out): 0 runs.

---

## Phase 0–1 (17 Nov 2026)
No measurements. Phases 0–1 are decisions and research only (DECISIONS.md §0).

---

## Phase 2 — Data access

### 2.0 CPCB hourly-AQI mirror, measured by Claude (17 Nov 2026, ~01:30 IST)
- **File:** `Vonter/india-cpcb-aqi/data/cpcb-aqi.parquet` (raw.githubusercontent.com), 15.6 MB.
- **Script:** `saans_audit/inspect_aqi.py`.
- **Contents:** 562,878 station-days × 29 columns; date range **2017-01-01 → 2023-12-31**.
- **Delhi:** 81,148 station-days, **39 stations** by name.
  - Earliest from 2017-01-01: Mandir Marg, Punjabi Bagh, ITO, Sirifort, IHBAS, Shadipur, DTU, R K Puram, NSIT Dwarka.
  - IMD stations from Aug 2017; most DPCC stations from 2018-02-01.
  - Mundka, Pusa DPCC, Sri Aurobindo Marg, Bawana from Jul 2018; Alipur from Nov 2018; IITM Lodhi Road and Chandni Chowk from 2020-11-08.
- **NCR stations by name:** Noida 6, Gurugram 4, Faridabad 4, Ghaziabad 3, Meerut 3, Baghpat 2, Sonipat 1, Hapur 1, Bulandshahr 1.
- **Defect:** the `Station ID` column is wrong. All 39 Delhi stations share one ID (`site_115`) → DATASETS T-9.

### 2.1 Smoke tests T1–T5, run by Mayank on Colab (17 Nov 2026, 01:59 IST)
- **Notebook:** `saans_phase2_smoke_tests.ipynb`; results in `phase2_smoke_results.json`.
- **Runner:** Google LLC, Singapore (country SG), i.e. a foreign cloud IP.

| Test | Result | Measured |
|---|---|---|
| T1 CPCB repository | **FAIL** | `ConnectTimeout` on `airquality.cpcb.gov.in:443` after 60 s. The TCP connection itself never opened. Not yet known whether CPCB blocks foreign IPs or was down → laptop run (Indian IP) pending |
| T2 Open-Meteo weather | PASS with a **gap** | Live forecast: `boundary_layer_height` 100% non-null (120 h). **Historical Forecast, Nov 2022: 0% (168 h). Previous Runs, `_previous_day1`, Nov 2024: 0% (168 h).** ERA5 archive, Nov 2017: 100% |
| T3 CAMS via Open-Meteo | PASS with a **gap** | Live: 288 h, PM2.5 93.8% non-null, last value 2026-11-21 05:00 IST. History: week of 2022-08-01 54.2%; Nov 2022 100%; Nov 2023 100%. **`pm2_5_previous_day1`: 0% (192 h)** → no as-issued CAMS through Open-Meteo |
| T4a OpenAQ | PASS | 97 locations within 25 km, 95 with PM2.5. Providers: CPCB 57, caaqm 23, AirGradient 7, N/A 8, AirNow 1, StateAir NewDelhi 1. Licences listed on 8 (CC BY 4.0 ×7, US Public Domain ×1). PM2.5 lag median 150.8 min over all 95; 62 of 95 updated within 3 h. Rate limit 60/min confirmed |
| T4b FIRMS | PASS with an **anomaly** | Limit 5,000 per 10 min confirmed. Archive: MODIS from 2000-11-01, VIIRS S-NPP from 2012-01-20, NOAA-20 from 2018-04-01, NOAA-21 from 2023-03-01; all SP to 2026-07-31. NRT: NOAA-20/21 and MODIS to 2026-11-16, **S-NPP NRT ends 2026-11-02**. Punjab+Haryana box: MODIS SP 2019-11-05 = **306** (11:11–14:25 IST); **S-NPP SP 2024-11-05 = 0** |
| T5 CAMS ADS | **FAIL** (licence) | HTTP 403 "required licences not accepted" |

### 2.2 Follow-up tests T2b / T4a2 / T4b2 / T5, run by Mayank on Colab (17 Nov 2026, 02:18 IST)
- **Notebook:** `saans_phase2b_followup.ipynb`.
- **Files:** `phase2b_results.json`, `openaq_delhi_pm25_locations.csv` (analysed by Claude with pandas).

**T2b — weather variables in the Historical Forecast archive, Delhi, 1–7 Nov (share of 168 h non-null)**

| Model | 2022: mixing height | 2022: T2m / T850 / wind / RH / SW / low cloud | 2024: mixing height | 2024: others |
|---|---|---|---|---|
| best_match | 0 | 1 / 1 / 1 / 1 / 1 / 1 | **1** | all 1 |
| gfs_seamless | 0 | 1 / 1 / 1 / 1 / 1 / 1 | **1** | all 1 |
| gfs_global | 0 | 1 / 1 / 1 / 1 / 1 / 1 | **1** | all 1 |
| ecmwf_ifs | 0 | 1 / **0** / 1 / 1 / 1 / 1 | **1** | T850 = 0, others 1 |
| ecmwf_ifs025 | 0 | all 0 | 0 | others 1 |
| icon_seamless | 0 | all 0 | 0 | others 1 |
| jma_seamless | 0 | 1 / 1 / 1 / 1 / **0** / 1 | 0 | SW = 0, others 1 |
| gem_seamless | 0 | all 0 | 0 | others 1 |
| cma_grapes_global | 0 | all 0 | 0 | others 1 |

- Previous Runs API: HTTP 400 for every model. **Cause: a bug in Claude's request** (`temperature_850hPa_previous_day1`; a pressure-level variable with a previous-day suffix fails the whole request) → re-test T2c.

**T4a2 — OpenAQ, 95 PM2.5 locations within 25 km of central Delhi** (run 02:18 IST)
- `isMonitor = True`: 79. **Active in the last 24 h: 63.**
- Active by provider: CPCB 48, N/A 8, AirGradient 6, AirNow 1. **caaqm 0 of 21** (all dead, last data 1,478–3,111 days ago); CPCB 9 inactive (old IDs, e.g. DTU id 13, ITO "Income Tax Office" id 103, Mandir Marg id 236).
- **Active agency stations** (by name suffix): 56 (DPCC 27, IMD 9, UPPCB 9, CPCB 6, IITM 3, HSPCB 2).
- 8 active agency stations have `isMonitor = False` (IIT Delhi IITM, Talkatora Garden, JNU, Commonwealth Sports Complex, IGNOU Maidan Garhi, Cantonment Area, Khora, Ved Vihar-Loni).
- **Age of the latest value:** 168.9 min for 47 of 48 active CPCB-provider stations (one at 183.9). AirGradient 48.9 min; AirNow 738.9 min. Mean 168.7, min 48.9, max 738.9.
- Two locations without `datetimeLast`: IGI Airport (id 15), Civil Lines (id 16).
- **Co-located active pair:** Pusa IMD (id 5404) and Pusa DPCC (id 6356) report identical coordinates (28.6396, 77.1463) → series check in the build phase.

**T4b2 — FIRMS fires in the Punjab + Haryana box on 5 November (count / FRP sum, MW)**

| Sensor | 2023 | 2024 | 2025 |
|---|---|---|---|
| MODIS_SP | 677 / 12,348 | 239 / 3,066 | 14 / 533 |
| VIIRS_SNPP_SP | 3,592 / 24,633 | **0** | 357 / 1,567 |
| VIIRS_NOAA20_SP | 2,209 / 15,880 | 344 / 1,909 | 233 / 1,232 |
| VIIRS_NOAA21_SP | 2,823 / 20,212 | 483 / 3,221 | 198 / 1,263 |

- NRT last 2 days (16–17 Nov 2026): NOAA-20 691, NOAA-21 487, MODIS 671.
- VIIRS detection times span about 07:24–21:47 UTC (12:54–03:17 IST, i.e. day + night passes).

**T5 — CAMS ADS archive: PASS**
- Request: 2024-11-10, 00 UTC run, leads 0–72 h every 3 h, PM2.5 + PM10, area N29.2 W76.8 S28.2 E77.8.
- Result: 38,745 bytes; **41.2 s including queue** (accepted → running → successful); file `data_sfc.nc`; dims forecast_period 25 × reference_time 1 × lat 3 × lon 3; variables `pm2p5`, `pm10`; **units kg m⁻³**.

**Conclusions from 2.2:**
1. GFS pinned (D-027).
2. Mixing-height ablation (D-012).
3. ADS is the as-issued CAMS source (D-013).
4. CPCB data reaches OpenAQ about 2 h 50 min late → M7 redefined, delay simulated in training (D-028).
5. OpenAQ station rules (D-011).
6. S-NPP excluded (D-015).

### 2.3 T1 from Mayank's laptop + T2c (17 Nov 2026, 02:52 IST)
**T1 — CPCB from an Indian IP** (runner: Bharti Airtel, Haryana, country IN)
- `POST /dataRepository/all_india_stationlist` → **HTTP 404 in 0.1 s**. The server answered immediately.
- Compare with Singapore (Google cloud): TCP connect timeout after 60 s.
- **Conclusions:**
  - (1) CPCB **answers Indian IPs and drops foreign cloud IPs**, so cloud runners cannot use CPCB (D-011 live = OpenAQ).
  - (2) The undocumented endpoint used by `Vonter/india-cpcb-aqi/fetch.py` **no longer exists at that path**, so the history download method must be rediscovered (build phase B1) → DATASETS T-17.
- T2/T3 re-ran from India with the same results as from Singapore.

**T2c-A — GFS (`gfs_seamless`) mixing height in the Historical Forecast archive** (share of 1–7 of each month non-null)
- Nov 2022 → Aug 2024: **0.0** every month.
- **Sep 2024: 0.76**; Oct 2024: 1.0; Nov 2024: 1.0.
- So the archived mixing height **starts in the first week of September 2024**.

**T2c-B — Previous Runs API (forecast as issued 1 and 3 days earlier), Delhi, 1–7 Nov of each year** (share non-null; identical for day 1 and day 3)

| Variable | GFS 2022 | GFS 2023 | GFS 2024 | GFS 2025 | ECMWF-0.25 2022/23 | ECMWF-0.25 2024/25 |
|---|---|---|---|---|---|---|
| temperature_2m | **1** | **1** | 1 | 1 | 0 | 1 |
| wind_speed_10m | 0 | 0 | 1 | 1 | 0 | 1 |
| relative_humidity_2m | 0 | 0 | 1 | 1 | 0 | 1 |
| shortwave_radiation | 0 | 0 | 1 | 1 | 0 | 1 |
| cloud_cover_low | 0 | 0 | 0 | 0 | 0 | 0 |
| boundary_layer_height | 0 | 0 | 0 | 0 | 0 | 0 |
| temperature_850hPa | HTTP 400 (pressure levels not supported with `_previous_dayN`) | ← | ← | ← | ← | ← |

- `best_match` = same pattern as GFS.
- **Conclusions:**
  - Weather **as issued at a known lead time** exists for the core surface variables (T2m, 10 m wind, RH, shortwave) **only from Nov 2024**; T2m back to 2022.
  - Low cloud, mixing height and T850 are **not** available lead-exact at all.
  - The stitched Historical Forecast (short lead) has all of them from 2022, except mixing height (from Sep 2024).
  - → D-012 amendment (test-honesty rule) and v1 feature list (D-029).

### 2.4 B0 repo skeleton (17 Nov 2026, 03:55 IST)
- **What was built:** monorepo `aagahi` (one commit, `cff6da2`).
  - `pipeline/`: uv package with a Typer CLI (`version`, `check-config`, `aqi`; `ingest`/`forecast`/`publish` say which build phase adds them).
  - `aagahi.aqi`: PM-based Indian NAQI. Severe-band upper breakpoint is marked provisional until checked against the CPCB document in B1.
  - `aagahi.units`: kg/m³ → µg/m³ conversion, with a check for values that were never converted (T-14).
  - `aagahi.config`: loads `configs/delhi-ncr.yaml` and rejects `best_match` (D-027), VIIRS S-NPP (D-015b), duplicate station IDs and bad coordinates.
  - `configs/delhi-ncr.yaml`: 56 agency stations active on OpenAQ (DPCC 27, IMD 9, UPPCB 9, CPCB 6, IITM 3, HSPCB 2); `cpcb_id` left empty for the B1 crosswalk.
  - Plus `docs/` (all six md files + diagram), `notebooks/phase2/`, README, MIT LICENSE, .gitignore (data, models and secrets never committed), `.env.example`, GitHub Actions CI.
- **Results (fresh clone, Python 3.12.3):** ruff lint clean; format check clean; **24/24 tests pass** (0.28 s); `aagahi check-config` OK.
  - Example check: `aagahi aqi --pm25 180 --pm10 300` → AQI 346 · Very Poor (99/129 × (180−121) + 301 = 346.3 ✓).
- **Not yet done:** the push to GitHub. Mayank creates an empty public repo `aagahi`, then Claude attaches and pushes it, or Mayank uploads the zip.

---

## Build phase B2 — live pipeline

### 3.1 First live hourly run (12 Dec 2026, 00:51 IST · GitHub Actions run 48857258719, commit 96f00d3)
- **Trigger:** manual dispatch. Total time 2 min 25 s. The job itself took about 50 s, most of it spent on rate-limited OpenAQ calls.
- **OpenAQ:** all 56 configured stations matched to pm25/pm10 sensors (0 missing); 0 failed sensor calls; **2,032 hourly values** in the last 26 h.
- **Cleaning:** duplicates 0, out of range 0, fillers 0, stuck runs 0 → 2,032 kept. All values passed the pandera contract.
- **Data age:** latest hour starts 16:30 UTC; **171 min old at run time** (Nov measurement: 168.9 min, OUTPUTS §2.2). 56/56 stations reporting.
- **Hour labels:** OpenAQ hours for Indian stations start at :30 UTC, which is the IST hour boundary. The forecast is issued on the UTC hour.
- **Open-Meteo:** GFS (`gfs_seamless`) weather 6,720 rows and CAMS global 6,720 rows (56 stations × 120 h); both passed their contracts.
- **Forecasts archived:** 15,768 rows, persistence + cams_raw, leads 1–72 h.
  - CAMS is about 3 h short at the far end for some stations: the last hours of the Open-Meteo CAMS window are null and are dropped.
- **Uploads:** archive to `mynkey/aagahi-data`, live JSON to `mynkey/aagahi-live` (the HF namespace is `mynkey`).
- **Tests:** 28 offline tests, including an end-to-end run on fake responses and an OpenAQ-outage case; CI green.
- **Open items:**
  - (1) cron-job.org trigger (D-020); until it is set up, GitHub's schedule at minute 41 is the interim trigger.
  - (2) A file-count plan: 5 files per hour is about 44k files a year, so a nightly compaction is needed (B4).
  - (3) B2 acceptance needs 7 consecutive days.
  - (4) The arrival-time histogram and the ADS ↔ Open-Meteo CAMS parity test are still to do.

### 3.2 cron-job.org trigger (12 Dec 2026, 01:47 IST)
- **Setup:** cron-job.org job "Aagahi hourly", `41 * * * *` UTC, POST to the `workflow_dispatch` endpoint.
  - Auth: a fine-grained GitHub token limited to `aagahi` with Actions read/write; expires 2027-12-11. **Renew it before then.**
- **Test run:** HTTP **204 No Content** in 1.33 s, and it started hourly run #2 (run 48867249516), which succeeded in 2 min 32 s.
- **GitHub's own `schedule` (minute 41):** no run at 19:41 or 20:41 UTC, the first two slots after it was added. That is the delay/skip behaviour D-020 predicted, so the `schedule` trigger was removed and cron-job.org is the only timer.

### 3.3 CPCB history access + crosswalk (12 Dec 2026, 09:50–10:40 IST)
- **DevTools capture (Mayank's laptop, Indian IP):** the CAAQMS Data Repository page calls `insight_proxy_api_v2_0/service.php` (POST) 8 times, plus `caaqms-common/dataRepository/download-excel-fileEnc?file_name=…` (GET).
  - All bodies are CryptoJS AES with a passphrase (prefix `U2FsdGVkX1`).
  - The HAR held only Fetch/XHR entries, so the JS bundle with the key was not captured. We did not need it.
- **Plain endpoints:** vayuayan 0.3.0 (MIT, saketlab) calls unencrypted twins: `file-path` (POST JSON `{station_id, station_name, state, city, year, frequency, dataType}`) and `download-excel-file?file_name=<filepath>` (GET).
  - Its code says no token is needed for these two. Not yet tested from India (next step: `aagahi backfill-cpcb --probe`).
- **Sample file:** `Raw_Data_2024_site_301_anand_vihar_delhi_dpcc_15M_3.csv`, 3.67 MB, CSV (not Excel).
  - **Shape:** 35,136 rows = 366 days × 96; columns: `Timestamp` + 24 measurements with units in their names (PM2.5, PM10, NO, NO2, NOx (ppb), NH3, SO2, CO (mg/m³), O3, BTX, AT, RH, WS, WD, RF, TOT-RF, SR, BP, VWS).
  - **PM2.5:** missing 21.4% (7,509 of 35,136). By month: Jan 1.8%, Mar 51.5%, Sep 42.1%, Nov 7.7%. Mean 144 µg/m³; Nov mean 312.
  - **Cap:** maximum exactly 998 for PM2.5 and PM10 (T-1 confirmed). PM2.5 ≥ 990: 6 rows; PM10 ≥ 900: 355 rows.
  - **Hourly inside 15-min:** in 4,202 of 6,321 complete hours, the four 15-min PM2.5 values are identical → aggregate to hourly (T-20).
  - Timestamps read as IST. Start vs end of period still to verify against the OpenAQ archive.
- **Crosswalk (B1):** CPCB directory snapshot (vayuayan) → **55/56 stations** given `cpcb_id`, matched by station name with agency mapping IMD→IITM. Lodhi Road pair resolved by coordinates: IMD = `site_109`, IITM = `site_5395`.
  - Unmatched: Prashant Garden, Khora (UPPCB), not in the snapshot.
  - **Coordinates replaced by CPCB's** for 5 stations differing > 0.5 km (T-19): North Campus 6.53 km, Pusa DPCC 2.69, Pusa IMD 2.67, Aya Nagar 2.16, Sector-1 Noida 1.16.
- **Code:** `aagahi backfill-cpcb` (resumable, manifest.csv, `--probe` diagnostic, `--upload` to `aagahi-data/raw/cpcb_15min/`); 34 tests.

### 3.4 CPCB download route (12 Dec 2026, 10:00–10:30 IST, Mayank's laptop)
- `file-path` (plain JSON) **works**: site_301, 2024 → `/Raw_data/15Min/2024/site_301_15Min.csv`.
- **All 6 plain download ways → HTTP 404:** `download-excel-file` (with and without the leading slash), `download-file`, legacy `/dataRepository/download_file`, static `/Raw_data/...`, `/caaqms-common/Raw_data/...`.
  - Only the website's encrypted `download-excel-fileEnc` remains.
- **Decision:** drive the public website with Playwright (`aagahi backfill-cpcb-web`) instead of extracting the site's encryption key. A person types the **captcha** once; the script never solves it. 2 s pause per download, 3 s per station.
- **Selectors** from two codegen recordings: 3 `ng-select` dropdowns with a "Search..." box, `role=option` items, Submit button, row buttons `arrow_downward`.
  - Website station names differ in spacing from CPCB's own directory ("Sector-125, Noida - UPPCB" vs "Sector - 125, Noida - UPPCB"), so options are matched after normalising.

### 3.5 CPCB history archive + B1 history report (12 Dec 2026)
- **Download (Mayank's laptop, `backfill-cpcb-web`, 10:25–10:55 IST):** 55 stations × 2017–2026 → **487 files ok, 62 no_file, 0 errors**.
  - no_file = stations that did not exist yet: Cantonment, Commonwealth Sports Complex, IGNOU, JNU, Talkatora Garden, Ved Vihar-Loni (2026 only); IIT Delhi (2025–26).
  - 2026 files: 33,120 rows (to ~11 Dec 2026).
- **Upload:** 488 files, **431 MB** → `mynkey/aagahi-data/raw/cpcb_15min/` (parquet + manifest.csv).
- **History job (GitHub Actions run 48938037794, commit 344b806, 70 s):** **4,240,608 hourly rows** (15-min means per IST hour).
  - **Hourly cleaning, PM2.5:** out of range 44, fillers (985/999/1000) 366, stuck runs ≥ 6 h **7,235**, kept **3,420,473**.
  - **Hourly cleaning, PM10:** out of range 10, fillers 374, stuck 4,509, kept 3,323,424.
- **PM2.5 coverage (% of hours valid):**
  - Median per year: 2017 45% (21 stations), 2018 90% (39), 2019–2025 95–96% (44–49 stations), 2026 90% (55).
  - Station-years ≥ 75%: 2017 5/21; 2018 31/39; 2019 41/44; 2025 46/49.
  - 28 station-years < 50%: mostly 2017, plus Chandni Chowk 2020/23/24, Lodhi Road IITM 2020/23/26, NISE Gwal Pahari 2024, Teri Gram 2025, Sector 30 Faridabad 2025.
  - **→ training uses 2018 onward** (2017 too sparse).
- **Timestamp check (CPCB hourly vs our live OpenAQ archive, 11–12 Dec 2026, PM2.5):** best shift **0 h** (MAE 4.81 µg/m³ over 1,054 pairs) vs 13.4 at −1 h and 20.2 at +1 h, so **the same clock** (CPCB label = start of the IST hour = OpenAQ period start).
  - Only 13% of pairs agree within 0.5 µg/m³: the live OpenAQ hourly value and the archived CPCB value differ by ~5 µg/m³ on average (T-21).
- **Baselines, validation winter 2024-11-01 → 2025-02-28, hourly PM2.5, MAE µg/m³, 3-h data delay:**

| lead | persistence | diurnal (same hour, latest usable day) | weekly |
|---|---|---|---|
| 1 h | **52.4** | 60.8 | 89.6 |
| 6 h | 72.0 | **60.8** | 89.6 |
| 12 h | 77.3 | **60.8** | 89.6 |
| 24 h | **70.2** | 71.2 | 89.6 |
| 48 h | 78.0 | **75.9** | 89.6 |
| 72 h | 82.3 | **81.0** | 89.6 |

  - Best simple baseline per lead: 52.4 / 60.8 / 60.8 / 70.2 / 75.9 / 81.0.
  - CAMS raw (as issued, ADS archive) is still to be scored before D-006 is frozen.
  - The 2025–26 winter (final test) was **not** touched. Test-run counter still 0.

### 3.6 CAMS as issued: validation-winter score (13 Dec 2026, runs 49011082846 + 49012632763)
- **ADS download:** 8 requests × 15 days, 00 UTC runs 2024-11-01 → 2025-02-28, leads 0–120 h / 3 h, PM2.5 + PM10, box N29.6 W76.4 S27.8 E78.0. About 0.1 MB per request; whole job ≈ 12 min including queues.
  - Bilinear to 55 stations, kg/m³ → µg/m³.
  - Saved to `aagahi-data/processed/cams_ads_stations_2024-11-01_2025-02-28.parquet`.
- **Alignment:** CAMS value at :00 UTC compared with the CPCB hour that starts at :30 UTC.
- **Per-lead table is misleading on its own:** each lead of a 00 UTC run is a fixed time of day (lead 36 = 17:30 IST, the cleanest hour: MAE 48.6). The fair score pools leads h+12 … h+33, i.e. every issue hour of the day, assuming a run is usable from run + 12 h (**assumption, to verify**).
- **CAMS raw is biased low by about 62 µg/m³** (CAMS mean ≈ 100 vs observed ≈ 160, about −40%) at every horizon.
- **Fair comparison, hourly PM2.5 MAE µg/m³ (validation winter):**

| horizon | best simple baseline (§3.5) | CAMS raw | **CAMS × 7-day station ratio** | ratio bias |
|---|---|---|---|---|
| 6 h | 60.8 (diurnal) | 75.6 | **59.0** | −0.9 |
| 12 h | 60.8 (diurnal) | 75.7 | **60.1** | −1.2 |
| 24 h | 70.2 (persistence) | 76.2 | **61.7** | −2.5 |
| 48 h | 75.9 (diurnal) | 77.5 | **65.5** | −2.5 |
| 72 h | 81.0 (diurnal) | 77.9 | **68.0** | −3.5 |

- **CAMS × ratio:** each station's ratio Σobs/ΣCAMS over the previous 7 runs (leads 0–21 h only, so no look-ahead), clipped 0.5–4.
  - It beats every simple baseline at every horizon: −12% at 24 h, −14% at 48 h, −16% at 72 h vs the best simple one. Bias is near 0.
- **Raw CAMS is worse than "latest reading" up to 48 h.**
- **Caveat:** CAMS rows are 3-hourly valid times with a ratio available (n ≈ 42–43 k per horizon); the simple baselines use every hour. Same winter, different but overlapping samples. B3 re-scores everything on one common sample.

### 3.7 D-032 live: first hourly run with CAMS × 7-day ratio (13 Dec 2026, 16:30 IST · run 49105732066, commit 950bd51)
- **State ok:** 56/56 stations reporting, data age 198 min.
- **OpenAQ window now 170 h:** 16,729 hourly values kept. **Stuck rule removed 71 hours**; no range or filler problems.
- **Correction factors (PM2.5, obs/CAMS over the last 7 days):** median **1.29**, range 0.79–1.99. **All 56 stations** have their own ratio (no city fallback needed).
  - On the validation winter the implied mean factor was ≈ 1.6. This week CAMS is less low (median 1.29).
- **Forecast rows:** 23,904 (persistence + cams_raw + cams_ratio). Headline = `cams_ratio`. Ratios are archived per run in `cams_ratios/`.

---

## v0.1 website

### 4.1 First deployment (13 Dec 2026, ~18:30 IST)
- **Code:** `web/`, Next.js 16.5.1 (App Router, Turbopack) + Tailwind 4.3, DM Sans, Breath tokens (D-031). Commit 7b2e810.
- **Hosting:** Vercel Hobby project `aagahi` (prj_EfgharZ4WX78CVmhFa0yFdUOnQn5), root `web/`, framework nextjs, Node 22.
  - **Production URL: https://aagahi-delta.vercel.app** (`aagahi.vercel.app` was already taken).
  - First build ~26 s, READY. Function region set to bom1 (Mumbai) from the next deployment (first one ran in iad1).
- **Live check of the home page:** real data from `mynkey/aagahi-live`, no late-data banner.
  - "Most stations: Moderate. Tomorrow: mostly Moderate."
  - Median station AQI 125; worst Nehru Nagar 276 (Poor); latest reading 2:00 pm IST.
  - Now: Satisfactory 18, Moderate 24, Poor 13. Tomorrow (Mon 14 Dec): Satisfactory 21, Moderate 34, Poor 1.
- **Local checks before deploying:** build + type check clean; the home and station pages screenshotted at 390 px and 1280 px with a generated data folder. Fixed blue link colours, a wrapping phone header and tiny chart labels (separate phone/desktop chart).
  - The map could not be checked locally (tile host not reachable from the workspace) → check on the live site.
- **Pages:** `/` (city summary, category mix now and tomorrow, search, sort, "station near me"), `/station/[id]` (orb, tomorrow card + 72 h bars, cleanest 2-hour window, next days, profile advice, hourly chart, source note), `/map`, `/about` (method, validation scores, limits, credits).
  - ISR every 10 min. Late-data banner when the newest reading is > 5 h old or the run is not ok.


### 4.2 D-033/034/035 built (13 Dec 2026, 20:00–20:25 IST · commits b5c1a1e, 3ee37e0)
- **D-033 static site:** `next build` with `output: "export"` → 61 static pages before the new stations (now 83: 78 stations + home, map, about, 404). No server code; the browser fetches `latest/*.json` from Hugging Face and refreshes every 10 min.
  - Built under `/aagahi` (GitHub Pages path) and checked locally with sample data: home, station and search pages load in English and Hindi with no page errors.
  - `pages.yml`: build **passes** on GitHub Actions; deploy waits for Pages to be switched on in the repo settings (the Pages settings API is blocked from Claude's session).
- **D-035 Hindi + groups:** two dictionaries (en, hi) checked by the TypeScript compiler to have the same keys; advice table 6 groups × 6 categories × 2 languages (72 entries, each a headline + 2 tips). Language from `?lang=hi` or the visitor's last choice. Hindi font: Mukta (self-hosted).
  - Not yet translated: the long "How it works" page (it shows a Hindi notice); it is replaced by the documentation pages in the redesign.
- **D-034 area search:** `configs/delhi-ncr-areas.csv`, 110 localities with English and Hindi names (hand-entered centre points, about ±1 km). Check: "उत्तम" → Uttam Nagar → NSIT Dwarka, 2.9 km.
- **D-034 station scan** (`aagahi stations-scan`, run 49122776515, 20:09 IST): OpenAQ box 76.8–77.8 E, 28.2–29.2 N → 134 locations, **77 active agency monitors**, 56 configured → **22 new**:
  - Delhi: Najafgarh, Narela, NSUT Jaffarpur (DPCC);
  - Haryana: Vikas Sadan + Sector-51 Gurugram, Sector-2 IMT Manesar, Amity Panchgaon (IITM), Sector 11 + New Industrial Town Faridabad, Nathu Colony Ballabgarh, Arya Nagar Bahadurgarh, Murthal Sonipat;
  - UP: Sanjay Nagar + Govindpuram Ghaziabad, Knowledge Park III Greater Noida, 4 in Meerut, Hapur, Baghpat, Baraut.
  - 1 configured station quiet for 24 h: Vasundhara, Ghaziabad (kept; re-checked on the next scan).
  - All 22 added to the config (78 stations). Their CPCB crosswalk (for history) is still to do.
- **First 78-station hourly run** (run 49122987484, 20:11–20:19 IST): state ok; 78/78 stations matched to sensors; **77 reporting** (Baraut's sensor calls failed after retries); 77 stations with their own 7-day ratio (median 1.21); 33,264 forecast rows. Run time 8 min (retries for Baraut), up from ~3 min.
- **Live on GitHub Pages** (13 Dec 2026, 20:27 IST, run 49124250978: build + deploy ok): **https://akmayank94.github.io/aagahi/**. Pages switched on by Mayank (Settings → Pages → GitHub Actions).
  - Vercel project `aagahi` **paused** and set to skip builds (`exit 0`), so it uses nothing from the account. Old URL aagahi-delta.vercel.app no longer serves.
  - Checked from Claude's side: the page shell loads (title, "Loading the latest forecast…"). The live numbers come from Hugging Face in the visitor's browser, which Claude's session cannot reach → Mayank checks on his phone.
