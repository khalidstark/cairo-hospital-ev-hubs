"""Shared assumptions + models for the hospital EV-hub study. Every number in A is tagged:
 [V] verified in a cited source, [S] derived from sibling project cairo-solar-ev-hubs, [A] assumption (no source found) - see docs/ASSUMPTIONS.md"""
import numpy as np, pandas as pd, math
A=dict(
 fx=53.8,                       # [S] EGP/USD, NBE 15 Nov 2026 (arabfinance.com)
 retail_ac=3.97, retail_dc=7.67,# [V] Infinity retail Aug 2026 (Masrawy 2026-08-07), at the Decision-101 caps (1.45x / 2.8x supply price)
 ev_supply=2.74,                # [V-derived] 3.97/1.45 = 7.67/2.8 = 2.74 EGP/kWh implied LV EV supply tariff (both ratios agree)
 host_tariff=2.79,              # [unverified snippet] top commercial bracket 279 piasters (Egypt Independent) after ~+20% Apr 2026
 ppa_disc=0.85,                 # [A] canopy PPA price = 85% of host marginal tariff
 gfa_per_bed=150.0, floors=4.0, # [A] GFA per bed m2, calibrated so median est/reported = 1.0 on 4 anchor hospitals; default floors 4 (Overture gives floors for <1% of buildings)
 kwh_m2=135.0,                  # [A] hospital electricity use kWh/m2/yr (calibrated to Shefaa Al Orman hospital: 1.3 MWp = ~38% of use => ~20 MWh/bed/yr = 135 kWh/m2 at 150 m2/bed)
 persons_bed_out=1.0,           # [V-ratio] outpatient+ER visits per bed per day: Ain Shams 739,048/yr / 2,300 beds / 365 = 0.88
 persons_bed_vis=1.5, staff_bed=2.0, # [A] inpatient visitors and on-site staff per bed per day
 car_share_pat=0.40, occ_pat=2.2, car_share_staff=0.25, # [A] mode share, occupancy
 dwell_pat=2.0, dwell_staff=8.0,# [A] hours
 veh_total=4.5e6,               # [A] licensed vehicles Greater Cairo (Cairo 25.7% of 11.05M = 2.84M [V, CAPMAS] + Giza + Qalyubia assumed)
 ev_now=11100,                  # [S] 60% of 18,500 EVs licensed 2021-25 [V Majalla]
 ev_skew=1.5,                   # [A] hospital visitors/staff over-index on EV ownership vs fleet average
 p_charge=0.5, kwh_session=12.0,# [A] share of EV arrivals that plug in; kWh per session
 pub_kwh_ev=2.2,                # [S] public-charging kWh/EV/day
 n_st0=457, st_elas=0.6,        # [S/V] mapped stations in Greater Cairo (TomTom+OSM); [A] station build-out grows as fleet^0.6
 pop_ref=622000, attract=1.0,   # [A] median 3 km population around hospitals = reference site; attractiveness multiplier of a hospital hub vs average station
 pop_total=20.9e6,              # [V] WorldPop 2020 in bbox
 capex_ac=1500, capex_dc60=18000, capex_dc90=26000, # [S/A] USD installed
 capex_kwp_canopy=850, capex_kwp_roof=550,   # [S] canopy 850; roof [A]
 capex_kwh=250,                 # [S]
 conn_fixed=8000, conn_per_m=4.0, xfmr_per_kw=60,
 opex_chg=0.025, opex_pv=0.015, # share of capex per year
 fee_pct=0.05,                  # payment/OCPP fees
 disc_op=0.14, disc_host=0.10, years=12, deg=0.005,
 host_share=0.10,               # share of operator gross margin paid to host (structure 1)
 mgmt_fee=0.15,                 # structure 3: operator fee as share of charging gross revenue
 tariff_growth=0.0,             # real-USD drift of EGP tariffs (0 = tariffs indexed to FX)
 fx_shock=1.0,                  # EGP depreciation multiplier applied to EGP revenue with tariffs unchanged
 capex_mult=1.0, demand_mult=1.0, price_mult=1.0, cover=0.5,   # cover = share of parking bays under canopy (0 = chargers only)

 mult={2026:1.6,2027:2.4,2028:3.6,2029:5.2,2030:7.5,2031:9.4,2032:11.7,2033:14.6,2034:18.3,2035:22.9,2036:28.6,2037:33.0,2038:37.0,2039:40.0,2040:43.0,2041:46.0,2042:48.0,2043:50.0,2044:52.0},
)
SCEN={"low":0.5,"base":1.0,"high":2.0}  # multiplier on (mult-1) growth
def ev_fleet(year,scen="base",P=A):
    m=P["mult"][year]; m26=P["mult"][2026]; m=m26+(m-m26)*SCEN[scen]   # scenario scales growth relative to the 2026 fleet
    return P["ev_now"]/P["mult"][2026]*m
def ev_share(year,scen="base",P=A):
    return min(ev_fleet(year,scen,P)/ (P["veh_total"]*(1+0.04*(year-2026))),0.30)   # fleet grows 4%/yr [A]
def erlang_c(c,a):
    """P(wait) for M/M/c, offered load a erlangs"""
    if a>=c: return 1.0
    s=sum(a**k/math.factorial(k) for k in range(c)); t=a**c/math.factorial(c)*c/(c-a)
    return t/(s+t)
def servers_needed(a,pw=0.2,cmax=40):
    for c in range(1,cmax):
        if erlang_c(c,a)<=pw: return c
    return cmax
def size_beds(H,P=A):
    f=H.floors_ovt.fillna(P["floors"]).clip(lower=2)
    gfa=H.bldg_footprint_m2*f
    H["gfa_m2"]=gfa; H["beds_est"]=(gfa/P["gfa_per_bed"]).clip(20,2500)
    return H
def visits(H,P=A):
    b=H.beds_est
    pat=b*(P["persons_bed_out"]+P["persons_bed_vis"])/P["occ_pat"]*P["car_share_pat"]
    staff=b*P["staff_bed"]*P["car_share_staff"]
    return pat,staff
def hub_demand(H,year,scen="base",P=A):
    """returns dict of arrays: sessions/day (visitors), kWh/day visitors, kWh/day public capture, EVs/day"""
    pat,staff=visits(H,P); veh=pat+staff
    sh=ev_share(year,scen,P)*P["ev_skew"]*P["demand_mult"]
    evs=veh*sh; sess=evs*P["p_charge"]; kwh_vis=sess*P["kwh_session"]
    m=ev_fleet(year,scen,P)/P["ev_now"]
    D_total=ev_fleet(year,scen,P)*P["pub_kwh_ev"]
    S_Y=P["n_st0"]*max(1.0,m)**P["st_elas"]
    f=np.clip(H.pop_3km/P["pop_ref"],0.2,2.5)
    comp=np.clip(9.0/(H.ev_chargers_3km+1),0.6,1.6)
    kwh_pub=D_total/S_Y*f*comp*P["attract"]*P["demand_mult"]
    return dict(evs=evs,sess=sess,kwh_vis=kwh_vis,kwh_pub=kwh_pub,kwh=kwh_vis+kwh_pub)
def design(kwh_day,sess_day,P=A):
    """charger design for a design-year demand. AC for dwell-time energy, DC for public. returns n_ac,n_dc, kw_dc, capex_chargers"""
    # DC takes 35% of energy (public/ride-hail), 30 kWh/session, 40 min; AC 65%, 12 kWh, 2 h occupancy
    e_dc=0.35*kwh_day; e_ac=0.65*kwh_day
    a_dc=(e_dc/30.0)*0.08*(40/60); a_ac=(e_ac/P["kwh_session"])*0.12*2.0   # peak-hour shares 8% / 12%
    n_dc=0 if e_dc<15 else max(1,servers_needed(a_dc)); n_ac=max(2,servers_needed(a_ac))
    return int(n_ac),int(n_dc)
def capex_chargers(n_ac,n_dc,P=A):
    return (n_ac*P["capex_ac"]+n_dc*P["capex_dc60"])*P["capex_mult"]
def irr(cf):
    f=lambda r:sum(c/(1+r)**i for i,c in enumerate(cf))
    lo,hi=-0.95,10.0
    if f(lo)*f(hi)>0: return np.nan
    for _ in range(100):
        m=(lo+hi)/2
        if f(lo)*f(m)<=0: hi=m
        else: lo=m
    return (lo+hi)/2
