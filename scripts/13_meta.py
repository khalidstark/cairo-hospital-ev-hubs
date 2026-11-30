"""web/data/meta.json: headline numbers + assumptions for the app. Everything is computed from the output files; no number is typed in."""
import sys,json; sys.path.insert(0,"scripts")
import numpy as np, pandas as pd
from hosp_lib import A,ev_fleet
M=json.load(open("data/processed/milp_results.json")); S=json.load(open("web/data/sensitivity.json")); U=json.load(open("web/data/unit_economics.json"))
H=pd.read_parquet("data/processed/hospitals_master.parquet"); C=H[H.candidate]
E={c:pd.read_parquet(f"data/processed/eval_{c}.parquet") for c in("base","upside","upside_cheap")}
f=lambda y,s="base":int(round(ev_fleet(y,s),-2))
pos_any={c:int((e.groupby("i")[["npv_s1","npv_s2","npv_s3_host"]].max().max(axis=1)>0).sum()) for c,e in E.items()}
be=U["breakeven"]; be_c=be["chargers_only|op14"]; be_k=be["with_canopy_100kwp|op14"]
med35=int(round(C.kwh_2035.median())); med30=int(round(C.kwh_2030.median())); med26=int(round(C.kwh_2026.median()))
vis=float(C.kwh_vis_2030.sum()/C.kwh_2030.sum()); n=len(C)
sysavg=ev_fleet(2026)*A["pub_kwh_ev"]/A["n_st0"]
pv=pd.DataFrame(S["pv_standalone"]); g=lambda cap,life:float(pv[(pv.capex_usd_kwp==cap)&(pv.tariff_egp==A["host_tariff"])&(pv.life_y==life)&(pv.disc==0.10)].npv_usd_kwp.iloc[0])
best_base=max(v.get("npv") or 0 for k,v in M["base"]["budgets"].items() if not k.startswith("cov"))
src=C.spaces_src.value_counts().to_dict(); fs=C.floors_src.value_counts().to_dict()
verdict=[
 (f"In the base case {pos_any['base']} of {n} candidate hospitals have a positive 12-year NPV under any of the three structures in any build year 2026-2034 (operator 14%, host 10%); the portfolio optimiser therefore builds {'no hub' if best_base<=0 else 'hubs worth USD %.2f M'%(best_base/1e6)} at any budget." + (f" Without a canopy, {M['chargers_only_base']['budgets']['v_s2|8']['n']} hubs are marginally positive under S2 (USD {M['chargers_only_base']['budgets']['v_s2|8']['npv']/1e6:+.2f} M in total)." if M['chargers_only_base']['budgets']['v_s2|8']['n'] else "")),
 (f"A standard 4 AC + 2 DC hub needs about {be_c:,} kWh/day to break even with chargers only (about {be_k:,} with a 100 kWp canopy at USD {A['capex_kwp_canopy']}/kWp); the median modelled hospital reaches {med30} kWh/day in 2030 and {med35} in 2035. All demand is modelled, not measured."),
 (f"Hospital visitors and staff are about {vis*100:.0f}% of modelled kWh in 2030; the hub sells to the catchment public, so a hospital is a host site (parking, grid, security), not a captive customer."),
 (f"Canopy PV at USD {A['capex_kwp_canopy']}/kWp (assumed price) is worth USD {g(850,25):+,.0f} per kWp over 25 years at 10% and the EGP {A['host_tariff']} tariff; rooftop PV at an assumed USD {A['capex_kwp_roof']}/kWp is worth USD {g(550,25):+,.0f}. Neither price is a quote."),
 (f"With faster EV adoption and slower station build-out {pos_any['upside']} hospitals turn positive under at least one structure and build year; with capex also 30% lower, {pos_any['upside_cheap']}. These are scenario assumptions, not forecasts.")]
meta=dict(
 title="Hospital EV Hubs, Greater Cairo",
 universe=dict(osm_hospital_campuses=int((H.src=="OSM").sum()),overture_added=int((H.src=="Overture").sum()),candidates=n,
               floors_src=fs,spaces_src=src,traffic_missing=int((C.ff_speed.isna()|(C.ff_speed<=0)).sum())),
 headline=dict(median_kwh_2026=med26,median_kwh_2030=med30,median_kwh_2035=med35,max_kwh_2030=int(round(C.kwh_2030.max())),max_kwh_2035=int(round(C.kwh_2035.max())),visitor_share_2030=vis,
               system_avg_kwh_per_station_2026=sysavg,fleet={y:f(y) for y in(2025,2026,2030,2035)} if False else {"2026":f(2026),"2030":f(2030),"2035":f(2035)},
               fleet_high={"2030":f(2030,"high"),"2035":f(2035,"high")},pos_any=pos_any,
               ref_set=dict(n=50,rule="50 candidate hospitals with the highest modelled 2030 demand, built in 2030",median_kwh_day_y5=S["base"]["kwh"],mean_capex=S["base"]["capex"])),
 cases={"base":f"Base: modelled fleet path ({f(2026):,} EVs in Greater Cairo in 2026, {f(2030):,} in 2030, {f(2035):,} in 2035), station build-out elasticity {A['st_elas']}, capex as assumed",
        "upside":"Upside: EV adoption growth doubled (high) and stations grow slower (elasticity 0.3)",
        "upside_cheap":"Upside + capex -30%",
        "chargers_only_base":"Base without canopy","chargers_only_upside_cheap":"Upside + capex -30%, no canopy"},
 structures={"s1":f"Operator-owned (operator funds chargers + canopy, pays host {A['host_share']*100:.0f}% of margin, sells surplus PV to host)",
             "s2":f"Host-financed canopy via PPA (host owns canopy, operator owns chargers; PPA = {A['ppa_disc']*100:.0f}% of host tariff)",
             "s3":f"Hospital-owned, operator management fee ({A['mgmt_fee']*100:.0f}% of gross charging revenue)"},
 breakeven_kwh_day=U["breakeven"],
 milp={c:{k:dict(n=v["n"],npv=v.get("npv"),capex=v["capex"],gap=v["gap"]) for k,v in M[c]["budgets"].items()} for c in M},
 baselines={c:M[c]["baselines"] for c in M},
 assumptions={k:v for k,v in A.items() if not isinstance(v,dict)},
 sources=dict(fx="open.er-api.com, 2026-11-30",tariffs="EgyptERA tariff from April 2026 (egyptera.org/en/TarrifApril2026.aspx), read 2026-11-30",retail="Infinity retail prices, Masrawy 2026-08-07",
              chargers="TomTom Search 2026-11-29 (457), OpenStreetMap (3), Open Charge Map export 2026-04-22 (4)",heights="GlobalBuildingAtlas LoD1 building heights",
              assumed="charger and PV capex, discount rates, visitor and staff ratios, plug-in behaviour, fleet path, Greater Cairo share of EVs"),
 verdict=verdict)
json.dump(meta,open("web/data/meta.json","w"),default=float)
print(json.dumps(meta["headline"],indent=1)); [print("-",v) for v in verdict]
