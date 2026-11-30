# Inputs register: what is real and what is assumed

Audit of 2026-11-30. Every number the model uses is listed here. Values as coded in `scripts/hosp_lib.py` unless a file is named.

Tags
- **V** verified: the source was fetched and read on 2026-11-30 (URL given).
- **R** reported: taken from a cited news or institutional page; the underlying primary record was not read.
- **D** derived by arithmetic from V or R values.
- **A** assumed: no source. These are choices, not data.

Nothing below is measured charging demand; there is no charger utilisation data for Egypt in this repo.

## Money and tariffs

| Input | Value | Tag | Source, or reason it stays assumed |
|---|---|---|---|
| Exchange rate | EGP 54.7 / USD (was 53.8) | V | 54.69 on 2026-11-30, https://open.er-api.com/v6/latest/USD ; Central Bank of Egypt table of 29 Nov 2026 via https://www.globalexchangerates.org/cb_eg/ gives 0.0183 USD per EGP |
| Retail charging price AC / DC | EGP 3.97 / 7.67 per kWh | V | Infinity's published prices, Masrawy 2026-08-07 (page read), https://www.masrawy.com/autos/autos_news/details/2026/8/7/3029336 . One operator; other operators' prices not found |
| EV supply tariff (low voltage) | EGP 2.74 per kWh | V | EgyptERA "Electricity Tariff Starting From April 2026", low voltage, other users: 274 pt/kWh, https://egyptera.org/en/TarrifApril2026.aspx . 2.74 x 1.45 = 3.97 and 2.74 x 2.8 = 7.67, matching Infinity's prices. That stations buy at their voltage-class price and may charge at most 1.45x (AC) / 2.8x (DC) is **R** (Masrawy 2025-09-03 on Decision 101/2025; decree text not obtained) |
| Hospital marginal tariff | EGP 2.79 per kWh | V value, A category | Same EgyptERA page: commercial, more than 1,000 kWh/month, 279 pt/kWh. Which category a hospital is billed on is assumed; a hospital supplied at medium voltage would pay 255 pt (same page). No hospital bill was seen. The 3 pt/kWh consumption stamp on commercial use is not modelled |
| Earlier EV tariff decree | AC 169 / 189 pt, DC up to 50 kW 375 pt, LV supply 121.3 pt (2022) | V | Ministerial Decree 14/2022, Al-Waqa'i' al-Misriyya no. 34, 10 Feb 2022, https://egyptera.org/en/download/pdf/DecNo14_2022.pdf . Historical; shows the structure "retail = supply price + service fee". Not a model value |
| PPA price | 85% of hospital tariff | A | no on-site PPA price for Egypt found |
| Hospitals' EV supply price | same as operators (2.74) | A | |
| Tariff drift in USD | 0% per year | A | tariffs assumed to follow the exchange rate; -3%/yr and an EGP 70 shock are tested |
| Charger capex | AC 22 kW USD 1,500; DC 60 kW USD 18,000 | A | no Egyptian installed price found |
| Canopy / roof PV capex | USD 850 / 550 per kWp | A | published figures conflict about 4x (EGP 14 k/kW vs USD 1,100/kW); no quote obtained |
| Battery capex | USD 250 per kWh | A | |
| Grid connection | USD 8,000 + USD 4/m to the nearest mapped substation (capped at 3 km) + USD 60/kVA on half the nameplate | A | the medium-voltage network is not mapped; distance to a 66 kV+ substation (OSM, real) is a proxy |
| Opex | 2.5% (chargers), 1.5% (PV) of capex per year; payment fees 5% of revenue | A | |
| Discount rates | operator 14%, host 10% (USD) | A | |
| Horizon, PV degradation, residual | 12 years; 0.5%/yr; canopy residual = 50% of remaining linear life of 25 years | A | |
| Host revenue share (S1) | 10% of charging margin | A | |
| Site lease (S2) | 5% of operator margin | A | `scripts/fin.py` |
| Management fee (S3) | 15% of gross revenue; the operator keeps 85% of it after cost to serve | A | `scripts/fin.py` |
| Illustrative time-of-use tariff | 0.6x night, 1.6x 18-22 h | A | Egypt has no such tariff for this class; used only to show the battery result |

## EV fleet and public charging

| Input | Value | Tag | Source or reason |
|---|---|---|---|
| EVs licensed in Egypt, 2021-25 | 18,500 | R | Majalla, https://en.majalla.com/node/331722 . Sources conflict on the end date, and the count includes plug-in hybrids and range extenders |
| Greater Cairo share of EVs | 60% | A | no regional EV statistics exist; gives 11,100 at end-2025 |
| Fleet path | multiplier on the end-2025 stock: 1.6 (2026), 7.5 (2030), 22.9 (2035), 37 (2038) | A | about 40% yearly sales growth from 7,900 sales in 2025 (R, TV BRICS citing Cabinet IDSC). Gives 17,760 EVs in 2026, 83,250 in 2030, 254,190 in 2035. Same table and basis as `cairo-solar-ev-hubs`. Low = half the growth, high = double |
| Licensed vehicles, Greater Cairo | 4.5 M, +4%/yr | A | Cairo governorate holds 25.7% of 11.05 M (R, CAPMAS via Scenenow); Giza and Qalyubia added by assumption |
| Cap on EV share of visitors | 30% | A | `ev_share()` |
| Public charging per EV | 2.2 kWh/day | A | 30% of about 7 kWh/day |
| Mapped public stations, 2026 | 464 | V | 457 from the TomTom EV search sweep (2026-11-29), 3 from OpenStreetMap, 4 from the Open Charge Map public export (snapshot 2026-04-22, https://github.com/openchargemap/ocm-export ). 254 of 258 operational Open Charge Map points in the area lie within 120 m of a TomTom station |
| Station growth | stations grow as (fleet / 2026 fleet)^0.6 | A | |
| System average per station, 2026 | 84 kWh/day | D from A | 17,760 x 2.2 / 464. Modelled, not observed. Same basis as the sibling repo |
| Hub attractiveness | clip(pop_3km / 622,000; 0.2, 2.5) x clip(9 / (chargers within 3 km + 1); 0.6, 1.6) | A | location premium, unproven. Population and charger counts are real; the functional form and constants are not |
| DC share of hub energy | 35% (AC 65%) | A | |
| Hourly charging shape | fixed 24-hour double-peak profile (`fin.EV_SHAPE`) | A | used for PV coincidence and the LP; scripts 15-16 replace it with the population-surface shape, itself a survey proxy with an assumed night floor |

## Hospitals

| Input | Value | Tag | Source or reason |
|---|---|---|---|
| Hospital locations | 234 OSM campuses + 620 Overture places | V | datasets in `docs/DATA_SOURCES.md` |
| Building footprint | per hospital | V | Overture Maps buildings within the campus polygon + 25 m, or within 70 m of a point-only hospital (buildings over 150 m2). Which buildings belong to the hospital is a matching rule, not a register |
| Building height | per hospital, area-weighted | V (modelled dataset) | GlobalBuildingAtlas LoD1 heights (`scripts/04a_gba_heights.py`). Satellite-derived estimates, not surveyed; the sibling rooftop project found them biased low in New Cairo |
| Storey height | 3.5 m | A | turns height into floors; floors clipped to 2-20 |
| Default floors | 4 | A | used only where no height exists (5 of 395 candidates) |
| GFA per bed | 150 m2 | A | weak check on four anchors, three of them unverified directory figures (`data/processed/bed_calibration.csv`, median estimate / reported 0.97) |
| Beds | footprint x floors / 150, clipped 20-2,500 | D from A | **estimated for every hospital**. OSM has `beds` on 1 object, Wikidata on none; the CAPMAS health bulletin with governorate totals could not be reached on 2026-11-30 (censusinfo.capmas.gov.eg did not resolve), so there is no control total |
| Candidate rule | 100 or more estimated beds | A | |
| Outpatient + emergency visits per bed per day | 0.88 (was 1.0) | D | Ain Shams University Hospitals: 739,048 visits (R, Ministry of Higher Education 2026-07-11) / 2,300 beds (R, asu.edu.eg) / 365. One hospital group |
| Inpatient visitors per bed per day | 1.5 | A | no Egyptian figure found |
| Staff on site per bed per day | 2.0 | A | |
| Car share and occupancy | patients and visitors 40%, 2.2 per car; staff 25% | A | |
| Dwell | patients and visitors 2 h, staff 8 h | A | |
| EV share of hospital traffic | fleet share x 1.5 | A | affluence skew |
| Plug-in rate, energy per session | 50%, 12 kWh | A | |
| Hospital electricity use | 135 kWh/m2/yr | A | scaled from one hospital (Shefaa Al Orman, 1.3 MWp said to cover about 38% of use; UICC, R) |
| Parking bays | measured area / 25 m2 where `data/processed/parking_satellite.csv` lists the site; else OSM surface parking within 150 m / 25 m2 if that exceeds the per-bed rule; else 0.5 bays per estimated bed | A for 386 of 395 candidates | 9 candidates use OSM-mapped parking; none is measured on imagery yet. The app labels each site |
| Area per bay | 25 m2 | A | |
| Canopy size | 50% of bays x 2.2 kWp, cap 1 MWp | A | follows the bay count, so it is assumed wherever the bays are |
| PV yield | 1,705-1,814 kWh/kWp/yr | V | PVGIS 5.3 grid, interpolated |
| PV coincidence with EV load in the unit-economics script | 45% | A | `scripts/11_unit_economics.py`; the full model computes it hourly |
| Population within 1 and 3 km | per hospital | V | WorldPop 2020 |
| Traffic (road class, speeds) | per hospital | V | TomTom Traffic Flow, one snapshot; shown in the app, not used in the demand model. 2 of 395 candidates have no usable value and show "n/a" |

## Design and optimisation rules (choices, all A)

| Input | Value |
|---|---|
| Wait target | P(wait) <= 20% |
| AC session | 12 kWh, 2 h plug occupancy, peak hour 12% of daily sessions |
| DC session | 30 kWh, 40 min, peak hour 8% of daily sessions |
| Deliverable energy | AC 20%, DC 25% of nameplate over 24 h (`fin.py`) |
| Design year | demand four years after build |
| Minimum chargers | 2 AC; DC only if DC energy is 15 kWh/day or more |
| MILP | at most 15 builds a year; hubs closer than 2 km exclude each other (straight line); build years 2026-2034 |
| Scenarios | upside = high fleet path and station elasticity 0.3; upside_cheap = also capex -30% |
| Battery | 0.92 charge and 0.98 discharge efficiency, power = capacity / 2 |
| Conformal calibration target | installed public-charger kW within 3 km (real) used as a stand-in for demand (proxy) |
