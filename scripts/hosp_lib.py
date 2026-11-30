"""Shared assumptions + models for the hospital EV-hub study. Every number in A is tagged:
 [V] verified by fetching the source on 2026-11-30, [R] reported in a cited article, [D] derived arithmetic from V/R values,
 [A] assumption (no source found) - see docs/ASSUMPTIONS.md"""
import numpy as np, pandas as pd, math
A=dict(
 fx=54.7,                       # [V] EGP/USD 54.69 on 2026-11-30 (open.er-api.com); CBE table 29 Nov 2026 via globalexchangerates.org/cb_eg = 0.0183 USD/EGP
 retail_ac=3.97, retail_dc=7.67,# [V] Infinity retail Aug 2026 (Masrawy 2026-08-07, page read), = 1.45x / 2.8x the LV supply price (Decision 101/2025 caps, as reported)
 ev_supply=2.74,                # [V] EgyptERA tariff from April 2026, low voltage "other users" 274 pt/kWh (egyptera.org/en/TarrifApril2026.aspx); that EV stations buy at this class price is from news reports of Decision 101/2025
 host_tariff=2.79,              # [V value, A category] EgyptERA April 2026 commercial, more than 1,000 kWh/month: 279 pt/kWh. That a hospital is billed on this bracket is assumed (medium-voltage "other users" pay 255 pt)
 ppa_disc=0.85,                 # [A] canopy PPA price = 85% of host marginal tariff
 gfa_per_bed=150.0, floors=4.0, # [A] GFA per bed m2 (weak check on 4 anchor hospitals); default floors 4 only where neither a GlobalBuildingAtlas height nor an Overture floor count exists
 storey_h=3.5,                  # [A] metres per storey used to turn a GlobalBuildingAtlas height into floors
 kwh_m2=135.0,                  # [A] hospital electricity use kWh/m2/yr (calibrated to Shefaa Al Orman hospital: 1.3 MWp = ~38% of use => ~20 MWh/bed/yr = 135 kWh/m2 at 150 m2/bed)
 persons_bed_out=0.88,          # [D] outpatient+ER visits per bed per day: Ain Shams 739,048/yr / 2,300 beds / 365 = 0.88 (one hospital group)
 persons_bed_vis=1.5, staff_bed=2.0, # [A] inpatient visitors and on-site staff per bed per day
 car_share_pat=0.40, occ_pat=2.2, car_share_staff=0.25, # [A] mode share, occupancy
 dwell_pat=2.0, dwell_staff=8.0,# [A] hours
 veh_total=4.5e6,               # [A] licensed vehicles Greater Cairo (Cairo 25.7% of 11.05M = 2.84M [R, CAPMAS via Scenenow] + Giza + Qalyubia assumed)
 ev_now=11100,                  # [R x A] Greater Cairo EV stock at end-2025 = 60% (assumed share) of 18,500 EVs licensed 2021-25 (Majalla). Fleet(year) = ev_now x mult[year]: 2026 = 17,760 (modelled)
 ev_skew=1.5,                   # [A] hospital visitors/staff over-index on EV ownership vs fleet average
 p_charge=0.5, kwh_session=12.0,# [A] share of EV arrivals that plug in; kWh per session
 pub_kwh_ev=2.2,                # [A] public-charging kWh/EV/day (30% of ~7 kWh/day; same as the sibling project)
 n_st0=464, st_elas=0.6,        # [V] mapped stations in Greater Cairo, 2026: 457 TomTom + 3 OSM + 4 Open Charge Map; [A] station build-out grows as fleet^0.6
 bay_m2=25.0, bays_per_bed=0.5, # [A] m2 of surface parking per bay; parking bays per estimated bed where no parking is mapped or measured
 pop_ref=622000, attract=1.0,   # [A] median 3 km population around hospitals = reference site; attractiveness multiplier of a hospital hub vs average station
 pop_total=20.9e6,              # [V] WorldPop 2020 in bbox
 capex_ac=1500, capex_dc60=18000, capex_dc90=26000, # [A] USD installed; no Egyptian price found
 capex_kwp_canopy=850, capex_kwp_roof=550,   # [A] both; published figures conflict about 4x
 capex_kwh=250,                 # [A]
 conn_fixed=8000, conn_per_m=4.0, xfmr_per_kw=60,   # [A]
 opex_chg=0.025, opex_pv=0.015, # [A] share of capex per year
 fee_pct=0.05,                  # [A] payment/OCPP fees
 disc_op=0.14, disc_host=0.10, years=12, deg=0.005,   # [A]
 host_share=0.10,               # share of operator gross margin paid to host (structure 1)
 mgmt_fee=0.15,                 # structure 3: operator fee as share of charging gross revenue
 tariff_growth=0.0,             # real-USD drift of EGP tariffs (0 = tariffs indexed to FX)
 fx_shock=1.0,                  # EGP depreciation multiplier applied to EGP revenue with tariffs unchanged
 capex_mult=1.0, demand_mult=1.0, price_mult=1.0, cover=0.5,   # cover = share of parking bays under canopy (0 = chargers only)

 # [A] fleet multiplier on the end-2025 stock (about 40% yearly sales growth), same table as cairo-solar-ev-hubs
 mult={2026:1.6,2027:2.4,2028:3.6,2029:5.2,2030:7.5,2031:9.4,2032:11.7,2033:14.6,2034:18.3,2035:22.9,2036:28.6,2037:33.0,2038:37.0,2039:40.0,2040:43.0,2041:46.0,2042:48.0,2043:50.0,2044:52.0},
)
SCEN={"low":0.5,"base":1.0,"high":2.0}  # multiplier on (mult-1) growth
def ev_fleet(year,scen="base",P=A):
    """Greater Cairo EV fleet. ev_now is the end-2025 stock (multiplier 1.0); mult[2026]=1.6 gives the modelled 2026 fleet. Same basis as cairo-solar-ev-hubs."""
    m=P["mult"][year]; m26=P["mult"][2026]; m=m26+(m-m26)*SCEN[scen]   # scenario scales growth relative to the 2026 fleet
    return P["ev_now"]*m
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
    """Estimated beds = footprint x floors / GFA per bed. Floors: GlobalBuildingAtlas area-weighted height / storey_h where a height exists
    (column gba_h_m), else the Overture floor count, else the default. Beds are an estimate in every case."""
    g=H["gba_h_m"] if "gba_h_m" in H else pd.Series(np.nan,index=H.index)
    fg=(g/P["storey_h"]).where(g>0)
    f=fg.fillna(H.floors_ovt).fillna(P["floors"]).clip(lower=2,upper=20)
    H["floors_used"]=f; H["floors_src"]=np.where(fg.notna(),"gba_height",np.where(H.floors_ovt.notna(),"overture_floors","default"))
    gfa=H.bldg_footprint_m2*f
    H["gfa_m2"]=gfa; H["beds_est"]=(gfa/P["gfa_per_bed"]).clip(20,2500)
    return H
def spaces(H,P=A):
    """Parking bays and their source. satellite: measured area / bay_m2 (column parking_sat_m2, from data/processed/parking_satellite.csv);
    osm: mapped surface parking / bay_m2 where that exceeds the per-bed rule; assumed: bays_per_bed x estimated beds."""
    mapped=np.asarray(H.parking_surface_m2,float)/P["bay_m2"]; rule=np.asarray(H.beds_est,float)*P["bays_per_bed"]
    sp=np.maximum(mapped,rule); src=np.where((mapped>=rule)&(mapped>0),"osm","assumed")
    if "parking_sat_m2" in H:
        sat=np.asarray(H.parking_sat_m2,float); ok=np.isfinite(sat)
        sp=np.where(ok,sat/P["bay_m2"],sp); src=np.where(ok,"satellite",src)
    return sp,src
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
    m=ev_fleet(year,scen,P)/ev_fleet(2026,scen,P)   # station count is the 2026 snapshot, so it grows with the fleet relative to 2026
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
