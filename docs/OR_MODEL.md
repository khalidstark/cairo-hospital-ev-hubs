# Operations-research model

Code: `scripts/hosp_lib.py` (demand, queueing), `scripts/fin.py` (cash flows), `scripts/07_queueing.py`, `scripts/08_dispatch_lp.py` (LP), `scripts/09_milp.py` (portfolio MILP). Solver: HiGHS 1.16 through SciPy (`linprog`, `milp`).

## 1. Demand and hospital ranking
Per hospital i (395 candidates, estimated beds >= 100): beds_i = footprint_i x floors_i / 150 m2, with floors_i = GlobalBuildingAtlas area-weighted height / 3.5 m where a height exists (390 of 395 candidates; default 4 floors otherwise). Daily vehicle arrivals v_i = beds_i x [(0.88 + 1.5) / 2.2 x 0.40 + 2.0 x 0.25]; dwell 2 h patients/visitors, 8 h staff. EV visits = v_i x EV share(t) x 1.5. Visitor energy = visits x 0.5 plug-in x 12 kWh. Catchment public demand: kWh_pub,i(t) = D(t) / S(t) x f_i x c_i, with D(t) = fleet(t) x 2.2 kWh/day, fleet(t) = 11,100 x multiplier(t) (11,100 = assumed Greater Cairo stock at end-2025; 17,760 in 2026, 83,250 in 2030, 254,190 in 2035), S(t) = 464 x (fleet(t)/fleet(2026))^0.6, f_i = clip(pop_3km/622,000; 0.2, 2.5), c_i = clip(9/(chargers within 3 km + 1); 0.6, 1.6). Only 0.88 (one hospital group), the 464 stations, population and charger counts are real; every other constant is an assumption (`docs/ASSUMPTIONS.md`).

Calibration check: the system average is D/S = 17,760 x 2.2 / 464 = 84 kWh/day per mapped station in 2026 (modelled, not observed; the sibling repo quotes the same figure on the same basis). The mean of f x c over candidates is 1.46, so the average hospital hub is modelled 46% busier than the average station, a deliberate but unproven location premium. This premium and the overlap between visitor charging and the 2.2 kWh/EV/day public figure both favour viability. Ranking: by kWh/day in 2030 and 2035 (`hospitals_master.csv`). Dwell time barely discriminates between hospitals because the mix is fixed by assumption.

**Reference set used in the sensitivity analysis and in the app's Verdict view** (`scripts/10_sensitivity.py`): the 50 candidates with the highest modelled 2030 demand, each built in 2030. Its base values are mean NPV -89 k (S1), -59 k (S2), -78 k (S3), mean capex USD 203 k, and a **median of 991 kWh/day sold in year 5** (2035; sales are capped by the installed chargers). Before the audit this figure was 649 kWh/day and the app called it "the average modelled hub"; it is the median of this top-50 set, not an average over all hospitals (whose median is 374 kWh/day in 2035).

## 2. Charger count: M/M/c (Erlang C)
Offered load a = lambda x s (erlangs). AC: peak hour 12% of daily sessions, occupancy 2 h; DC: 8% of sessions, 40 min, 30 kWh. Smallest c with P(wait) = C(c, a) <= 20%; minimum 2 AC. Table (`web/data/queue_table.json`): with P(wait) <= 20% the maximum utilisation is 20% (c=1), 30% (2), 40% (3), 50% (4), 60% (6 and 8). Plug occupancy is not energy utilisation: with 2 h AC stays and 12 kWh sessions, plugs are used at 20-60% while delivered energy is only ~5% of nameplate, which is why AC energy is cheap to host but earns little.

## 3. Solar canopy + battery dispatch LP
For each archetype (200, 400, 1,000 beds), PV kWp from the canopy rule, EV load (2032 base), hospital load (135 kWh/m2/yr, ~flat). 12 representative days (median-irradiance day of each month, PVGIS 2020) x 24 h, weighted by days per month. Variables per hour: grid to EV, grid to host, PV to EV, PV to host, battery charge, discharge to EV, discharge to host, SOC (cyclic daily); efficiencies 0.92 charge, 0.98 discharge; power = capacity/2. Objective: minimise annual grid cost. Tariffs: flat EV supply 2.74 EGP/kWh (the real tariff) and an **illustrative** time-of-use (0.6x night, 1.6x 18-22 h; Egypt has no such tariff for this class). The hospital's commercial block tariff is saturated by its volume, so its marginal price is flat. Result (`web/data/battery_lp.json`): battery saves USD 0 per year under the flat tariff; under the illustrative ToU a 100-500 kWh battery saves USD 1.0-5.0 k/yr for USD 25-125 k (payback 20-30 years). The optimiser therefore sizes zero battery; the value of a battery at a hospital is resilience, not arbitrage (hospitals already hold diesel gensets; unquantified).

## 4. Portfolio MILP (location + build year)
Sets: I = 395 hospitals, Y = 2026..2034. Binary x_iy = build hospital i in year y. Parameters: capex c_iy (chargers + canopy + connection, from the design in section 2 for demand four years after build), value v_iy = NPV to 2026 of the capex-bearing party (S1 operator; S2 operator + host, discounted at their own rates; S3 hospital), B budget, N_max = 15 builds per year, cannibalisation pairs P = {(i, j): distance < 2 km}.

max sum_iy v_iy x_iy
s.t. sum_y x_iy <= 1 for all i; sum_i x_iy <= N_max for all y; sum_iy c_iy x_iy <= B; sum_y (x_iy + x_jy) <= 1 for all (i, j) in P.

A second objective maximises 2032 EV kWh/day served subject to the same constraints (coverage). 3,555 binaries, solved to relative gap 0.5% (limit 60 s); all reported gaps are <= 0.5%, most 0%. Cases: base; upside (EV growth x2, station elasticity 0.3); upside + capex -30%; and each of base/upside+capex-30% without canopy.

### Baselines (budget USD 8 M, best of 9 build years, same cannibalisation rule)
Rank by estimated beds, by population within 3 km, by 2030 modelled demand, and random order. Results table in `docs/BUSINESS_MODEL.md` (section on portfolios). Caveat from review: the naive rankings build every site that fits the budget regardless of NPV sign, in a single build year, up to 45 hubs, whereas the MILP may skip losers and stagger years; the quoted gains therefore overstate the value of optimisation versus a fair heuristic (NPV > 0 filter, staggered years), which was not run. The MILP also suffers an optimiser's curse (it picks the best of 395 noisy estimates).

## 5. Financial model (three structures)
Annual cash flows over 12 years, per hospital, build year y (`scripts/fin.py`): kWh = min(demand, deliverable capacity); PV self-consumption by the EV load from an hourly min(PV, EV shape) on 8,760 h; surplus PV valued at the host's tariff x PPA discount.
- S1 operator-owned: operator pays chargers + canopy + connection; margin = gross - (kWh - PV_ev) x 2.74 - 5% fees - 10% host share + PV surplus sold to host at 0.85 x 2.79 - opex.
- S2 host-financed canopy: host owns the canopy (capex_pv), uses PV at its tariff and sells the EV-coincident PV to the operator at the PPA price; operator owns chargers + connection and pays 5% site lease. NPV reported per party and jointly.
- S3 hospital-owned: hospital pays all capex and keeps the margin; operator earns 15% of gross revenue (85% of it net of cost to serve).
NPV at each party's rate (14% operator, 10% host), IRR by bisection, payback = first year cumulative cash >= 0 (linear interpolation).

## Limits
Euclidean 2 km cannibalisation (no network routing); one demand scenario per MILP; no grid-capacity constraint; no hospital meter data; bed counts estimated from footprints; demand is a modelled share of a national fleet, not observed utilisation; no ML was used because there is no labelled target to cross-validate (only about 8 sourced bed counts and no charger utilisation data), and an unvalidated model would add false precision.

## 6. Hourly demand, queue design and uncertainty (run of 2026-11-30)
Code: `scripts/hourly_demand.py` (hook), `scripts/hourly_fin.py` (plugs it into `fin.evaluate` by monkeypatch), `14_conformal_demand.py`, `15_hourly_effects.py`, `16_hourly_milp.py`. Outputs: `data/processed/conformal_demand.json`, `hourly_effects.json`, `hourly_milp.json`, `hourly_queue_tables.json`.

**Profile.** `PopAdapter` loads `/Users/khalid/projects/_shared_data/population/pop_api.py` (READY present; `profile_source = population_surface` in every output). Each hospital takes the arrival curve of the surface unit containing it (8 k-means clusters), blended by energy share with an assumed hospital visitor/staff pattern (shift changes about 07-08 and 14-15, outpatients 09-12, visiting hours 16-20). The surface shape is itself a survey-time proxy with an assumed night floor and no counter validation; the visitor/staff pattern is assumed. If READY is absent the scripts fall back to fully assumed profiles and label the outputs `fallback_assumption`; no such results are kept in the repo.

**Queue.** M(t)/M/c with hourly arrival rates (AC: 2 h occupancy, 12 kWh, 65% of energy; DC: 40 min, 30 kWh, 35%), Kolmogorov forward equations by matrix exponential, periodic steady state, chargers = smallest c with P(wait in the worst hour) <= 20%. Verified against Erlang C for a constant rate. For the same peak-hour share the time-varying queue is far more permissive than the stationary peak-hour Erlang C of the original `design()`: with a flat shape (peak 12% AC / 8% DC) 6 AC plugs serve 540 kWh/day against 278 under stationary Erlang C; 2 DC 1,636 against 1,189. Most of the hourly effect below is this change of queue treatment (variant FQ isolates it).

**Variants (build 2030, design year 2034, base fleet, 395 candidates).** F = original; FQ = flat 12%/8% peak shares with M(t)/M/c; H = surface shape with M(t)/M/c, also used for PV coincidence; Hs = H with the AC arrival shape sharpened to a 12% peak hour.
| | mean AC / DC | mean capex | mean NPV S1 | top-50 mean NPV S1 | NPV>0 (S1) |
|---|---|---|---|---|---|
| F | 8.3 / 1.5 | USD 184 k | -104 k | -89 k | 0 |
| FQ | 5.1 / 1.3 | 173 k | -92 k | -72 k | 0 |
| H | 5.7 / 1.5 | 178 k | -97 k | -75 k | 0 |
| Hs | 6.5 / 1.5 | 180 k | -100 k | -80 k | 0 |
Ranking against F: Spearman 0.96 (H, NPV S1; 0.94 for S2), top-10 overlap 8, top-25 18, top-50 36; FQ vs H: 0.94, 8, 22, 42. In the `upside_cheap` case the share of hospitals with NPV>0 moves from 35% to 45% (S1) and 67% to 71% (S2).

**Break-even (chargers only, 14%, 12 y, steady load).** The "standard hub" (4 AC + 2 DC, USD 56 k) breaks even at 835 kWh/day but cannot meet the 20% queue target at that load: its queue-feasible load is 160 kWh/day under the original stationary design, 317 under M(t)/M/c with flat peaks and 292 with the surface shape. A hub sized to the queue target breaks even at **1,060 kWh/day (11 AC + 2 DC, USD 71 k) with FQ, 1,620 (19 AC + 3 DC, USD 108 k) with H (most common catchment cluster, 12% visitor share), 1,580 with Hs, and 2,060 (33 AC + 3 DC, USD 139 k) with the original design**.

**Battery LP against the hourly profile.** USD 0 saving under the flat tariff; under the illustrative ToU about USD 4.0 k/yr for a 250 kWh battery (payback about 15 y), identical for both shapes because this LP lets the battery serve the hospital's flat load as well (the `08_dispatch_lp.py` figure of 20-30 y uses a different day sampling and EV-only discharge, so the two are not comparable).

**Conformal intervals and the hourly portfolio MILP.** See `docs/BUSINESS_MODEL.md`, section "Uncertainty and hourly evidence". The MILP itself (`09_milp.solve`) is unchanged; only the per-(hospital, year) capex and NPV table fed into it differ. `upside_cheap`, USD 8 M, S2: +1.96 M (F) vs +2.16 M (H), 43 vs 46 hubs; F-optimal portfolio valued under H: +1.99 M. Gaps <= 0.5%.
