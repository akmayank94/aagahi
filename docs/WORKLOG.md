# WORKLOG.md — Aagahi work sessions (dates and times in IST)

One line per session: when we worked, and what came out of it. Details live in DECISIONS.md and OUTPUTS.md.
Updated at the start and end of every session.

## Sessions

| Date | Time (IST) | What was done |
|---|---|---|
| Mon 17 Nov 2026 | 00:08 – 04:20 | Foundation night: idea, problem, users, metrics (D-001…D-031); Phase 2 data tests; architecture diagram; roadmap; name **Aagahi**, design **C · Breath**; repo skeleton B0 pushed to GitHub (03:42); project report skeleton |
| 17 Nov – 11 Dec | — | Pause (no work) |
| Sat 12 Dec 2026 | 00:19 – 02:40 | Recap; Hugging Face repos + GitHub secrets; **B2 live pipeline**, first hourly run 00:51; **cron-job.org hourly trigger 01:47**; VS Code + uv set up on laptop (28 tests pass); CPCB DevTools capture started |
| Sat 12 Dec 2026 | 09:48 – 11:30 | CPCB encrypted site analysed; plain routes dead → Playwright website downloader; station crosswalk 55/56; **487 CPCB station-years downloaded (laptop) and uploaded (431 MB)**; B1 history job: hourly data, coverage, baselines |
| Sun 13 Dec 2026 | 00:05 – 01:20 | CAMS forecasts as issued (Copernicus) scored on the validation winter; raw CAMS −40% bias; CAMS × 7-day ratio best baseline; D-032 + D-006 (M1) proposed |
| Sun 13 Dec 2026 | 17:10 – 18:40 | Status check; work log started; **D-032 and D-006 (M1) approved** (17:15); corrected CAMS live in the hourly job (all 56 stations own factor, median 1.29); **v0.1 website built and deployed: https://aagahi-delta.vercel.app** |
| Sun 13 Dec 2026 | 18:18 – 19:15 | Design round 1 (A Sky, B Field notes, C Instrument; Mayank leaned to C) and round 2 (D Straight answer, E Your day, F Air's mood, G Clear meter), each in English and everyday Hindi: https://claude.ai/artifact/VkqNMxygtzMvyHBuBQJoGF. Live site checked on Mayank's phone: OK. D-033/034/035 PROPOSED (free-plan footprint, area search + stations, Hindi + tone). Mayank approved D-033/034/035 (19:10). **Next: Mayank sends his own design images** |
| Sun 13 Dec 2026 | 19:33 – 19:50 | Mayank sent 8 Gemini design images. Round 3 on the canvas: 1 Ledger, 2 Dusk, 3 Halo (phone + laptop each, EN/हिं, 5 groups, real 56-station map, likely-range band). Fixed facts from the images (NAQI scale, no fake "updated 4 min ago", no NO₂). **Waiting for Mayank's pick** |
| Sun 13 Dec 2026 | 19:59 – 20:25 | Mayank picked **Ledger** (with a real map) and asked to build the decisions first. **D-033/034/035 built:** static site + Pages workflow, Hindi + six groups, area search; station scan found **22 more monitors → 78 stations**; first 78-station run ok. Pages switched on by Mayank (20:23); **site live at https://akmayank94.github.io/aagahi/** (20:27); Vercel paused + builds skipped. Next: Mayank checks the live site on his phone, then Ledger redesign + documentation pages |

## Running clocks (things that finish on their own)

| What | Started | Ends / due | Status |
|---|---|---|---|
| **B2 acceptance test**: ≥ 95% of hourly runs succeed for 7 consecutive days | Sat 12 Dec 01:47 (cron-job.org on) | **Sat 19 Dec 01:47** | 13 Dec 17:11: 41 of 41 finished runs succeeded (1 running), no missed hour |
| GitHub token used by cron-job.org | 12 Dec 2026 | **expires 11 Dec 2027**: renew in early Dec 2027 | OK |
| Validation winter 2024-25 | — | used for all tuning | in use |
| Held-out test winter 2025-26 | — | **scored once only, in B3** | untouched (test-run counter 0) |
