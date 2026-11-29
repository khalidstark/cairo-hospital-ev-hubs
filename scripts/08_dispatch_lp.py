"""Hourly dispatch LP (HiGHS) for canopy PV + battery + EV load + host load on 12 representative days (one per month), cyclic daily SOC.
Tariffs: (a) flat EV supply 2.74 EGP/kWh [V-derived]; (b) host meter: commercial block tariff - a hospital's monthly use is far above the top bracket so its marginal price is flat (2.79); not separately simulated; (c) ILLUSTRATIVE ToU (Egypt has none for this class - sensitivity only).
Archetypes by estimated beds. Output web/data/battery_lp.json"""
import sys; sys.path.insert(0,"scripts"); import json, numpy as np, pandas as pd
from scipy.optimize import linprog
from hosp_lib import *; import fin
H=pd.read_parquet("data/processed/hospitals_master.parquet"); H=H[H.candidate]
pv=fin.PVH.reshape(-1)[:8760]; dates=pd.date_range("2021-01-01",periods=8760,freq="h")
days=[]  # pick the median-irradiance day of each month
for m in range(1,13):
    idx=np.where(dates.month==m)[0]; e=pv[idx].reshape(-1,24).sum(1); k=np.argsort(e)[len(e)//2]; days.append(idx[0]+k*24)
w=np.array([pd.Period(f"2021-{m:02d}").days_in_month for m in range(1,13)])
def solve(kwp,batt,L_ev,host_kw,tariff,block=None):
    """minimise annual grid cost (EGP). decision per day d,h: g_ev, g_host (grid imports), pv_ev, pv_host, ch, dis, soc."""
    nd=12;n=nd*24; nv=8; N=n*nv
    ix=lambda d,h,v:(d*24+h)*nv+v
    c=np.zeros(N); A_eq=[];b_eq=[];A_ub=[];b_ub=[]; bounds=[]
    for d in range(nd):
        for h in range(24):
            pr=tariff[h]; c[ix(d,h,0)]=w[d]*pr; c[ix(d,h,1)]=w[d]*pr*(1 if block is None else block)
            for v in range(nv): bounds.append((0,None))
            bounds[ix(d,h,5)]=(0,batt/2.0); bounds[ix(d,h,7)]=(0,batt/2.0); bounds[ix(d,h,4)]=(0,batt/2.0); bounds[ix(d,h,6)]=(0,batt)
    for d,di in enumerate(days):
        for h in range(24):
            p=pv[di+h]*kwp; ev=L_ev*fin.EV_SHAPE[h]
            r=np.zeros(N); r[ix(d,h,0)]=1;r[ix(d,h,2)]=1;r[ix(d,h,5)]=0.98;A_eq.append(r);b_eq.append(ev)           # EV: g_ev + pv_ev + dis*eta = ev
            r=np.zeros(N); r[ix(d,h,1)]=1;r[ix(d,h,3)]=1;r[ix(d,h,7)]=0.98;A_eq.append(r);b_eq.append(host_kw)                          # host balance (battery serves EV only)
            r=np.zeros(N); r[ix(d,h,2)]=1;r[ix(d,h,3)]=1;r[ix(d,h,4)]=1;A_ub.append(r);b_ub.append(p)                 # pv split <= pv
            r=np.zeros(N); r[ix(d,h,6)]=1; r[ix(d,h,4)]=-0.92; r[ix(d,h,5)]=1; r[ix(d,h,7)]=1
            if h>0: r[ix(d,h-1,6)]=-1
            else: r[ix(d,23,6)]=-1                                                                                   # cyclic SOC
            r[ix(d,h,6)]=1; r2=r.copy(); A_eq.append(r2); b_eq.append(0)
    res=linprog(c,A_ub=np.array(A_ub),b_ub=b_ub,A_eq=np.array(A_eq),b_eq=b_eq,bounds=bounds,method="highs")
    return res.fun if res.status==0 else np.nan
out=[]
tou=np.array([0.6]*6+[1.0]*12+[1.6]*4+[1.0]*2)*A["ev_supply"]; flat=np.full(24,A["ev_supply"])
for beds in(200,400,1000):
    kwp=float(fin.canopy_kwp(pd.DataFrame(dict(beds_est=[beds],parking_surface_m2=[0.0])))[0]); L=hub_demand(H.iloc[:1].assign(beds_est=beds,pop_3km=H.pop_3km.median(),ev_chargers_3km=H.ev_chargers_3km.median()),2032)["kwh"].iloc[0]
    host_kw=beds*150*A["kwh_m2"]/8760
    for tn,tar in(("flat EV supply 2.74",flat),("illustrative ToU 0.6/1.0/1.6x",tou)):
        base=None
        for batt in(0,100,250,500):
            cost=solve(kwp,batt,L,host_kw,tar)
            if batt==0: base=cost
            sav=(base-cost)/A["fx"]; cap=batt*A["capex_kwh"]
            out.append(dict(beds=beds,kwp=round(kwp),ev_kwh_day_2032=round(L),tariff=tn,batt_kwh=batt,annual_cost_usd=round(cost/A["fx"]),saving_usd=round(sav),capex_usd=cap,payback_y=round(cap/sav,1) if sav>1 else None))
df=pd.DataFrame(out); print(df.to_string()); json.dump(out,open("web/data/battery_lp.json","w"))
