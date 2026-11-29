# Business model, stress-tested

All money in USD at EGP 53.8 per USD unless stated. Code: `scripts/fin.py`, `scripts/09_milp.py`, `scripts/10_sensitivity.py`, `scripts/11_unit_economics.py`. Parameters and their status (verified / derived / assumed) are in `docs/ASSUMPTIONS.md`.

## Verdict (read this first)
1. **As an EV-led business, hospital hubs do not pay in the base case under any of the three structures.** Of 515 candidate hospitals, none has a positive NPV when built in any year 2026-2034; the MILP therefore selects zero hubs at every budget, and every naive portfolio loses USD 1.2-1.8 M at USD 8 M of capex. Mean capex of a hub in the top-50 reference set is about USD 175 k (mostly canopy).
2. **The hospital is a host, not a customer.** Visitors and staff generate only about 12% of modelled hub energy in 2030 (20 of 172 kWh/day on average). The rest is catchment public demand, so ranking hospitals is mostly ranking *neighbourhoods* (3 km population, existing charger density). The top 2035 demand site is Nasser Institute (766 kWh/day); most of the next ten are mid-size hospitals (200-460 estimated beds) in catchments of 1.5-1.8 M people within 3 km, not the biggest hospitals.
3. **Break-even is far above modelled demand.** A standard hub (4 AC 22 kW + 2 DC 60 kW, capex USD 56 k) needs about **820 kWh/day** for NPV = 0 at 14% over 12 years (610 kWh/day for an 8-year simple payback); with a 100 kWp canopy at USD 850/kWp it needs **1,430 kWh/day**. The modelled median candidate delivers 68 kWh/day today, 138 in 2030 and 236 in 2035; the top candidates reach 436 (2030) and 766 (2035).
4. **The canopy loses at USD 850/kWp (a sibling assumption, not a finding).** At USD 850/kWp the canopy loses at every tested hospital tariff over 12 years (NPV per kWp at 10% over 25 years: -336 / -167 / +8 USD at EGP 2.2 / 2.79 / 3.4). A rooftop system at USD 550/kWp is positive over 25 years (+174 USD/kWp at 2.79) and a hospital roof is far larger than its carpark (Shefaa Al Orman hospital: 4.5 kW of roof PV per bed against 0.55 kWp/bed for our canopy rule). Removing the canopy improves portfolio NPV by USD 30-48 k per site. PV capex sources conflict about 4x (EGP 14 k/kW vs USD 1,100/kW), so **a real EPC quote is the single most valuable next action**; reviewer test: canopy at USD 350/kWp plus -30% on all capex makes the top-50 S2 NPV positive at all 50 sites. DC 60 kW at USD 18 k is the other unsourced driver.
5. **Batteries do not pay** under the real flat tariffs (LP saves USD 0); an illustrative ToU gives 19-27 year paybacks. Sell resilience, not arbitrage.
6. **What flips the sign** (see tornado, `web/data/sensitivity.json`, mean NPV change over the 50 highest-demand hospitals, S2): capex -30% +56 k; retail price +20% +25 k; EGP shock to 70 with tariffs unchanged -28 k; USD tariff drift -3%/yr -18 k; removing the canopy +30 k; hub attractiveness x2 +31 k; station build-out elasticity 0.3 (stations grow slower than the fleet) +27 k. Base NPV is negative for the whole top-50 (mean -67 k for S2, -80 k S3, -92 k S1), so no single lever fixes it except capex.
7. **Where it becomes investable**: only if three favourable assumptions coincide: EV adoption on the high path (fleet 93,000 by 2030 instead of 52,000), stations growing slower than the fleet (elasticity 0.3; this pairing is somewhat contradictory, faster adoption would normally draw more stations, so treat it as a tail corner rather than a forecast) and capex about 30% lower. Then (`upside_cheap`, USD 8 M budget):

*Reading note (reviewer finding): the three NPVs are on different party bases (S1 operator only; S2 operator plus host, summed at 14% and 10%; S3 host only, excluding the operator fee), so the structure ranking is partly an accounting artefact. Without a canopy S1 and S2 are the same business (10% vs 5% host split); the +1.25 M vs +1.15 M difference between chargers-only and canopy is inside model noise, and the 8 M budget binds only for the canopy case. The naive baselines build every site regardless of NPV sign in one year, so the gains below overstate the value of optimisation. The robust results are the base-case verdict and the break-even demand, not the structure ranking.*

| Structure | hubs | capex | portfolio NPV (to 2026) | best naive ranking | gain |
|---|---|---|---|---|---|
| S1 operator-owned | 31 | 4.7 M | +0.57 M | +0.25 M (by demand) | +128% |
| S2 host canopy via PPA (operator + host) | 44 | 8.0 M | **+1.15 M** | +0.91 M | +26% |
| S3 hospital-owned, mgmt fee | 35 | 7.1 M | +0.64 M | +0.48 M | +33% |
| S2 without canopy (chargers + lease) | 48 | 4.0 M | **+1.25 M** | +1.03 M | +21% |

Optimality gap reported by HiGHS is <= 0.02% on all rows. In that case the S2 portfolio has operator payback about 4.9 years (median IRR 23%), host canopy payback 7.4 years (host NPV only +0.06 M: the canopy barely clears the 10% hurdle), 44 hubs rolling out 2028-2034 (2, 2, 6, 15, 5, 4, 10 per year).
Under the middle `upside` case (fast adoption only, capex as modelled) only S2 (17 hubs, +0.20 M) and S1 (8 hubs, +0.04 M) are positive; S3 is not.

## Which structure works
- **S1 operator-owned** carries canopy risk on the operator's 14% hurdle: worst on every metric except speed.
- **S2 host-financed canopy via PPA** wins in every case where anything is positive because it moves the low-return asset to the party with the cheaper capital (10%) and the 24-hour load, and gives the operator a lease-light, charger-only investment. It needs a legal basis: see regulation below.
- **S3 hospital-owned with management fee** works only in the best case: the hospital takes full demand risk, the operator risk-free fee is about 15% of revenue (operator NPV positive but small).
- **Recommended path: chargers first, solar separately.** The best portfolio overall is chargers-only under S2 (USD 4.0 M, 48 hubs, +1.25 M in the upside+capex case). Do EV-ready bays (conduit, transformer headroom, 2 AC + 1 DC) now at the sites with the highest 3 km population and the fewest existing chargers; add DC capacity on a utilisation trigger (>= 35% on the first DC unit); finance rooftop PV at the hospital through an ESCO/PPA once a quote confirms USD <= 600/kWp.
- A model caveat found in the sensitivity run: in the base case NPV is *non-monotone* in demand (a 0.5x demand multiplier looks better than 1x) because chargers are sized to the demand four years ahead, which buys capacity that earns below the hurdle. This argues for **modular, trigger-based capacity** rather than sizing to the future peak.

## Revenue and cost logic
- Retail AC EGP 3.97 and DC EGP 7.67 per kWh (Infinity, Aug 2026; verified as reported). Supply price 2.74 EGP/kWh is derived from those retail prices assuming they sit at the caps (circular, so unverified); Decision 101 prices supply by connection voltage (Sept 2025: MV 1.94 vs LV 2.34), and the model uses LV for every hub. The hospital marginal tariff of 2.79 is an unverified single-snippet figure. **Margin: AC EGP 1.23 (USD 0.023/kWh), DC EGP 4.93 (USD 0.092/kWh) before fees and host share.** AC energy barely pays for its charger; DC carries the business. Blended (65% AC / 35% DC): about USD 0.047 gross, 0.04 net.
- Solar kWh used by the EV load avoids the 2.74 supply price; surplus goes to the hospital at 85% of EGP 2.79.
- Costs: AC USD 1,500, DC 60 kW USD 18,000 (no Egyptian installed price found), connection from USD 8 k, canopy USD 850/kWp, opex 2.5% / 1.5%.

## Regulation: verified vs unverified
| Question | Status | Evidence |
|---|---|---|
| May a private operator sell charging to the public? | **Verified (secondary)**: only EgyptERA-licensed companies, buying from licensed distribution companies | Masrawy 3 Sep 2025 reporting Decision 101/2025 |
| May the hospital itself resell kWh? | **Unverified, inference**: assume no without a licence or a licensed partner | no source addresses a host reselling |
| Retail price cap | **Verified (secondary)**: 1.45x supply AC, 2.8x DC; Sept 2025 LE3.39 / 6.55 | Masrawy, Ahram |
| Operator retail today | **Verified**: Infinity AC 3.97, DC 7.67 (Aug 2026). Other operators' prices not found | Masrawy 7 Aug 2026 |
| Licence terms | **Conflict**: 1-year licence and EGP 10 M capital for Elsewedy Plug / Ikarus (Zawya, undated) vs a 5-year, 50 stations/yr claim (unsourced) | |
| Decree 14/2022 | **Not found** (do not cite) | |
| Commercial / hospital tariff | **Unverified**: +20% in April 2026 verified, brackets 162-279 piasters from one snippet; no hospital category or ToU found | |
| Behind-the-meter PV (own use) | **Verified (CMS guide, undated)**: self-consumption allowed, >500 kW needs an EgyptERA licence, 1,000 MW national cap, battery <= 20% of generation | status in 2026 reported as in flux (unverified) |
| Third-party-owned canopy selling to a host (S2) | **Open**: sources say net metering applies only if the off-taker owns the plant; legality of a small on-site PPA unclear | needs EgyptERA / counsel |
| Exports to grid | **Unverified**: valued at zero in the model | |
The sibling flagged resale as the largest uncertainty; **it remains open** for S2/S3 and is cleanly resolved only for S1 via a licensed operator.

## Challenging the idea (why it may not be viable)
- Demand is modelled from a national fleet of ~11,000 EVs; no observed utilisation exists in this repo and the sibling models mapped stations at ~85 kWh/day (modelled, not observed); the system average here is 53. Hospitals do not add captive demand.
- Visitors are 12% of energy. A "hospital EV hub" is mostly a good neighbourhood charging site that happens to sit in a hospital carpark.
- Bed counts are footprint estimates (+-50%); parking is largely unmapped; hospital tariffs, loads and a hospital's willingness to host are unverified.
- FX: with tariffs fixed in EGP and EGP at 70 per USD, NPV falls by USD 22-28 k per site on the top-50.
- Hospitals are public-service institutions with procurement rules; a 12-year exclusive concession needs board approval and may not be allowed for public hospitals.
- If EV adoption stays at the base path the right answer is **not to build charging-led hubs before about 2034-2036**; only the cheapest EV-ready preparation is worth doing.

## Financing and grants (not verified)
EBRD GEFF / IFC lines via CIB, NBE and others (search summaries only); no hospital-specific green loan product found; GIZ programmes not found.
