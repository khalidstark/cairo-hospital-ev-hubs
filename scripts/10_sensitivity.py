"""Sensitivity (tornado), break-even conditions, canopy-vs-roof standalone economics. Reference set = top-50 hospitals by 2030 modelled demand, build 2030."""
import sys,json; sys.path.insert(0,"scripts")
import numpy as np, pandas as pd, geopandas as gpd
from hosp_lib import *; import fin
H=pd.DataFrame(gpd.read_parquet("data/processed/hospitals_master.parquet").drop(columns="geometry")); H=H[H.candidate].reset_index(drop=True)
top=H.sort_values("kwh_2030",ascending=False).head(50).reset_index(drop=True)
def run(ov=None,scen="base",y=2030,S=top):
    P=dict(A); P.update(ov or {}); r=fin.evaluate(S,y,scen,P)
    return dict(s1=r.npv_s1.mean(),s2=r.npv_s2.mean(),s3=r.npv_s3_host.mean(),kwh=r.kwh_day_y5.median(),n1=int((r.npv_s1>0).sum()),n2=int((r.npv_s2>0).sum()),n3=int((r.npv_s3_host>0).sum()),capex=r.capex.mean(),pb1=float(np.nanmedian(r.payback_s1)),irr1=float(np.nanmedian(r.irr_s1)))
base=run(); print("base",{k:round(v) if abs(v)>5 else round(v,2) for k,v in base.items()})
T=[("EV adoption: low (half growth) / high (double)",None,None,("scen","low"),("scen","high")),
 ("Demand multiplier 0.5x / 2x",("demand_mult",0.5),("demand_mult",2.0)),
 ("Retail price 0.8x / 1.2x",("price_mult",0.8),("price_mult",1.2)),
 ("Capex +30% / -30%",("capex_mult",1.3),("capex_mult",0.7)),
 ("Operator discount rate 18% / 10%",("disc_op",0.18),("disc_op",0.10)),
 ("Hospital tariff EGP 2.2 / 3.4 per kWh",("host_tariff",2.2),("host_tariff",3.4)),
 ("EV supply tariff EGP 3.2 / 2.2",("ev_supply",3.2),("ev_supply",2.2)),
 ("Tariff drift in USD -3%/yr / +2%/yr",("tariff_growth",-0.03),("tariff_growth",0.02)),
 ("EGP shock to 70/USD, tariffs unchanged / none",("fx_shock",70/A["fx"]),("fx_shock",1.0)),
 ("Station build-out elasticity 1.0 / 0.3",("st_elas",1.0),("st_elas",0.3)),
 ("Hub attractiveness 0.5x / 2x vs avg station",("attract",0.5),("attract",2.0)),
 ("Canopy cover 0.5 -> 0 (chargers only)",("cover",0.5),("cover",0.0)),
 ("PV capex USD 850 -> 500/kWp",("capex_kwp_canopy",850),("capex_kwp_canopy",500)),
 ("Host revenue share 20% / 0%",("host_share",0.2),("host_share",0.0))]
tor=[]
for row in T:
    lab=row[0]; a,b=row[-2],row[-1]
    ra=run(dict([a]) if a[0]!="scen" else {}, scen=a[1] if a[0]=="scen" else "base"); rb=run(dict([b]) if b[0]!="scen" else {}, scen=b[1] if b[0]=="scen" else "base")
    tor.append(dict(label=lab,lo=dict(s1=ra["s1"]-base["s1"],s2=ra["s2"]-base["s2"],s3=ra["s3"]-base["s3"]),hi=dict(s1=rb["s1"]-base["s1"],s2=rb["s2"]-base["s2"],s3=rb["s3"]-base["s3"])))
    print(f"{lab:50s} S1 {ra['s1']-base['s1']:9.0f} {rb['s1']-base['s1']:9.0f}  S2 {ra['s2']-base['s2']:9.0f} {rb['s2']-base['s2']:9.0f}")
# break-even by bisection on single levers, mean NPV over top-50 = 0
def bis(param,lo,hi,key,scen="base",extra=None):
    f=lambda v:run({**(extra or {}),param:v},scen)[key]
    if f(lo)*f(hi)>0: return None
    for _ in range(25):
        m=(lo+hi)/2
        if f(lo)*f(m)<=0: hi=m
        else: lo=m
    return (lo+hi)/2
BE={}
for key,lab in(("s1","S1 operator-owned"),("s2","S2 host canopy PPA (joint)"),("s3","S3 hospital-owned")):
    be={}
    d=bis("demand_mult",1,40,key); be["demand_mult"]=d
    if d: r=run({"demand_mult":d}); be["kwh_day_per_hub_y5"]=r["kwh"]
    be["capex_mult"]=bis("capex_mult",0.05,1,key); be["price_mult"]=bis("price_mult",1,6,key)
    be["host_tariff_egp"]=bis("host_tariff",2.79,15,key); be["disc"]=None
    BE[key]=be; print(key,lab,be)
# year when break-even demand reached under base and high fleet scenarios (S2, top-50): earliest build year with mean NPV>0
yr={}
for scen in("base","high"):
    yr[scen]={y:run(scen=scen,y=y) for y in range(2026,2040) if y+12<=2044+4}
    print(scen,{y:(round(v["s1"]/1e3),round(v["s2"]/1e3)) for y,v in yr[scen].items()})
# canopy / roof PV standalone value per kWp for the hospital (closed form, own meter, tariff avoided)
yield_=1770.0; rows=[]
for capex in(300,450,550,850):
    for tar in(2.2,2.79,3.4):
        for life in(12,25):
            for r in(0.10,0.14):
                ann=yield_*tar/A["fx"]; opex=0.015*capex
                npv=sum((ann*(1-0.005)**t-opex)/(1+r)**t for t in range(1,life+1))-capex
                rows.append(dict(capex_usd_kwp=capex,tariff_egp=tar,life_y=life,disc=r,npv_usd_kwp=round(npv),simple_payback_y=round(capex/(ann-opex),1)))
json.dump(dict(base=base,tornado=tor,breakeven=BE,years=yr,pv_standalone=rows),open("web/data/sensitivity.json","w"),default=float)
print(pd.DataFrame(rows).query("disc==0.10 and life_y==25").pivot(index="capex_usd_kwp",columns="tariff_egp",values="npv_usd_kwp"))
