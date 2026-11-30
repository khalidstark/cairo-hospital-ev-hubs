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

## 6. Hourly demand, queue design and uncertainty (added 2026-11-30)
Code: `scripts/hourly_demand.py` (hook), `scripts/hourly_fin.py` (plugs it into `fin.evaluate` by monkeypatch; `fin.py` and scripts 01-13 unchanged), `14_conformal_demand.py`, `15_hourly_effects.py`, `16_hourly_milp.py`. Outputs: `data/processed/conformal_demand.json`, `hourly_effects.json`, `hourly_milp.json`, `hourly_queue_tables.json`.

**Hook.** Fallback profile = energy-weighted mix of a hospital visitor/staff arrival shape (shift changes about 07-08 and 14-15, outpatients 09-12, visiting hours 16-20; built from dwell logic) and the public double-peak shape (the sibling's, assumed). **All shapes are assumptions; none is measured.** `PopAdapter` loads `/Users/khalid/projects/_shared_data/population/pop_api.py` if `READY` exists; it did not exist when these runs were made, so `profile_source = fallback_assumption` in every output file.

**Queue.** M(t)/M/c with hourly arrival rates (AC: 2 h occupancy, 12 kWh, 65% of energy; DC: 40 min, 30 kWh, 35%), Kolmogorov forward equations by matrix exponential, periodic steady state, chargers = smallest c with P(wait in the worst hour) <= 20%. Verified against Erlang C for a constant rate. **Important finding:** for the same peak-hour share, the time-varying queue is far more permissive than the stationary peak-hour Erlang C the original `design()` uses, because a one-hour peak does not let a 2-hour-dwell queue reach steady state. With a flat shape (peak 12% AC / 8% DC) 6 AC plugs serve 540 kWh/day under M(t)/M/c against 278 under stationary Erlang C; 2 DC 1,636 against 1,189. Most of the hourly effect below is this change of queue treatment, not the hospital shape (variant FQ isolates it).

**Variants (build 2030, design year 2034, base fleet, all 515 candidates).** F = original; FQ = flat 12%/8% peak shares with M(t)/M/c; H = hospital hourly shape with M(t)/M/c, also used for the PV-coincidence term; Hs = H with the AC arrival shape sharpened so its peak hour carries 12%.
| | mean AC / DC | mean capex | mean NPV S1 | top-50 mean NPV S1 | NPV>0 (S1) |
|---|---|---|---|---|---|
| F | 6.1 / 1.3 | USD 166 k | -99 k | -92 k | 0 |
| FQ | 4.0 / 1.2 | 159 k | -91 k | -81 k | 0 |
| H | 3.9 / 1.2 | 160 k | -92 k | -81 k | 0 |
| Hs | 4.7 / 1.2 | 162 k | -94 k | -85 k | 0 |
Ranking against F: Spearman 0.93 (H, NPV S1; 0.86 for S2), top-10 overlap 4, top-25 16, top-50 33; FQ vs H: 0.96, 5, 17, 40. In the `upside_cheap` case the share of hospitals with NPV>0 moves from 27% to 35% (S1) and 48% to 57% (S2).

**Break-even (chargers only, 14%, 12 y, steady load).** The repo's "standard hub" (4 AC + 2 DC, USD 56 k) breaks even at 821 kWh/day, but that hub **cannot meet the 20% queue target** at that load: with 4 AC + 2 DC the queue-feasible load is 160 kWh/day under the original stationary design and 310-317 under M(t)/M/c. A hub sized to the queue target breaks even at **1,050 kWh/day (11 AC + 2 DC, capex USD 71 k) with the hourly or FQ design, 1,170 with the sharpened shape, and 2,000 kWh/day (32 AC + 3 DC, USD 137 k) with the original stationary peak-hour design**. Against a modelled median of 236 kWh/day by 2035 (top candidate 766) the gap does not close.

**Battery LP against the hourly profile.** USD 0 saving under the flat tariff; under the illustrative ToU about USD 4.1 k/yr for a 250 kWh battery (payback about 15 y), identical for the shared and the hospital shape because this LP lets the battery serve the hospital's flat load as well (the earlier `08_dispatch_lp.py` figure of 19-27 y uses a different day sampling and EV-only discharge, so the two are not comparable).

**Conformal intervals.** `14_conformal_demand.py`; see `docs/BUSINESS_MODEL.md`. **Portfolio MILP with hourly demand:** see `docs/BUSINESS_MODEL.md` (table) and `hourly_milp.json`; the MILP itself (`09_milp.solve`) is unchanged, only the per-(hospital, year) capex and NPV table fed into it differ.

## 7. Update: real population surface replaces the fallback profile (2026-11-30)
READY now exists in `/Users/khalid/projects/_shared_data/population/`. `hourly_fin.py` takes each hospital's catchment arrival shape from the surface unit containing it (`attr` curve, 8 k-means clusters), blends it with the hospital visitor/staff pattern by energy share, and feeds that to the M(t)/M/c design and PV coincidence; `profile_source = population_surface`. Fallback results are kept as `*_fallback.json`. The surface shape is partly assumed (survey-time proxy, night floor assumed, no counter validation) and describes people, not plug-ins. Changes vs the fallback numbers (build 2030, base):
- Mean AC plugs 6.1 (original) -> 4.2 (fallback 3.9); mean S1 NPV -99 k -> -95 k (fallback -92 k); top-50 -92 k -> -82 k (fallback -81 k). The original-to-hourly gain is smaller with the real shapes; the flat-peak queue control still gives -91 k, so the gain remains mostly the queue treatment.
- Ranking vs original: Spearman 0.97 (S1; fallback 0.93), top-10/25/50 overlap 6/19/40 (fallback 4/16/33).
- Queue-feasible break-even (chargers only, 14%, 12 y): **1,080 kWh/day** (12 AC + 2 DC, USD 74 k) with the surface (fallback 1,050), 1,200 with a 12% AC peak, 2,000 with the original stationary design. The 4 AC + 2 DC "standard hub" is queue-feasible only up to 282 kWh/day (fallback 310).
- `upside_cheap`, USD 8 M, S2: portfolio NPV +1.15 M (original) vs **+1.46 M** (surface; fallback +1.56 M); a portfolio chosen under the original model and valued with surface cash flows gives +1.37 M (-6.7%). Hospitals with NPV>0 (S1/S2) 27%/48% -> 33%/54%. Base case still builds nothing for any NPV objective; coverage objective at USD 8 M: 67 vs 69 hubs, S2 NPV -3.07 M vs -2.90 M. MILP gaps <= 0.1% here.
The conformal intervals (section 6) are unaffected (they do not use the hourly profile).
