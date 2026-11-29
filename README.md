# Hospital EV hubs, Greater Cairo (GIZ GIW26 hackathon, Track 2)

Do solar-canopy EV charging hubs at hospitals pay? A geospatial and operations-research study of 515 candidate hospitals in Greater Cairo, with an interactive map (MapLibre + deck.gl), three business structures and an honest verdict: **not as an EV-led business in the base case; investable only under fast EV adoption, slower station build-out and about 30% lower capex, and then best as host-financed solar with a charger-only operator.**

- `docs/PITCH.md` problem, data, method, results, business model, 10-minute video storyboard
- `docs/BUSINESS_MODEL.md` verdict, structures, regulation (verified vs unverified), self-challenge
- `docs/OR_MODEL.md` demand, Erlang-C, dispatch LP, portfolio MILP, baselines
- `docs/DATA_SOURCES.md`, `docs/ASSUMPTIONS.md`, `docs/REFERENCES.md`, `docs/research/web_research.md`
- `web/` the app: `cd web && python3 -m http.server 8765`
- `scripts/` pipeline (01-05 data, 06-13 analysis; `scripts/run_analysis.sh`). Python venv: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`. Raw data is git-ignored; scripts 01-03 and 05 regenerate it (05 needs a TomTom key in a local .env, never committed).

Reuses data and code from the sibling project cairo-solar-ev-hubs (see docs/REFERENCES.md).
