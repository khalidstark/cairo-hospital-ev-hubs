# Pitch: Hospital EV hubs for Greater Cairo

## Problem
Egypt has about 18,500 EVs licensed (2021-25) and 464 mapped charging stations in Greater Cairo; on our fleet assumptions they deliver roughly 84 kWh/day each (modelled, not measured). Hospitals look like ideal hosts: big car parks, 24-hour load, 5-hour average dwell, an existing grid connection. A generic city study (our sibling project) chose 28 of 37 hospitals but found a slightly negative NPV. We asked, hospital by hospital: **does it pay, under which business structure, and when?**

## Data (real layers listed in docs/DATA_SOURCES.md; everything assumed is in docs/ASSUMPTIONS.md)
OSM (291 hospital objects -> 234 campuses) + Overture places (620 added) = 854 hospital sites, 395 with an estimated 100+ beds; 1.5 M Overture/Microsoft/Google building footprints; GlobalBuildingAtlas building heights; OSM parking; WorldPop 3 km catchments; PVGIS yield (1,705-1,814 kWh/kWp); 464 existing chargers (TomTom, OSM, Open Charge Map, cross-checked); TomTom flow, EV search and parking search for 627 hospitals; the official EgyptERA tariff table of April 2026; regulation sources with verified/unverified labels. Honest data findings: bed counts do not exist at scale (estimated from footprint x height), parking is unmapped at 386 of 395 candidates (bays assumed), charger and PV prices have no Egyptian source, and a hospital's tariff category is assumed.

## Method (docs/OR_MODEL.md)
1. Demand: visitors/staff vehicles from beds (outpatient ratio from Ain Shams: 0.88 per bed per day) x EV share; plus catchment public demand with a location premium over the system-average 84 kWh/day per station in 2026.
2. Chargers: M/M/c Erlang-C at P(wait) <= 20%.
3. Solar + battery: hourly dispatch LP on PVGIS data over the real flat tariffs and an illustrative ToU.
4. Portfolio: MILP over 395 hospitals x 9 build years with budget, 15 builds/year cap and 2 km cannibalisation; gap <= 0.5%; beats naive (sign-blind, single-year) rankings when anything is investable.
5. Finance: three structures (operator-owned, host-financed canopy PPA, hospital-owned + management fee), NPV/IRR/payback, tornado and break-even.

## Results
- Base case: **no hospital has positive NPV in any structure**; the optimiser builds nothing.
- Break-even needs ~835 kWh/day per hub (chargers only) or ~1,459 with a canopy, and more once the hub is sized to the queue target; the median hospital reaches 374 kWh/day by 2035 (modelled).
- Hospital visitors are only ~13% of demand: the hospital is a **host**, the customers are the neighbourhood.
- Canopy at an assumed USD 850/kWp loses; rooftop PV at an assumed USD 550/kWp wins over 25 years; battery saves nothing at flat tariffs.
- Upside corner (fast adoption, slower station growth, capex -30%, all three coinciding): host-financed canopy via PPA gives 43 hubs, USD 7.9 M, NPV +1.96 M; chargers only: 47 hubs, USD 4.7 M, +2.08 M.

## Business model
Structure 2 with a charger-only operator: the operator funds EV-ready bays and chargers; the hospital (or an ESCO) funds rooftop PV and sells EV-coincident kWh at 85% of its tariff; hub rent 5%. Prepare EV-ready now, add DC on a utilisation trigger, wait for a real PV quote. Regulation: licensed operator required (verified, secondary); third-party on-site PPA legality open.

## Honest limits
Modelled demand, estimated beds, assumed parking, assumed charger and PV prices, assumed hospital tariff category, no hospital meter data, regulation mostly read via news reports. Not viable in any build year to 2034 on the base adoption path.

## 10-minute video storyboard
| Time | Scene | Visual |
|---|---|---|
| 0:00-0:45 | Hook: "Hospitals have parking, power and people. Do they make money charging EVs?" | Map flyover of Cairo, 395 hospital dots |
| 0:45-1:45 | Data: what exists and what does not (beds, parking) | Data table, building footprints around one hospital |
| 1:45-3:00 | Demand and the surprise: visitors are 13%, neighbourhood is 87% | Marker sizing by demand, card for Nasser Institute |
| 3:00-4:00 | Queueing and charger count; battery LP result | Erlang table, LP chart |
| 4:00-5:15 | Three business structures explained | Diagram + card with three paybacks |
| 5:15-6:30 | Base case verdict: no NPV, break-even 835 kWh/day | Verdict tab, unit-economics chart |
| 6:30-7:45 | Portfolio MILP: budget slider, rollout 2028-2034, vs naive | Slider demo, rollout bars, baseline comparison |
| 7:45-8:45 | Sensitivity and what must be true; canopy vs roof | Tornado |
| 8:45-9:30 | Regulation verified vs unverified; self-challenge | Table |
| 9:30-10:00 | Recommendation and next steps (PV quote, utilisation trigger, EgyptERA question) | Closing map with phased hubs |
