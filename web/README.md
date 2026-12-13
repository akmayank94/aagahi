# web: Aagahi v0.1 website

Next.js 16 (App Router) + Tailwind 4, design direction **C · Breath** (DECISIONS D-031). Reads the hourly files the
pipeline publishes to the Hugging Face dataset `mynkey/aagahi-live` and rebuilds pages at most every 10 minutes (ISR).

Pages: `/` stations overview · `/station/[id]` forecast · `/map` (MapLibre + OpenFreeMap) · `/about` method and scores.

```bash
npm install
npm run dev                                   # reads live data from Hugging Face
AAGAHI_LOCAL_DATA=/path/to/live npm run dev   # or a local folder with latest/*.json
```

Deployed on Vercel (root directory `web/`).
