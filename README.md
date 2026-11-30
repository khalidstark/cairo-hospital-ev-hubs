# Hospital EV hubs, Greater Cairo (GIZ GIW26 hackathon, Track 2)

Do solar-canopy EV charging hubs at hospitals pay? Hospitals look like good hosts: large car parks, a 24-hour load, long dwell times and an existing grid connection. This repo is a geospatial and operations-research study of 515 candidate hospitals in Greater Cairo, with an interactive map (MapLibre + deck.gl), three business structures and an honest verdict: **not as an EV-led business in the base case; investable only under fast EV adoption, slower station build-out and about 30% lower capex, and then best as host-financed solar with a charger-only operator.** Demand is modelled, not observed, and the model cannot rank individual hospitals with confidence (see Limitations).

![Map of the 515 candidate hospitals, base scenario: no site has a positive NPV](docs/img/app-desktop.png)

*Map view, base scenario, structure S2. Marker size is modelled 2030 demand; colour is 12-year NPV. Every marker is red: no site pays.*

| | |
|---|---|
| ![Hospital card for Nasser Institute](docs/img/app-hospital-card.png) | ![Verdict view](docs/img/app-verdict.png) |
| Hospital card (Nasser Institute, the top 2035 demand site): estimated beds, vehicles per day, modelled demand split into visitors and catchment public, canopy size, charger counts from the queueing model. | Verdict view: number of hospitals with positive NPV per scenario (0 base, 40 upside, 247 upside with capex -30%, under S2) and the reasons. |
| ![Rollout plan in the upside + capex -30% scenario](docs/img/app-rollout-upside.png) | <img src="docs/img/app-mobile.png" width="210" alt="Mobile map view"> <img src="docs/img/app-mobile-card.png" width="210" alt="Mobile hospital card"> |
| Rollout plan from the portfolio MILP. **This is the upside + capex -30% scenario, not the base case**: 44 hubs, USD 7.99 M, NPV +1.15 M, built 2028-2034. In the base case this tab shows zero hubs. | Mobile layout (390 px): map with bottom sheet, and the same hospital card. |

The repo has no separate analysis figures; the charts are the ones inside the app.

## Key results

All money in USD at EGP 53.8 per USD. Sources: `docs/BUSINESS_MODEL.md`, `docs/OR_MODEL.md`, `web/data/meta.json`.

| Result | Number |
|---|---|
| Candidate hospitals | 854 hospital sites (234 OSM campuses + 620 added from Overture places), 515 with an estimated 100+ beds |
| Hospitals with positive NPV, base case, any structure, any build year 2026-2034 | **0 of 515**. The MILP selects zero hubs at every budget |
| Naive portfolios in the base case (USD 8 M capex) | lose USD 1.2-1.8 M |
| Modelled demand, median candidate | 68 kWh/day today, 138 in 2030, 236 in 2035. Top candidate (Nasser Institute): 436 in 2030, 766 in 2035 |
| Break-even demand, standard hub (4 AC 22 kW + 2 DC 60 kW, capex USD 56 k), chargers only, 14% over 12 years | about **820 kWh/day** (headline figure). With a 100 kWp canopy at USD 850/kWp: about 1,430 kWh/day |
| The same break-even for a hub that actually meets the 20% wait target | The 4 AC + 2 DC hub cannot serve 820 kWh/day within the queue target. A queue-feasible hub breaks even at **1,080 kWh/day** (12 AC + 2 DC, USD 74 k) with the hourly design, and 2,000 kWh/day (32 AC + 3 DC) with the original stationary design. The honest break-even is higher than the headline, not lower |
| Share of hub energy from hospital visitors and staff, 2030 | about **12%** (20 of 172 kWh/day on average). The other 88% is catchment public demand |
| Battery | saves USD 0 per year under the real flat tariffs. Under an illustrative time-of-use tariff, payback is 19-27 years (`08_dispatch_lp.py`) or about 15 years (hourly LP, different set-up; the two are not comparable) |
| Canopy at USD 850/kWp | loses at every tested hospital tariff over 12 years. Rooftop PV at USD 550/kWp is positive over 25 years (+174 USD/kWp at EGP 2.79/kWh) |
| Upside corner (`upside_cheap`: fast adoption, station elasticity 0.3, capex -30%, USD 8 M budget) | S2 host-financed canopy: 44 hubs, USD 8.0 M, NPV +1.15 M. S2 chargers only: 48 hubs, USD 4.0 M, +1.25 M. S1: 31 hubs, +0.57 M. S3: 35 hubs, +0.64 M |
| Same corner with the hourly queue design (real population surface) | S2 +1.46 M. Almost all of the gain is the less conservative queue treatment, not better-known demand |
| Middle `upside` case (fast adoption only) | S2: 17 hubs, +0.20 M. S1: 8 hubs, +0.04 M. S3: none |

What these results mean, stated plainly:

- **The hospital is a host, not a customer.** A "hospital EV hub" is mostly a neighbourhood charging site that happens to sit in a hospital car park. Ranking hospitals is mostly ranking neighbourhoods (population within 3 km, existing charger density).
- **The upside corner is a tail case, not a forecast.** It needs three favourable assumptions at once, and two of them (faster adoption, slower station build-out) partly contradict each other.
- **The structure ranking is partly an accounting artefact.** The three NPVs are on different party bases, and the +1.25 M vs +1.15 M difference is inside model noise. The robust results are the base-case verdict and the break-even demand.
- **The MILP gains over naive rankings (21-128%) overstate the value of optimisation**: the naive baselines build every site that fits the budget regardless of NPV sign, in a single year. A fair heuristic was not run.
- **No individual hospital can be named with confidence.** The mean probability that a point-estimate top-25 hospital is really in the top 25 is 0.10.

## Data sources

Fetched 2026-11-29. Bounding box lon 31.0-31.9, lat 29.7-30.3. Full table with row counts and scripts: `docs/DATA_SOURCES.md`. Parameters and their status: `docs/ASSUMPTIONS.md`. References: `docs/REFERENCES.md`, `docs/research/web_research.md`.

| Source | What it is | Licence / date |
|---|---|---|
| OpenStreetMap via Geofabrik Egypt extract | 291 hospital objects clustered into 234 campuses; 950 parking objects; buildings, roads, substations, HV lines | ODbL, snapshot 2026-11-29 |
| Overture Maps buildings, release 2026-11-18.0 | 1,500,014 footprints in the bbox (Microsoft, Google, OSM); height on 0.14%, floors on 0.2% | ODbL / CDLA-Permissive per source |
| Overture Maps places, category hospital | 3,078 rows; 620 added to the OSM campuses after de-duplication | CDLA-Permissive 2.0 |
| Wikidata hospitals in Egypt | 516 rows, 44 in the bbox, 0 with a bed count | CC0 |
| WorldPop Egypt 2020, 3 arc-second, unconstrained | population within 1 km and 3 km of each hospital (20.9 M people in the bbox) | CC BY 4.0 |
| PVGIS 5.3 | yield grid (54 points, 1,705-1,839 kWh/kWp/yr; 1,705-1,814 across hospitals after interpolation) and hourly 2020 series | EC JRC, free reuse |
| Existing EV chargers: TomTom Search + OSM | 460 stations, 95 DC | TomTom API terms; only derived aggregates are committed |
| TomTom per hospital | traffic flow, EV stations within 2 km, parking POIs within 300 m, 613 hospitals queried | TomTom API terms |
| Web research on regulation, tariffs, EV market, beds | each item labelled verified or unverified | cited in `docs/REFERENCES.md`, accessed 2026-11-29 |

### What is not real, or is assumed

- **Charging demand is modelled, not observed.** There is no charger utilisation data in this repo. Demand is a share of a national fleet path (11,100 EVs in 2026, 52,000 in 2030, 159,000 in 2035) with an unproven location premium: the average hospital hub is modelled about 54% busier than the system average of 53 kWh/day per mapped station. That premium favours viability, so the true base case is, if anything, worse.
- **Bed counts are estimates.** Beds = building footprint x floors / 150 m2, floors default to 4. Calibrated on four anchor hospitals (median estimate / reported = 1.08); order of magnitude only, about +-50%. Only about 8 hospitals have a sourced bed count.
- **Parking is mostly unmapped.** Median mapped surface parking within 150 m of a hospital is 0 m2; spaces are estimated as max(mapped area / 25 m2, 0.5 per bed).
- **Tariffs.** Retail AC EGP 3.97 and DC EGP 7.67 per kWh are verified as reported. The EV supply price of EGP 2.74 is derived from them assuming they sit at the caps (circular). The hospital marginal tariff of EGP 2.79 comes from one unverified snippet.
- **Capex.** AC USD 1,500, DC 60 kW USD 18,000 (no Egyptian installed price found), canopy USD 850/kWp (a sibling-project assumption; PV capex sources conflict about 4x).
- **Visitor, staff and plug-in behaviour** (car share, dwell, 50% plug-in rate, 12 kWh per session), discount rates (operator 14%, host 10%), host share and management fee are assumptions.
- **Hourly demand shapes** are partly assumed: the population surface is a survey-time proxy with an assumed night floor and no counter validation, and it describes people arriving, not EV plug-ins.
- **Regulation was read through news reports**, not decree texts. Third-party on-site PPA legality (needed for S2) is open.
- **Not obtained:** EgyptERA decree texts and commercial tariff table, hospital electricity bills, per-hospital visitor counts, hospital parking inventories, the medium-voltage network.

## Method in brief

Depth: `docs/OR_MODEL.md`. Solver: HiGHS 1.16 through SciPy (`linprog`, `milp`).

1. **Demand.** Visitor and staff vehicles from estimated beds x EV share, plus catchment public demand scaled by 3 km population and local charger density.
2. **Charger count.** M/M/c (Erlang C), smallest number of plugs with P(wait) <= 20%. An added hourly variant uses a time-varying M(t)/M/c queue.
3. **Solar canopy + battery.** Hourly dispatch LP on 12 representative PVGIS days, under the real flat tariffs and an illustrative time-of-use tariff (Egypt has no such tariff for this class).
4. **Portfolio.** MILP over 515 hospitals x 9 build years (4,635 binaries) with a budget, a cap of 15 builds per year and a 2 km cannibalisation rule. Reported gaps: <= 0.02% on the portfolio rows quoted above, <= 0.5% on all solves. Baselines: rank by beds, by 3 km population, by 2030 demand, and random.
5. **Finance.** Three structures, 12-year cash flows, NPV at each party's rate, IRR, payback, tornado sensitivity and break-even.
6. **Uncertainty.** Spatial-block split conformal prediction (59 blocks of 5 km) against the only real held-out signal, installed public-charger kW within 3 km. Result: empirical coverage 87.1% at the 90% target, but **the demand proxy has no out-of-block skill** (block-CV R2 -0.04, Spearman 0.03). The 90% interval is x0.08 to x12.8 around modelled demand, which is nearly uninformative about level.

**No machine learning was used for demand**, because there is no labelled target to cross-validate (about 8 sourced bed counts, no utilisation data); an unvalidated model would add false precision.

## Business model and verdict

Depth: `docs/BUSINESS_MODEL.md`, `docs/PITCH.md`.

Three structures were tested:

- **S1 operator-owned.** Operator funds chargers and canopy, pays the host 10% of margin. Worst on every metric except speed.
- **S2 host-financed canopy via PPA.** Host owns the canopy, operator owns chargers and pays a 5% site lease; PPA at 85% of the host tariff. Best wherever anything is positive, but needs a legal basis that is still open.
- **S3 hospital-owned with a 15% management fee.** Works only in the best case; the hospital carries all demand risk.

Margins before fees and host share: AC EGP 1.23 per kWh (USD 0.023), DC EGP 4.93 (USD 0.092). AC energy barely pays for its charger; DC carries the business.

**Verdict.** As an EV-led business, hospital hubs do not pay in the base case under any structure. If adoption stays on the base path, the right answer is not to build charging-led hubs before about 2034-2036; only the cheapest EV-ready preparation is worth doing. The recommended path is chargers first, solar separately: EV-ready bays now at sites with the highest 3 km population and fewest existing chargers, more DC on a utilisation trigger (>= 35% on the first DC unit), and rooftop PV through an ESCO/PPA once a real quote confirms USD <= 600/kWp. A real EPC quote is the single most valuable next action. Batteries should be sold for resilience, not arbitrage.

Regulation: only EgyptERA-licensed companies may sell charging to the public (verified, secondary source). Whether a hospital may resell kWh, and whether a third party may own a canopy and sell to the host, are unverified or open. Financing lines (EBRD GEFF, IFC) are not verified.

## How to run

Web app (static files, no build step; needs internet for the MapLibre and deck.gl CDN scripts and the basemap):

```bash
cd web && python3 -m http.server 8765
# open http://127.0.0.1:8765
```

Open a specific hospital card with a hash, for example `http://127.0.0.1:8765/#h=101` (Nasser Institute).

Pipeline. Python environment:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Data steps (01-05). Raw data is git-ignored; scripts 01-03 and 05 regenerate it. 01 needs the Geofabrik Egypt PBF; 03 streams Overture from S3. 05 calls the TomTom API and needs a TomTom key in a local `.env`, never committed (the key file path is set in `scripts/tt.py`).

```bash
.venv/bin/python scripts/01_extract_osm.py
.venv/bin/python scripts/02_wikidata.py
.venv/bin/python scripts/03_overture.py
.venv/bin/python scripts/04_master.py
.venv/bin/python scripts/05_tomtom_hospitals.py
```

Analysis steps (06-13), from the repo root, after the data steps. The script expects `.venv` and reads some git-ignored files in `data/raw/` (script 12 needs the raw Overture buildings and OSM parking files; script 06 uses the TomTom cache if present):

```bash
bash scripts/run_analysis.sh
```

Uncertainty and hourly steps (not in `run_analysis.sh`):

```bash
.venv/bin/python scripts/14_conformal_demand.py
.venv/bin/python scripts/15_hourly_effects.py
.venv/bin/python scripts/16_hourly_milp.py
```

Scripts 15-16 use the shared population surface if `/Users/khalid/projects/_shared_data/population/READY` exists; otherwise they fall back to assumed hourly profiles.

## Repo layout

```
docs/
  PITCH.md            problem, data, method, results, business model, 10-minute video storyboard
  BUSINESS_MODEL.md   verdict, structures, regulation (verified vs unverified), self-challenge
  OR_MODEL.md         demand, Erlang-C, dispatch LP, portfolio MILP, baselines, hourly design
  DATA_SOURCES.md     datasets, licences, findings about the data
  ASSUMPTIONS.md      every parameter with a verified / derived / sibling / assumed tag
  REFERENCES.md       datasets and regulation sources
  research/web_research.md
  img/                README screenshots
scripts/              01-05 data, 06-13 analysis (run_analysis.sh), 14-16 uncertainty and hourly;
                      hosp_lib.py (demand, queueing), fin.py (cash flows), hourly_*.py, tt.py (TomTom helper)
data/processed/       small committed outputs (master table, MILP and hourly results, logs)
data/raw/             git-ignored
web/                  the app: index.html, css/, js/, data/ (GeoJSON and JSON exported by script 12-13)
```

Reuses data and code from the sibling project cairo-solar-ev-hubs (see `docs/REFERENCES.md`).

## Limitations

- Demand is a modelled share of a national fleet, not observed utilisation. Hospitals do not add captive demand.
- The demand proxy has no measurable skill at predicting where chargers were installed; the uncertainty interval is nearly uninformative, and rankings of individual hospitals are not reliable.
- Bed counts are footprint estimates (+-50%); OSM coverage of Cairo hospitals is incomplete and large campuses are fragmented, so absolute demand at the largest sites is under-stated.
- Parking is largely unmapped; hospital tariffs, loads and willingness to host are unverified.
- The 820 kWh/day headline break-even is for a hub that is not queue-feasible at that load; the queue-feasible figure is 1,080 kWh/day.
- Base-case NPV is non-monotone in demand, because chargers are sized to demand four years ahead. This argues for modular, trigger-based capacity.
- Cannibalisation uses a 2 km Euclidean rule with no network routing; one demand scenario per MILP; no grid-capacity constraint; no hospital meter data.
- FX: with tariffs fixed in EGP and EGP at 70 per USD, NPV falls by USD 22-28 k per site on the top 50.
- Public hospitals have procurement rules; a 12-year exclusive concession may not be allowed.
- PV yield varies only 1,705-1,814 kWh/kWp across hospitals, so solar does not discriminate between sites.

## Data credits and licences

- OpenStreetMap contributors, via Geofabrik (ODbL).
- Overture Maps Foundation, release 2026-11-18.0, including Microsoft ML Buildings and Google Open Buildings (ODbL / CDLA-Permissive).
- Wikidata (CC0).
- WorldPop, Egypt 2020 population (CC BY 4.0).
- PVGIS 5.3, European Commission Joint Research Centre.
- TomTom Traffic Flow and Search APIs (derived aggregates only).
- Basemap in the app: OpenStreetMap contributors, CARTO.
- Regulation, tariff and market sources: `docs/REFERENCES.md`.

The repo has no licence file for the code.
