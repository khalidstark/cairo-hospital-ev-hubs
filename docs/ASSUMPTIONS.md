# Assumptions register

Tags: **V** verified in a cited source, **D** derived arithmetic from a verified source, **S** taken from the sibling project `cairo-solar-ev-hubs`, **A** assumption with no source (sensitivity-tested where it matters). Values as coded in `scripts/hosp_lib.py`.

| Parameter | Value | Tag | Basis |
|---|---|---|---|
| FX | EGP 53.8 / USD | S | NBE quote 15 Nov 2026 |
| Retail AC / DC | EGP 3.97 / 7.67 per kWh | V | Infinity, Masrawy 2026-08-07; equals the Decision 101/2025 caps |
| EV supply tariff (LV) | EGP 2.74 per kWh | D | 3.97 / 1.45 = 7.67 / 2.8 = 2.74 (both caps give the same number) |
| Hospital marginal tariff | EGP 2.79 per kWh | A | top commercial bracket (279 piasters) from one unverified snippet; a hospital's monthly use exceeds the top bracket so marginal = top bracket; no hospital category found |
| PPA price | 85% of hospital tariff | A | |
| Hospitals' EV supply | same EV tariff as operators | A | |
| EV fleet 2026 | 11,100 | S/V | 60% (A) of 18,500 licensed 2021-25 (Majalla, V) |
| Fleet path | x1.0 (2026), 4.7 (2030), 14.3 (2035) | S | sibling's multiplier table; low = half growth, high = double growth |
| Licensed vehicles, Greater Cairo | 4.5 M, +4%/yr | A | Cairo 25.7% of 11.05 M (CAPMAS) plus Giza and Qalyubia |
| EV share of hospital visitors | fleet share x 1.5 | A | affluence skew |
| Outpatient+ER per bed per day | 1.0 | D | Ain Shams 739,048 / 2,300 / 365 = 0.88 |
| Inpatient visitors, staff per bed per day | 1.5, 2.0 | A | |
| Car share patients/visitors, staff | 40% (occupancy 2.2), 25% | A | |
| Dwell: patients/visitors, staff | 2 h, 8 h | A | |
| EV plug-in rate, kWh per session | 50%, 12 kWh | A | |
| Public charging per EV | 2.2 kWh/day | S | |
| Stations 2026 | 457 mapped | S/V | TomTom + OSM sweep; grows as fleet^0.6 (A) |
| Hub attractiveness vs average station | 1.0, scaled by 3 km population / 622,000 (clip 0.2-2.5) and by local charger density (clip 0.6-1.6) | A | system average 53 kWh/day per station in 2026; hospital hubs modelled ~54% busier via population and density factors (location premium, unproven); the sibling's 85 is modelled, not observed |
| GFA per bed, floors | 150 m2, 4 | A | calibrated on four anchors (median ratio 1.08) |
| Hospital electricity | 135 kWh/m2/yr (~20 MWh/bed/yr) | A | Shefaa Al Orman: 1.3 MWp = ~38% of use (UICC, V) |
| Charger capex | AC 22 kW USD 1,500; DC 60 kW USD 18,000 | S | no Egyptian installed price found |
| Canopy / roof PV capex | USD 850 / 550 per kWp | S/A | web sources conflict ~4x (EGP 14k/kW vs USD 1,100/kW) |
| Connection | USD 8,000 + USD 4/m + USD 60/kVA | S | |
| Opex | 2.5% (chargers), 1.5% (PV) of capex per year; 5% payment fees | S/A | |
| Discount rates | operator 14%, host 10% (USD) | A | |
| Horizon, degradation, residual | 12 years, 0.5%/yr, canopy residual 50% of linear remaining life | A | |
| Host revenue share (S1) | 10% of charging margin | A | |
| Management fee (S3) | 15% of gross revenue, 85% retained by the operator | A | |
| Canopy size | 50% of bays x 2.2 kWp/bay, cap 1 MWp | A | |
| EV energy mix | 65% AC / 35% DC | A | |
| Design | Erlang C, P(wait) <= 20%, AC 2 h occupancy and peak hour 12% of sessions, DC 40 min and 8% | A | |
| Tariff drift in USD | 0%/yr | A | tariffs assumed indexed to FX; -3%/yr and EGP 70 shock tested |
