# References and attribution

## Reused from the sibling project (cairo-solar-ev-hubs, same team; read-only copy of data and code)
- OSM extraction code pattern (`scripts/01_extract_osm.py`), TomTom helper (`tt.py`), the Egypt PBF, WorldPop raster, PVGIS hourly series and yield grid, the existing-charger table (464 stations: 457 TomTom, 3 OSM, 4 Open Charge Map), the EV fleet multiplier path and its end-2025 basis, the assumed capex values (charger, canopy, connection) and the hourly-dispatch idea. New in this repo: hospital master table, demand/queueing/finance/MILP models, battery LP over hospital load, three business structures, web app.

## Datasets
- OpenStreetMap contributors, via Geofabrik, ODbL. https://download.geofabrik.de/africa/egypt-latest.osm.pbf
- Overture Maps Foundation, release 2026-11-18.0 (buildings incl. Microsoft ML Buildings and Google Open Buildings; places). https://overturemaps.org
- Wikidata (CC0), WDQS. https://query.wikidata.org
- WorldPop (CC BY 4.0), Egypt 2020 population. https://www.worldpop.org
- PVGIS 5.3, EC JRC. https://re.jrc.ec.europa.eu/pvg_tools/en/
- TomTom Traffic Flow and Search APIs (derived aggregates only).
- Open Charge Map contributors, public export (CC BY 4.0). https://github.com/openchargemap/ocm-export
- GlobalBuildingAtlas LoD1 building heights (Zhu et al., TU Munich, 2025). https://github.com/zhu-xlab/GlobalBuildingAtlas

## Regulation, tariffs and market (accessed 2026-11-29 unless dated; V = page read, U = snippet or conflicting; details in docs/research/web_research.md)
- **EgyptERA electricity tariff from April 2026, official table (read 2026-11-30)**: LV other users 274 pt/kWh, MV other users 255, commercial above 1,000 kWh/month 279, coded meters 274. https://egyptera.org/en/TarrifApril2026.aspx
- **Ministerial Decree 14/2022, EV charging tariff, official gazette scan (read 2026-11-30)**: LV supply 121.3 pt, AC up to 22 kW 169 / 189 pt, DC up to 50 kW 375 pt, valid one year. https://egyptera.org/en/download/pdf/DecNo14_2022.pdf
- Exchange rate EGP 54.69 per USD on 2026-11-30. https://open.er-api.com/v6/latest/USD ; CBE table 29 Nov 2026 via https://www.globalexchangerates.org/cb_eg/
- Decision 101/2025 (EV charging tariff formula: supply price, retail cap x1.45 AC / x2.8 DC; only EgyptERA-licensed operators): Masrawy, 3 Sep 2025 (V, secondary). https://www.masrawy.com/autos/autos_news/details/2025/9/3/2847968
- Retail LE3.4 AC / 6.55 DC Sept 2025: Ahram (V). https://english.ahram.org.eg/News/552747.aspx
- Infinity retail AC 3.97 / DC 7.67 (Aug 2026): Masrawy (V). https://www.masrawy.com/autos/autos_news/details/2026/8/7/3029336
- EgyptERA licence terms example (Elsewedy Plug / Ikarus, 1-year, EGP 10 M capital): Zawya (V, undated). https://www.zawya.com/en/economy/north-africa/egyptera-licenses-elsewedy-plug-ikarus-electric-to-set-up-ev-recharging-stations-a3jge95h
- April 2026 commercial tariffs +20%: Egyptian Streets, Zawya (V). https://egyptianstreets.com/2026/04/05/egypt-raises-electricity-tariffs-for-high-use-households-and-commercial-users-starting-in-april
- Commercial brackets 162-279 piasters: now confirmed on the EgyptERA table above; first seen as an Egypt Independent snippet. https://www.egyptindependent.com/egypts-2026-electricity-prices-the-full-list-of-household-and-commercial-rates-after-latest-updates/
- Coded-meter flat 274 piasters: Masrawy (V). https://www.masrawy.com/news/news_egypt/details/2026/4/8/2969171
- Net metering / self-consumption caps (1,000 MW, 500 kW licence threshold, 30 MW): CMS expert guide (V, date unknown). https://cms.law/en/int/expert-guides/cms-expert-guide-to-renewable-energy/egypt
- Private-to-private wheeling, first 400 MW: EBRD (V). https://www.ebrd.com/home/news-and-events/news/2025/ebrd-supports-egypt-with-first-private-to-private-electricity-co.html
- 18,500 EVs licensed 2021-25: Majalla (V). https://en.majalla.com/node/331722 ; EV sales ~7,900 in 2025: TV BRICS citing Cabinet IDSC (V, as reported). https://tvbrics.com/en/news/egypt-leads-africa-in-electric-vehicle-sales-as-continent-s-market-accelerates/
- Cairo 25.7% of 11.05 M licensed vehicles: CAPMAS via Scenenow (from sibling). https://scenenow.com/News/Egypt-Reaches-11-Million-Licensed-Vehicles-in-2025
- Ain Shams University Hospitals 2,300 beds and 739,048 ER+outpatient patients (FY2025/26): https://asu.edu.eg/healthcare ; https://mohesr.gov.eg/en/all-news/higher-education-ain-shams-university-hospitals-serve-nearly-740,000-patients-and-conduct-more-than-7-4-million-laboratory-tests-during-2025-2026 (V)
- Kasr Al Ainy 3,692 beds (2022): Scenenow (V, conflicting lede). https://scenenow.com/Buzz/Kasr-Al-Ainy-Hospitals-Upgraded-With-EGP-1-3-Billion-in-2022
- Shefaa Al Orman hospital 286 beds, 1.3 MW rooftop PV (~38% of electricity): UICC (V). https://www.uicc.org/news-and-updates/news/26-m7-rooftop-ward-how-oncology-hospital-egypt-redefining-what-sustainable-cancer
- Egypt solar installs 800 MW in 2025: pv magazine (V). https://www.pv-magazine.com/2026/05/11/egypt-installs-800-mw-of-solar-in-2025/

## Methods
- Erlang C / M/M/c queue; HiGHS (Huangfu and Hall) via SciPy `linprog` and `milp`; inverse-distance interpolation of PVGIS grid.
