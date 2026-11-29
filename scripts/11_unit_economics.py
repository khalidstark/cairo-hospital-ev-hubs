"""Standard-hub unit economics: break-even kWh/day (steady state), with and without canopy. -> web/data/unit_economics.json"""
import sys,json; sys.path.insert(0,"scripts")
import numpy as np
from hosp_lib import *
P=A; fx=P["fx"]
def hub(kwh_day,canopy_kwp=0,n_ac=4,n_dc=2,ramp=False,disc=0.14,T=12,share_dc=0.35,price_mult=1,capex_mult=1):
    capex=(n_ac*P["capex_ac"]+n_dc*P["capex_dc60"])*capex_mult+(P["conn_fixed"]+P["xfmr_per_kw"]*(n_ac*22+n_dc*60)*0.5)*capex_mult+canopy_kwp*P["capex_kwp_canopy"]*capex_mult
    rev=(1-share_dc)*P["retail_ac"]+share_dc*P["retail_dc"]; rev*=price_mult
    pv_day=canopy_kwp*1770/365; pv_ev=min(pv_day*0.45,kwh_day)   # ~45% of canopy output coincident with EV load [A]
    m=kwh_day*(rev-P["ev_supply"]*(1-pv_ev/kwh_day))/fx*365 - P["fee_pct"]*kwh_day*rev/fx*365
    m=m*(1-P["host_share"]) + (pv_day-pv_ev)*365*P["host_tariff"]*P["ppa_disc"]/fx - P["opex_chg"]*(capex-canopy_kwp*P["capex_kwp_canopy"]*capex_mult) - P["opex_pv"]*canopy_kwp*P["capex_kwp_canopy"]*capex_mult
    npv=-capex+sum(m/(1+disc)**t for t in range(1,T+1))
    return capex,m,npv,(capex/m if m>0 else np.nan)
out={"rows":[],"breakeven":{}}
for k in(50,100,200,400,600,800,1000,1500,2000):
    r={"kwh_day":k}
    for nm,kw in(("chargers_only",0),("with_canopy_100kwp",100)):
        c,m,n,pb=hub(k,kw); r[nm]=dict(capex=round(c),margin_y=round(m),npv=round(n),payback=None if np.isnan(pb) else round(pb,1))
    out["rows"].append(r)
for nm,kw in(("chargers_only",0),("with_canopy_100kwp",100),("with_canopy_100kwp_capex500",100)):
    for lab,disc in(("op14",0.14),("host10",0.10)):
        lo,hi=1,20000
        f=lambda k:hub(k,kw,disc=disc,capex_mult=1 if "capex500" not in nm else 0.6)[2]
        for _ in range(60):
            mid=(lo+hi)/2
            if f(mid)>0: hi=mid
            else: lo=mid
        out["breakeven"][f"{nm}|{lab}"]=round(hi)
        # 8-yr simple payback
        lo,hi=1,20000
        g=lambda k:hub(k,kw,capex_mult=1 if "capex500" not in nm else 0.6)
        for _ in range(60):
            mid=(lo+hi)/2; c,m,n,pb=g(mid)
            if m>0 and pb<=8: hi=mid
            else: lo=mid
        out["breakeven"][f"{nm}|payback8"]=round(hi)
print(json.dumps(out["breakeven"],indent=1)); 
for r in out["rows"]: print(r)
# DC utilisation equivalent
print("2 DC 60 kW + 4 AC: nameplate kWh/day",2*60*24+4*22*24)
json.dump(out,open("web/data/unit_economics.json","w"))
