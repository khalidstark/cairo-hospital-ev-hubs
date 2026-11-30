# Hospital EV hubs, Greater Cairo (GIZ GIW26 hackathon, Track 2)

Do solar-canopy EV charging hubs at hospitals pay? Hospitals look like good hosts: large car parks, a 24-hour load, long dwell times and an existing grid connection. This repo is a geospatial and operations-research study of 395 candidate hospitals in Greater Cairo, with an interactive map (MapLibre + deck.gl), three business structures and an honest verdict: **not as an EV-led business in the base case; investable only under fast EV adoption, slower station build-out and about 30% lower capex, and then best as host-financed solar with a charger-only operator.** Demand is modelled, not observed, and the model cannot rank individual hospitals with confidence (see Limitations).

![Map of the 395 candidate hospitals, base scenario: no site has a positive NPV](docs/img/app-desktop.png)

*Map view, base scenario, structure S2. Marker size is modelled 2030 demand; colour is 12-year NPV. Every marker is red: no site pays.*

| | |
|---|---|
| ![Hospital card for Nasser Institute](docs/img/app-hospital-card.png) | ![Verdict view](docs/img/app-verdict.png) |
| Hospital card (Nasser Institute, the top 2035 demand site): estimated beds, vehicles per day, modelled demand split into visitors and catchment public, canopy size, charger counts from the queueing model. Chips mark what is estimated or assumed for the site. | Verdict view: number of hospitals with positive NPV per scenario (0 base, 75 upside, 263 upside with capex -30%, under S2, 2030 build) and the reasons. |
| ![Rollout plan in the upside + capex -30% scenario](docs/img/app-rollout-upside.png) | <img src="docs/img/app-mobile.png" width="210" alt="Mobile map view"> <img src="docs/img/app-mobile-card.png" width="210" alt="Mobile hospital card"> |
| Rollout plan from the portfolio MILP. **This is the upside + capex -30% scenario, not the base case**: 43 hubs, USD 7.90 M, NPV +1.96 M, built 2028-2034. In the base case this tab shows zero hubs. | Mobile layout (390 px): map with bottom sheet, and the same hospital card. |

The repo has no separate analysis figures; the charts are the ones inside the app.

## Key results

All money in USD at EGP 54.7 per USD (2026-11-30). Run of 2026-11-30 after the real-data audit; what changed is listed under "Real-data audit" below. Sources: `docs/BUSINESS_MODEL.md`, `docs/OR_MODEL.md`, `web/data/meta.json`. **Demand, beds and visitor numbers are modelled; prices of chargers and PV are assumed.**

| Result | Number |
|---|---|
| Candidate hospitals | 854 hospital sites (234 OSM campuses + 620 added from Overture places), 395 with an estimated 100+ beds |
| Hospitals with positive NPV, base case, any structure, any build year 2026-2034 | **0 of 395**. The MILP selects zero hubs at every budget. Without a canopy, 2 hubs are marginally positive under S2 (USD +0.01 M in total) |
| Naive portfolios in the base case (USD 8 M capex) | lose USD 1.1-1.7 M |
| Modelled demand, median candidate | 105 kWh/day in 2026, 215 in 2030, 374 in 2035. Top candidate (Nasser Institute): 832 in 2030, 1,583 in 2035 |
| Break-even demand, standard hub (4 AC 22 kW + 2 DC 60 kW, capex USD 56 k), chargers only, 14% over 12 years | about **835 kWh/day** (headline figure). With a 100 kWp canopy at USD 850/kWp: about 1,459 kWh/day |
| The same break-even for a hub that actually meets the 20% wait target | The 4 AC + 2 DC hub can serve only about 160-320 kWh/day within the queue target. A queue-feasible hub breaks even at **1,060 kWh/day** (11 AC + 2 DC, flat-peak time-varying queue), **1,620** (19 AC + 3 DC, population-surface arrival shape) or 2,060 (33 AC + 3 DC, original stationary design). The honest break-even is higher than the headline |
| Share of hub energy from hospital visitors and staff, 2030 | about **13%** (33 of 262 kWh/day on average). The other 87% is catchment public demand |
| Battery | saves USD 0 per year under the real flat tariffs. Under an illustrative time-of-use tariff, payback is 20-30 years (`08_dispatch_lp.py`) or about 15 years (hourly LP, different set-up; not comparable) |
| Canopy at an assumed USD 850/kWp | -180 USD/kWp over 25 years at EGP 2.79/kWh. Rooftop PV at an assumed USD 550/kWp: +161 USD/kWp |
| Upside corner (`upside_cheap`: fast adoption, station elasticity 0.3, capex -30%, USD 8 M budget) | S2 host-financed canopy: 43 hubs, USD 7.9 M, NPV +1.96 M. S2 chargers only: 47 hubs, USD 4.7 M, +2.08 M. S1: 31 hubs, +1.26 M. S3: 35 hubs, +1.35 M |
| Middle `upside` case (fast adoption and slow station build-out, capex as assumed) | S2: 21 hubs, +0.85 M. S1: 17 hubs, +0.48 M. S3: 16 hubs, +0.37 M |
| Reference set in the app's Verdict view | the 50 hospitals with the highest 2030 demand, built in 2030: mean NPV -59 k (S2), median sales 991 kWh/day in year 5 |

What these results mean, stated plainly:

- **The hospital is a host, not a customer.** A "hospital EV hub" is mostly a neighbourhood charging site that happens to sit in a hospital car park. Ranking hospitals is mostly ranking neighbourhoods (population within 3 km, existing charger density).
- **The upside corner is a tail case, not a forecast.** It needs three favourable assumptions at once, and two of them (faster adoption, slower station build-out) partly contradict each other.
- **The structure ranking is partly an accounting artefact.** The three NPVs are on different party bases, and the +2.08 M vs +1.96 M difference is inside model noise. The robust results are the base-case verdict and the break-even demand.
- **The MILP gains over naive rankings overstate the value of optimisation**: the naive baselines build every site that fits the budget regardless of NPV sign, in a single year. A fair heuristic was not run.
- **No individual hospital can be named with confidence.** The mean probability that a point-estimate top-25 hospital is really in the top 25 is 0.26.

## Data sources

Fetched 2026-11-29, audited 2026-11-30. Bounding box lon 31.0-31.9, lat 29.7-30.3. Full table with row counts and scripts: `docs/DATA_SOURCES.md`. Every input and its status: `docs/ASSUMPTIONS.md`. References: `docs/REFERENCES.md`, `docs/research/web_research.md`.

| Source | What it is | Licence / date |
|---|---|---|
| OpenStreetMap via Geofabrik Egypt extract | 291 hospital objects clustered into 234 campuses; 950 parking objects; roads, substations, HV lines | ODbL, snapshot 2026-11-29 |
| Overture Maps buildings, release 2026-11-18.0 | 1,500,014 footprints in the bbox | ODbL / CDLA-Permissive per source |
| Overture Maps places, category hospital | 3,078 rows; 620 added to the OSM campuses after de-duplication | CDLA-Permissive 2.0 |
| GlobalBuildingAtlas LoD1 heights | height for the buildings of 838 of 854 hospitals; replaces a flat 4 floors | local shared copy; satellite-derived estimates |
| Wikidata hospitals in Egypt | 516 rows, 44 in the bbox, 0 with a bed count | CC0 |
| WorldPop Egypt 2020 | population within 1 km and 3 km of each hospital | CC BY 4.0 |
| PVGIS 5.3 | yield grid and hourly 2020 series | EC JRC |
| Existing EV chargers: TomTom Search + OSM + Open Charge Map public export | 464 stations, 97 with DC, 36.9 MW; 254 of 258 Open Charge Map points match a TomTom station within 120 m | TomTom API terms; ODbL; CC BY 4.0 |
| TomTom per hospital | traffic flow, EV stations within 2 km, parking POIs within 300 m, 627 hospitals queried | TomTom API terms |
| EgyptERA tariff table from April 2026 | LV other users 274 pt/kWh (EV supply), commercial top bracket 279 pt | official page, read 2026-11-30 |
| Infinity retail charging prices | AC EGP 3.97, DC EGP 7.67 per kWh | Masrawy 2026-08-07, read |
| Exchange rate | EGP 54.69 per USD | open.er-api.com, 2026-11-30 |
| Web research on regulation, EV market, beds | each item labelled verified or unverified | `docs/REFERENCES.md` |

### What is not real, or is assumed

- **Charging demand is modelled, not observed.** There is no charger utilisation data in this repo. Demand is a share of an assumed Greater Cairo fleet (17,760 EVs in 2026, 83,250 in 2030, 254,190 in 2035, built from 18,500 licensed nationally to end-2025, an assumed 60% Cairo share and an assumed growth path) with an unproven location premium: the average hospital hub is modelled about 46% busier than the system average of 84 kWh/day per mapped station.
- **Bed counts are estimates for every hospital.** Beds = building footprint x floors / 150 m2. Floors come from GlobalBuildingAtlas heights at an assumed 3.5 m per storey (5 candidates without a height use 4 floors). The 150 m2 per bed is assumed; the only check is four anchor hospitals, three with unverified figures. Governorate bed totals from CAPMAS could not be fetched (site unreachable on 2026-11-30).
- **Visitor numbers are assumed** except the outpatient ratio (0.88 visits per bed per day, from one hospital group). Car share, occupancy, dwell, staff per bed, plug-in rate and kWh per session have no source.
- **Parking is assumed at 386 of 395 candidates** (0.5 bays per estimated bed); 9 use OSM-mapped parking. Canopy size follows the bay count. No satellite measurement has been made yet; the pipeline accepts one (`data/processed/parking_satellite.csv`).
- **Tariffs.** Retail AC 3.97 / DC 7.67 and the EV supply price 2.74 are published values. The hospital tariff 2.79 is the published commercial top bracket; that a hospital is billed on it is assumed.
- **Capex is assumed.** AC USD 1,500, DC 60 kW USD 18,000, canopy USD 850/kWp, roof PV USD 550/kWp: no Egyptian quote was found and published PV figures conflict about 4x.
- **Discount rates, host share, management fee, PPA discount, station build-out elasticity and the fleet path are assumptions.**
- **Hourly demand shapes** are partly assumed: the population surface is a survey-time proxy with an assumed night floor and no counter validation, and it describes people arriving, not EV plug-ins.
- **Regulation was read through news reports** except the tariff table and Decree 14/2022. Third-party on-site PPA legality (needed for S2) is open.
- **Not obtained:** Decision 101/2025 text, hospital electricity bills, per-hospital bed and visitor counts, hospital parking inventories, the medium-voltage network.

### Real-data audit, 2026-11-30: what changed

| Input | Was | Now |
|---|---|---|
| Exchange rate | 53.8 (15 Nov news quote) | 54.7 (fetched 2026-11-30) |
| EV supply tariff 2.74 | inferred from retail prices | read on the EgyptERA table |
| Hospital tariff 2.79 | one unverified snippet | read on the EgyptERA table (category still assumed) |
| Existing chargers | 457 + 3 (docs said both 457 and 460) | 464 after the Open Charge Map cross-check |
| Floors | 4 for almost every hospital | GlobalBuildingAtlas height / 3.5 m |
| Outpatient visits per bed per day | 1.0 | 0.88 (the sourced ratio) |
| Fleet basis | 11,100 EVs taken as 2026; system average 53 kWh/day per station while the sibling repo said 85 | 11,100 is the end-2025 stock, 17,760 in 2026, as in the sibling repo; system average 84 kWh/day in both |
| Candidates | 515 | 395 |
| Median demand 2026 / 2030 / 2035 | 68 / 138 / 236 kWh/day | 105 / 215 / 374 |
| Break-even, standard hub | 820 (1,430 with canopy) | 835 (1,459) |
| Base case | 0 of 515 positive | 0 of 395 positive |
| `upside_cheap`, S2, USD 8 M | 44 hubs, +1.15 M | 43 hubs, +1.96 M |

## Method in brief

Depth: `docs/OR_MODEL.md`. Solver: HiGHS 1.16 through SciPy (`linprog`, `milp`).

1. **Demand.** Visitor and staff vehicles from estimated beds x EV share, plus catchment public demand scaled by 3 km population and local charger density. Modelled, with assumed ratios.
2. **Charger count.** M/M/c (Erlang C), smallest number of plugs with P(wait) <= 20%. An added hourly variant uses a time-varying M(t)/M/c queue.
3. **Solar canopy + battery.** Hourly dispatch LP on 12 representative PVGIS days, under the real flat tariffs and an illustrative time-of-use tariff (Egypt has no such tariff for this class).
4. **Portfolio.** MILP over 395 hospitals x 9 build years (3,555 binaries) with a budget, a cap of 15 builds per year and a 2 km cannibalisation rule. Reported gaps: <= 0.5% on all solves. Baselines: rank by beds, by 3 km population, by 2030 demand, and random.
5. **Finance.** Three structures, 12-year cash flows, NPV at each party's rate, IRR, payback, tornado sensitivity and break-even.
6. **Uncertainty.** Spatial-block split conformal prediction (44 blocks of 5 km) against the only real held-out signal, installed public-charger kW within 3 km. Result: empirical coverage 86.3% at the 90% target, but **the demand proxy has no out-of-block skill** (block-CV R2 -0.07, Spearman -0.04). The 90% interval is x0.07 to x15.2 around modelled demand, which is nearly uninformative about level.

**No machine learning was used for demand**, because there is no labelled target to cross-validate (about 8 sourced bed counts, no utilisation data); an unvalidated model would add false precision.

## Business model and verdict

Depth: `docs/BUSINESS_MODEL.md`, `docs/PITCH.md`.

Three structures were tested:

- **S1 operator-owned.** Operator funds chargers and canopy, pays the host 10% of margin. Worst on every metric except speed.
- **S2 host-financed canopy via PPA.** Host owns the canopy, operator owns chargers and pays a 5% site lease; PPA at 85% of the host tariff. Best wherever anything is positive, but needs a legal basis that is still open.
- **S3 hospital-owned with a 15% management fee.** Works only in the best case; the hospital carries all demand risk.

Margins before fees and host share: AC EGP 1.23 per kWh (USD 0.022), DC EGP 4.93 (USD 0.090). AC energy barely pays for its charger; DC carries the business.

**Verdict.** As an EV-led business, hospital hubs do not pay in the base case under any structure. On the base path no build year to 2034 is positive; only the cheapest EV-ready preparation is worth doing. The recommended path is chargers first, solar separately: EV-ready bays now at sites with the highest 3 km population and fewest existing chargers, more DC on a utilisation trigger, and rooftop PV through an ESCO/PPA once a real quote confirms the price. A real EPC quote is the single most valuable next action. Batteries should be sold for resilience, not arbitrage.

Regulation: only EgyptERA-licensed companies may sell charging to the public (verified, secondary source). Whether a hospital may resell kWh, and whether a third party may own a canopy and sell to the host, are unverified or open. Financing lines (EBRD GEFF, IFC) are not verified.

## How to run

Web app (static files, no build step; needs internet for the MapLibre and deck.gl CDN scripts and the basemap):

```bash
cd web && python3 -m http.server 8765
# open http://127.0.0.1:8765
```

Open a specific hospital card with a hash, for example `http://127.0.0.1:8765/#h=101` (Nasser Institute). Query parameters select a view: `?view=verdict`, `?case=base|upside|upside_cheap`, `?struct=s1|s2|s3`, `?tab=portfolio`.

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
.venv/bin/python scripts/04a_gba_heights.py   # needs the shared GlobalBuildingAtlas parquet files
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

Scripts 15-16 use the shared population surface if `/Users/khalid/projects/_shared_data/population/READY` exists; otherwise they fall back to assumed hourly profiles. The existing-charger table `data/processed/chargers_all.parquet` is built in the sibling repo (`02_tomtom_ev.py`, `02b_ocm_export.py`, `03_cells.py`) and copied here.

## Repo layout

```
docs/
  PITCH.md            problem, data, method, results, business model, 10-minute video storyboard
  BUSINESS_MODEL.md   verdict, structures, regulation (verified vs unverified), self-challenge
  OR_MODEL.md         demand, Erlang-C, dispatch LP, portfolio MILP, baselines, hourly design
  DATA_SOURCES.md     datasets, licences, findings about the data
  ASSUMPTIONS.md      every input with a verified / reported / derived / assumed tag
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
- Bed counts are footprint x height estimates with an assumed 150 m2 per bed; OSM coverage of Cairo hospitals is incomplete and large campuses are fragmented, so absolute demand at the largest sites is under-stated.
- Parking is unmapped at 386 of 395 candidates, so bay counts and canopy sizes are assumed; a hospital's tariff category, load and willingness to host are unverified.
- The 835 kWh/day headline break-even is for a hub that is not queue-feasible at that load; queue-feasible figures are 1,060-2,060 kWh/day depending on the queue treatment and arrival shape.
- Base-case NPV is non-monotone in demand, because chargers are sized to demand four years ahead. This argues for modular, trigger-based capacity.
- Cannibalisation uses a 2 km Euclidean rule with no network routing; one demand scenario per MILP; no grid-capacity constraint; no hospital meter data.
- FX: with tariffs fixed in EGP and EGP at 70 per USD, NPV falls by USD 29-35 k per site on the top 50.
- Public hospitals have procurement rules; a 12-year exclusive concession may not be allowed.
- PV yield varies only 1,705-1,814 kWh/kWp across hospitals, so solar does not discriminate between sites.

## Data credits and licences

- OpenStreetMap contributors, via Geofabrik (ODbL).
- Overture Maps Foundation, release 2026-11-18.0, including Microsoft ML Buildings and Google Open Buildings (ODbL / CDLA-Permissive).
- Wikidata (CC0).
- WorldPop, Egypt 2020 population (CC BY 4.0).
- PVGIS 5.3, European Commission Joint Research Centre.
- TomTom Traffic Flow and Search APIs (derived aggregates only).
- Open Charge Map contributors, public export (CC BY 4.0).
- GlobalBuildingAtlas LoD1 building heights (Zhu et al., TU Munich).
- EgyptERA tariff table (April 2026) and Decree 14/2022; exchange rate from open.er-api.com.
- Basemap in the app: OpenStreetMap contributors, CARTO.
- Regulation, tariff and market sources: `docs/REFERENCES.md`.

The repo has no licence file for the code.
