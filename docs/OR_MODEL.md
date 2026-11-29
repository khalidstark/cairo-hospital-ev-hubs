# Operations-research model

Code: `scripts/hosp_lib.py` (demand, queueing), `scripts/fin.py` (cash flows), `scripts/07_queueing.py`, `scripts/08_dispatch_lp.py` (LP), `scripts/09_milp.py` (portfolio MILP). Solver: HiGHS 1.16 through SciPy (`linprog`, `milp`).

## 1. Demand and hospital ranking
Per hospital i (515 candidates, estimated beds >= 100): beds_i = footprint_i x floors / 150 m2. Daily vehicle arrivals v_i = beds_i x [(1.0 + 1.5) / 2.2 x 0.40 + 2.0 x 0.25]; dwell 2 h patients/visitors, 8 h staff (mean 5.1 h). EV visits = v_i x EV share(t) x 1.5. Visitor energy = visits x 0.5 plug-in x 12 kWh. Catchment public demand: kWh_pub,i(t) = D(t) / S(t) x f_i x c_i, with D(t) = fleet(t) x 2.2 kWh/day, S(t) = 457 x (fleet(t)/fleet(2026))^0.6, f_i = clip(pop_3km/622,000; 0.2, 2.5), c_i = clip(9/(chargers within 3 km + 1); 0.6, 1.6). Calibration check (corrected after review): the system average is D/S = 11,100 x 2.2 / 457 = 53 kWh/day per mapped station in 2026; because the mean of f x c over hospitals is 1.54, the average hospital hub is modelled 54% busier (about 82-87 kWh/day) than the average station, a deliberate but unproven location premium. The sibling's ~85 kWh/day is itself modelled (39 MWh/day over 457 stations), not observed. This premium and the overlap between visitor charging and the 2.2 kWh/EV/day public figure both favour viability, so the true base case is, if anything, worse. Ranking: by kWh/day in 2030 and 2035 (`hospitals_master.csv`). Dwell time barely discriminates between hospitals (all 5.1 h) because the mix is fixed by assumption; it matters for plug occupancy, not for ranking.

## 2. Charger count: M/M/c (Erlang C)
Offered load a = lambda x s (erlangs). AC: peak hour 12% of daily sessions, occupancy 2 h; DC: 8% of sessions, 40 min, 30 kWh. Smallest c with P(wait) = C(c, a) <= 20%; minimum 2 AC. Table (`web/data/queue_table.json`): with P(wait) <= 20% the maximum utilisation is 20% (c=1), 30% (2), 40% (3), 50% (4), 60% (6 and 8). Plug occupancy is not energy utilisation: with 2 h AC stays and 12 kWh sessions, plugs are used at 20-60% while delivered energy is only ~5% of nameplate, which is why AC energy is cheap to host but earns little.

## 3. Solar canopy + battery dispatch LP
For each archetype (200, 400, 1,000 beds), PV kWp from the canopy rule, EV load (2032 base), hospital load (135 kWh/m2/yr, ~flat). 12 representative days (median-irradiance day of each month, PVGIS 2020) x 24 h, weighted by days per month. Variables per hour: grid to EV, grid to host, PV to EV, PV to host, battery charge, discharge to EV, discharge to host, SOC (cyclic daily); efficiencies 0.92 charge, 0.98 discharge; power = capacity/2. Objective: minimise annual grid cost. Tariffs: flat EV supply 2.74 EGP/kWh (the real tariff) and an **illustrative** time-of-use (0.6x night, 1.6x 18-22 h; Egypt has no such tariff for this class). The hospital's commercial block tariff is saturated by its volume, so its marginal price is flat. Result (`web/data/battery_lp.json`): battery saves USD 0 per year under the flat tariff; under the illustrative ToU a 100-250 kWh battery saves USD 1.0-2.9 k/yr for USD 25-62 k (payback 19-27 years). The optimiser therefore sizes zero battery; the value of a battery at a hospital is resilience, not arbitrage (hospitals already hold diesel gensets; unquantified).

## 4. Portfolio MILP (location + build year)
Sets: I = 515 hospitals, Y = 2026..2034. Binary x_iy = build hospital i in year y. Parameters: capex c_iy (chargers + canopy + connection, from the design in section 2 for demand four years after build), value v_iy = NPV to 2026 of the capex-bearing party (S1 operator; S2 operator + host, discounted at their own rates; S3 hospital), B budget, N_max = 15 builds per year, cannibalisation pairs P = {(i, j): distance < 2 km}.

max sum_iy v_iy x_iy
s.t. sum_y x_iy <= 1 for all i; sum_i x_iy <= N_max for all y; sum_iy c_iy x_iy <= B; sum_y (x_iy + x_jy) <= 1 for all (i, j) in P.

A second objective maximises 2032 EV kWh/day served subject to the same constraints (coverage). 4,635 binaries, solved to relative gap 0.5% (limit 60 s); all reported gaps are <= 0.5%, most 0%. Cases: base; upside (EV growth x2, station elasticity 0.3); upside + capex -30%; and each of base/upside+capex-30% without canopy.

### Baselines (budget USD 8 M, best of 9 build years, same cannibalisation rule)
Rank by estimated beds, by population within 3 km, by 2030 modelled demand, and random order. Results table in `docs/BUSINESS_MODEL.md` (section on portfolios). Caveat from review: the naive rankings build every site that fits the budget regardless of NPV sign, in a single build year, up to 45 hubs, whereas the MILP may skip losers and stagger years; the quoted gains therefore overstate the value of optimisation versus a fair heuristic (NPV > 0 filter, staggered years), which was not run. The MILP also suffers an optimiser's curse (it picks the best of 515 noisy estimates).

## 5. Financial model (three structures)
Annual cash flows over 12 years, per hospital, build year y (`scripts/fin.py`): kWh = min(demand, deliverable capacity); PV self-consumption by the EV load from an hourly min(PV, EV shape) on 8,760 h; surplus PV valued at the host's tariff x PPA discount.
- S1 operator-owned: operator pays chargers + canopy + connection; margin = gross - (kWh - PV_ev) x 2.74 - 5% fees - 10% host share + PV surplus sold to host at 0.85 x 2.79 - opex.
- S2 host-financed canopy: host owns the canopy (capex_pv), uses PV at its tariff and sells the EV-coincident PV to the operator at the PPA price; operator owns chargers + connection and pays 5% site lease. NPV reported per party and jointly.
- S3 hospital-owned: hospital pays all capex and keeps the margin; operator earns 15% of gross revenue (85% of it net of cost to serve).
NPV at each party's rate (14% operator, 10% host), IRR by bisection, payback = first year cumulative cash >= 0 (linear interpolation).

## Limits
Euclidean 2 km cannibalisation (no network routing); one demand scenario per MILP; no grid-capacity constraint; no hospital meter data; bed counts estimated from footprints; demand is a modelled share of a national fleet, not observed utilisation; no ML was used because there is no labelled target to cross-validate (only about 8 sourced bed counts and no charger utilisation data), and an unvalidated model would add false precision.
