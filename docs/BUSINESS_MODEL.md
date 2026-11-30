# Business model, stress-tested

All money in USD at EGP 54.7 per USD (2026-11-30) unless stated. Code: `scripts/fin.py`, `scripts/09_milp.py`, `scripts/10_sensitivity.py`, `scripts/11_unit_economics.py`. Every input and its status (verified / reported / derived / assumed) is in `docs/ASSUMPTIONS.md`. Numbers below are from the run of 2026-11-30 after the real-data audit (official tariffs, 464 mapped stations, measured building heights, one fleet basis shared with the sibling repo); the section "What the audit changed" at the end gives old and new values.

**All demand is modelled. There is no observed charger utilisation in this repo. Charger and PV prices, discount rates, visitor ratios and the fleet path are assumptions.**

## Verdict (read this first)
1. **As an EV-led business, hospital hubs do not pay in the base case under any of the three structures.** Of 395 candidate hospitals, none has a positive NPV when built in any year 2026-2034; the MILP selects zero hubs at every budget, and every naive portfolio loses USD 1.1-1.7 M at USD 8 M of capex. Mean capex of a hub in the 50 highest-demand hospitals is about USD 203 k (mostly canopy). Without a canopy two hospitals are marginally positive under S2 (USD +0.01 M in total): effectively zero.
2. **The hospital is a host, not a customer.** Visitors and staff generate about 13% of modelled hub energy in 2030 (33 of 262 kWh/day on average). The rest is catchment public demand, so ranking hospitals is mostly ranking *neighbourhoods* (3 km population, existing charger density). The two largest campuses (Nasser Institute, 1,583 kWh/day in 2035, and Al Demerdash, 1,466) lead on size; the next ten are mid-size hospitals (150-270 estimated beds) in catchments of 1.5-1.8 M people within 3 km.
3. **Break-even is above modelled demand for most sites.** A standard hub (4 AC 22 kW + 2 DC 60 kW, capex USD 56 k) needs about **835 kWh/day** for NPV = 0 at 14% over 12 years (621 kWh/day for an 8-year simple payback); with a 100 kWp canopy at USD 850/kWp it needs **1,459 kWh/day**. The modelled median candidate delivers 105 kWh/day in 2026, 215 in 2030 and 374 in 2035. That standard hub cannot serve 835 kWh/day within the queue target; see the hourly section for the queue-feasible figure.
4. **The canopy loses at the assumed USD 850/kWp.** NPV per kWp at 10% over 25 years: -346 / -180 / -8 USD at a host tariff of EGP 2.2 / 2.79 / 3.4. A rooftop system at an assumed USD 550/kWp is positive over 25 years (+161 USD/kWp at 2.79). Removing the canopy improves NPV by about USD 37-58 k per site on the 50 highest-demand hospitals. PV capex sources conflict about 4x, so **a real EPC quote is the single most valuable next action**. DC 60 kW at USD 18 k is the other unsourced driver.
5. **Batteries do not pay** under the real flat tariffs (LP saves USD 0); an illustrative ToU gives 20-30 year paybacks. Sell resilience, not arbitrage.
6. **What moves the result** (tornado, `web/data/sensitivity.json`: change in mean NPV over the 50 highest-demand hospitals, S2): capex -30% +66 k; station build-out elasticity 0.3 +42 k; retail price +20% +37 k; removing the canopy +37 k; demand x2 +29 k; hub attractiveness x2 +25 k; EGP shock to 70 with tariffs unchanged -35 k; USD tariff drift -3%/yr -24 k. Base mean NPV on that set is -59 k (S2), -78 k (S3), -89 k (S1); the median hub in the set sells 991 kWh/day in its fifth year. Capex -30% is the only single lever that reaches break-even, and only under S2 (needs -27%).
7. **Where it becomes investable**: when several favourable assumptions coincide. `upside` = EV adoption on the high path (fleet 148,700 by 2030 instead of 83,250) and stations growing slower than the fleet (elasticity 0.3; the pairing is somewhat contradictory, so treat it as a tail corner). `upside_cheap` adds capex -30%. USD 8 M budget:

*Reading note: the three NPVs are on different party bases (S1 operator only; S2 operator plus host, summed at 14% and 10%; S3 host only, excluding the operator fee), so the structure ranking is partly an accounting artefact. The naive baselines build every site that fits the budget regardless of NPV sign in one year, so the gains below overstate the value of optimisation. The robust results are the base-case verdict and the break-even demand, not the structure ranking.*

| Case, structure | hubs | capex | portfolio NPV (to 2026) | best naive ranking |
|---|---|---|---|---|
| upside, S1 | 17 | 4.5 M | +0.48 M | 0.00 M |
| upside, S2 | 21 | 5.4 M | +0.85 M | +0.42 M |
| upside, S3 | 16 | 4.3 M | +0.37 M | -0.14 M |
| upside_cheap, S1 operator-owned | 31 | 5.4 M | +1.26 M | +0.83 M |
| upside_cheap, S2 host canopy via PPA (operator + host) | 43 | 7.9 M | **+1.96 M** | +1.57 M |
| upside_cheap, S3 hospital-owned, mgmt fee | 35 | 6.7 M | +1.35 M | +1.14 M |
| upside_cheap, S2 without canopy | 47 | 4.7 M | **+2.08 M** | +1.75 M |

HiGHS gaps are <= 0.5% on all solves (0.2% on the S2 row). In the `upside_cheap` S2 portfolio the operator's median payback is 4.5 years (median IRR 25%), the host's canopy payback 6.8 years (host NPV +0.22 M in total), and the 43 hubs are built 2028-2034 (2, 2, 4, 11, 12, 6, 6 per year). Hospitals with a positive NPV for a 2030 build (S1 / S2 / S3): base 0 / 0 / 0, upside 31 / 75 / 16, upside_cheap 137 / 263 / 189 of 395.

## Which structure works
- **S1 operator-owned** carries canopy risk on the operator's 14% hurdle.
- **S2 host-financed canopy via PPA** is best in every case where anything is positive because it moves the low-return asset to the party with the cheaper capital (10%) and the 24-hour load. It needs a legal basis: see regulation below.
- **S3 hospital-owned with management fee**: the hospital takes full demand risk; the operator's fee is about 15% of revenue.
- **Recommended path: chargers first, solar separately.** The best portfolio overall is chargers-only under S2 (USD 4.7 M, 47 hubs, +2.08 M in the upside + capex case). Prepare EV-ready bays at the sites with the highest 3 km population and the fewest existing chargers; add DC capacity on a utilisation trigger; finance rooftop PV at the hospital through an ESCO/PPA once a quote confirms the price.
- A model caveat: chargers are sized to the demand four years ahead, which buys capacity that earns below the hurdle in the early years. This argues for **modular, trigger-based capacity**.

## Revenue and cost logic
- Retail AC EGP 3.97 and DC EGP 7.67 per kWh (Infinity, Aug 2026, page read). Supply price EGP 2.74 per kWh is the published EgyptERA low-voltage price for "other users" from April 2026 (page read 2026-11-30); 2.74 x 1.45 and 2.74 x 2.8 reproduce the two retail prices. The model uses low voltage for every hub (medium voltage is 2.55). The hospital tariff of 2.79 is the published commercial top bracket; that hospitals are billed on it is assumed. **Margin: AC EGP 1.23 (USD 0.022/kWh), DC EGP 4.93 (USD 0.090/kWh) before fees and host share.** AC energy barely pays for its charger; DC carries the business. Blended (65% AC / 35% DC, assumed split): about USD 0.046 gross.
- Solar kWh used by the EV load avoids the 2.74 supply price; surplus goes to the hospital at 85% of EGP 2.79 (assumed PPA discount).
- Costs (all assumed): AC USD 1,500, DC 60 kW USD 18,000, connection from USD 8 k, canopy USD 850/kWp, opex 2.5% / 1.5%.

## Regulation: verified vs unverified
| Question | Status | Evidence |
|---|---|---|
| May a private operator sell charging to the public? | **Verified (secondary)**: only EgyptERA-licensed companies, buying from licensed distribution companies | Masrawy 3 Sep 2025 reporting Decision 101/2025 |
| May the hospital itself resell kWh? | **Unverified, inference**: assume no without a licence or a licensed partner | no source addresses a host reselling |
| Retail price cap | **Verified (secondary)**: 1.45x supply AC, 2.8x DC; Sept 2025 LE3.39 / 6.55 | Masrawy, Ahram |
| Operator retail today | **Verified**: Infinity AC 3.97, DC 7.67 (Aug 2026), equal to 1.45x / 2.8x the published LV price of 2.74. Other operators' prices not found | Masrawy 7 Aug 2026; EgyptERA table |
| Licence terms | **Conflict**: 1-year licence and EGP 10 M capital for Elsewedy Plug / Ikarus (Zawya, undated) vs a 5-year, 50 stations/yr claim (unsourced) | |
| Decree 14/2022 | **Verified (primary, read 2026-11-30)**: 2022 prices AC 169 / 189 pt, DC up to 50 kW 375 pt, LV supply 121.3 pt, valid one year; superseded | https://egyptera.org/en/download/pdf/DecNo14_2022.pdf |
| Commercial / hospital tariff | **Verified (primary)**: EgyptERA table from April 2026, commercial 162-279 pt by bracket, LV other users 274, MV other users 255. **Not found**: a hospital category or time-of-use tariff | https://egyptera.org/en/TarrifApril2026.aspx |
| Behind-the-meter PV (own use) | **Verified (CMS guide, undated)**: self-consumption allowed, >500 kW needs an EgyptERA licence, 1,000 MW national cap, battery <= 20% of generation | status in 2026 reported as in flux (unverified) |
| Third-party-owned canopy selling to a host (S2) | **Open**: sources say net metering applies only if the off-taker owns the plant; legality of a small on-site PPA unclear | needs EgyptERA / counsel |
| Exports to grid | **Unverified**: valued at zero in the model | |
The sibling flagged resale as the largest uncertainty; **it remains open** for S2/S3 and is cleanly resolved only for S1 via a licensed operator.

## Challenging the idea (why it may not be viable)
- Demand is modelled from an assumed Greater Cairo fleet of about 17,800 EVs in 2026 (60% of the 18,500 licensed nationally to end-2025, grown by an assumed factor). The system average is 84 kWh/day per mapped station (modelled); the average hospital hub is modelled about 46% busier through population and charger-density factors, an unproven location premium that favours viability.
- Visitors are 13% of energy. A "hospital EV hub" is mostly a neighbourhood charging site in a hospital car park.
- Bed counts are footprint x height estimates; parking is unmapped at 386 of 395 candidates, so canopy sizes are assumed; a hospital's tariff category, load and willingness to host are unverified.
- FX: with tariffs fixed in EGP and EGP at 70 per USD, mean NPV falls by USD 29-35 k per site on the 50 highest-demand hospitals.
- Public hospitals have procurement rules; a 12-year exclusive concession may not be allowed.
- On the base path no build year to 2034 is positive.

## Financing and grants (not verified)
EBRD GEFF / IFC lines via CIB, NBE and others (search summaries only); no hospital-specific green loan product found; GIZ programmes not found.

## Uncertainty and hourly evidence (run of 2026-11-30)
Scripts `14_conformal_demand.py`, `15_hourly_effects.py`, `16_hourly_milp.py` (design in `docs/OR_MODEL.md` section 6). Computed from repo data by those scripts; the inputs keep the status given in `docs/ASSUMPTIONS.md`. The hourly arrival shape comes from the shared population surface (a survey-time proxy with an assumed night floor, no counter validation; it describes people arriving, not EV plug-ins). The earlier results from an invented fallback profile were deleted because they no longer match the inputs.

**1. What the demand interval covers.** There is no observed charging demand. The only held-out real signal is installed public-charger kW within 3 km of each of the 395 hospitals (44 blocks of 5 km). A charger-free version of the demand proxy was calibrated against log(installed kW + 22) by spatial-block split conformal prediction. Empirical coverage on unseen blocks: **86.3% at the 90% target (sd 0.14, 5th percentile 58%) and 76.3% at 80%**, against 90.2% / 80.7% for a naive random split. **The proxy has no out-of-block skill for the observable: block-CV R2 -0.07, Spearman -0.04, fitted slopes negative** (hospitals in the densest catchments sit in areas with fewer installed chargers). The 90% interval is x0.07 to x15.2 around modelled hospital demand: nearly uninformative about level. It covers the proxy's error for where chargers were installed; it does not cover error against true kWh/day, the visitor component, non-demand drivers of installation, fleet path or tariffs. Translating it to demand assumes proportionality (assumed).

**2. NPV under the interval (build 2030, base fleet, 395 hospitals).** Share with NPV > 0 at the lower bound / median / upper bound of demand: **S1 0% / 0% / 70%, S2 0% / 0% / 83%, S3 0% / 0% / 66%**; the probability-weighted share under residual-resampled demand is 3.2% (S1), 5.7% (S2), 2.2% (S3). The upper bound is x15 demand, beyond what the proxy supports, so the 66-83% is an outer corner, not a forecast. In the `upside_cheap` case the S2 share is 0% / 67% / 100%.

**3. Ranking.** Top-25 hospitals by S1 NPV: mean probability that a point-estimate top-25 hospital is in the top-25 is **0.26** (0.29 with block-shared errors); none has P >= 0.5, none passes an interval non-overlap test; for the top-10 the mean probability is 0.19 (S2: 0.32 / 0.19). Read: the model cannot name individual hospitals; it can only say which neighbourhood types are less bad.

**4. Hourly demand.** (i) **The 835 kWh/day "standard hub" break-even is not queue-feasible**: a 4 AC + 2 DC hub meets the 20% wait target only up to 160 kWh/day (original stationary design), 317 (time-varying queue, flat peak shares) or 292 (population-surface shape). A hub sized to the queue target breaks even at **1,060 kWh/day** (11 AC + 2 DC, USD 71 k) with the flat-peak time-varying queue, **1,620** (19 AC + 3 DC, USD 108 k) with the population-surface shape of the most common catchment cluster, 1,580 with a 12% AC peak, and **2,060** (33 AC + 3 DC, USD 139 k) with the original stationary design. Against a modelled median of 374 kWh/day in 2035 the gap does not close. (ii) Mean S1 NPV over 395 hospitals moves from -104 k (original) to -97 k (hourly) and the top-50 mean from -89 k to -75 k; mean AC plugs fall from 8.3 to 5.7. **This is mostly a change of queue treatment**: the control with flat peak shares gives -92 k. (iii) Ranking vs original: Spearman 0.96 (S1), top-25 overlap 18 of 25, top-50 36 of 50. (iv) Battery: still no value at the flat tariff; illustrative ToU payback about 15 years, unchanged by shape.

**5. Portfolio MILP, hourly design (`hourly_milp.json`, gap <= 0.5%).** Base case: at most 0 hubs for any NPV objective, unchanged in substance. Coverage objective at USD 8 M: 62 hubs / 21,435 kWh/day (original) vs 65 / 21,674 (hourly), portfolio NPV S2 -3.05 M vs -2.94 M: no solution is profitable. `upside_cheap`, USD 8 M, S2: portfolio NPV **+1.96 M (original) vs +2.16 M (hourly)**, 43 vs 46 hubs; a portfolio chosen under the original model and valued with hourly cash flows gives +1.99 M, so ignoring the hourly design costs 8.0% (USD 0.17 M); best naive ranking by demand: +1.57 M (original), +1.76 M (hourly). S1: +1.26 M vs +1.39 M. Chargers-only: S2 +2.08 M vs +2.31 M (56 hubs). The flat-queue control gives +2.34 M (S2, 8 M). Hospitals with NPV > 0 for a 2030 build in that case: S1 35% -> 45%, S2 67% -> 71%.

**What this adds:** honest coverage statements (the proxy is near-uninformative), a siting model that respects a queue target, and a break-even stated for a queue-feasible hub. **What it does not:** the base case is not rescued; the upside rows gain mostly because the queue rule is less conservative, not because demand is better known; no individual hospital can be ranked with confidence; demand is still proxy-based with no utilisation data.

## What the audit of 2026-11-30 changed
Inputs: exchange rate 53.8 -> 54.7 (fetched); EV supply 2.74 and hospital tariff 2.79 now read on the official EgyptERA table (values unchanged); mapped stations 457/460 -> 464 (Open Charge Map cross-check); floors from a flat 4 -> GlobalBuildingAtlas heights / 3.5 m; outpatient ratio 1.0 -> 0.88; fleet basis aligned with the sibling repo (11,100 is the end-2025 stock; 17,760 in 2026 instead of 11,100), which removes the old disagreement between 53 and 85 kWh/day per station (now 84 in both repos).

| Headline | Before | After |
|---|---|---|
| Candidates (100+ estimated beds) | 515 | 395 |
| Median modelled demand 2026 / 2030 / 2035, kWh/day | 68 / 138 / 236 | 105 / 215 / 374 |
| Top candidate 2030 / 2035 | 436 / 766 | 832 / 1,583 |
| Visitor and staff share of energy, 2030 | 12% (20 of 172) | 13% (33 of 262) |
| Break-even, standard hub, chargers only / with canopy | 820 / 1,430 | 835 / 1,459 |
| Queue-feasible break-even (surface shape) | 1,080 | 1,620 |
| Positive NPV, base, any structure and year | 0 of 515 | 0 of 395 |
| Positive NPV for a 2030 build, upside (S1 / S2 / S3) | 0 / 40 / 0 | 31 / 75 / 16 |
| Positive NPV for a 2030 build, upside_cheap | 141 / 247 / 174 | 137 / 263 / 189 |
| Top-50 reference set: mean NPV S1 / S2 / S3 | -92 k / -67 k / -80 k | -89 k / -59 k / -78 k |
| Top-50 reference set: median sales in year 5 | 649 kWh/day | 991 kWh/day |
| Naive portfolios, base, USD 8 M | -1.2 to -1.8 M | -1.1 to -1.7 M |
| upside, S2, USD 8 M | 17 hubs, +0.20 M | 21 hubs, +0.85 M |
| upside_cheap S1 / S2 / S3, USD 8 M | +0.57 / +1.15 / +0.64 M | +1.26 / +1.96 / +1.35 M |
| upside_cheap, S2 without canopy | 48 hubs, +1.25 M | 47 hubs, +2.08 M |
| Canopy NPV per kWp, 25 y, tariff 2.79 (roof at 550) | -167 (+174) | -180 (+161) |
| Conformal 90% interval on demand | x0.08 to x12.8 | x0.07 to x15.2 |

The verdict did not change: nothing pays in the base case. The upside corners look better than before, mainly because the fleet basis is now 1.6 times larger in every year; that basis is an assumption shared with the sibling repo, not a measurement.
