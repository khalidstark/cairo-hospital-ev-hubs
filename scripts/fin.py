"""Per-hospital financial model for the three business structures (vectorised over hospitals)."""
import numpy as np, pandas as pd
from hosp_lib import *
_h=pd.read_parquet("data/processed/pvgis_hourly_2020.parquet"); _h=_h[~((_h.t.dt.month==2)&(_h.t.dt.day==29))].iloc[:8760]
PVH=_h.P.values/1000.0; HOD=_h.t.dt.hour.values
EV_SHAPE=np.array([.01,.01,.01,.01,.01,.02,.03,.04,.05,.06,.06,.07,.07,.06,.05,.05,.05,.06,.07,.08,.07,.05,.03,.02]);EV_SHAPE/=EV_SHAPE.sum()
# hospital visitor/public blend: more daytime than night; use the same shape (sibling) [A]
PVSUM=PVH.sum()
def coincident(kwp,L):
    """annual kWh of PV (kwp array) consumed by an EV load of L kWh/day arrays, hourly min(), exact on 8760 h with PVGIS 2020 hourly (kW per kWp)."""
    kwp=np.atleast_1d(kwp).astype(float);L=np.atleast_1d(L).astype(float); out=np.zeros(len(kwp))
    shp=EV_SHAPE[HOD]
    for i in range(len(kwp)):
        out[i]=np.minimum(PVH*kwp[i],L[i]*shp).sum()
    return out
def spaces(H,P=A):
    return np.maximum(H.parking_surface_m2.values/25.0, H.beds_est.values*0.5)
def canopy_kwp(H,P=A,kwp_bay=2.2,cap=1000):
    return np.minimum(spaces(H,P)*P.get('cover',0.5)*kwp_bay,cap)
def evaluate(H,y,scen="base",P=A,design_ahead=4,horizon=None):
    """cash flows for build year y (operations start y+1). returns DataFrame with capex, npv per party & structure, payback, irr. NPVs in USD discounted to build year."""
    n=len(H); T=horizon or P["years"]
    dy=min(y+design_ahead,2040)
    dd=hub_demand(H,dy,scen,P); n_ac=np.zeros(n,int);n_dc=np.zeros(n,int)
    for i in range(n): n_ac[i],n_dc[i]=design(dd["kwh"].iloc[i],dd["sess"].iloc[i],P)
    cap_kwh=(n_ac*22*0.20+n_dc*60*0.25)*24
    kwp=canopy_kwp(H,P)
    # canopy sized to the hospital: no larger than daytime host load (never binds) - keep
    conn=P["conn_fixed"]+P["conn_per_m"]*np.minimum(H.d_substation_m.values,3000)+P["xfmr_per_kw"]*(n_ac*22+n_dc*60)*0.5
    cx_chg=capex_chargers(n_ac,n_dc,P)+conn*P["capex_mult"]
    cx_pv=kwp*P["capex_kwp_canopy"]*P["capex_mult"]
    fx=P["fx"]*P["fx_shock"]
    pr_ac,pr_dc=P["retail_ac"]*P["price_mult"],P["retail_dc"]*P["price_mult"]; rev_per_kwh=(0.65*pr_ac+0.35*pr_dc)/fx
    sup=P["ev_supply"]/fx; hostt=P["host_tariff"]/fx
    R={k:np.zeros((T+1,n)) for k in("op1","host2","op2","host3","op3","evgross","evkwh","pvkwh")}
    for t in range(1,T+1):
        Y=y+t; g=(1+P["tariff_growth"])**t
        d=hub_demand(H,min(Y,2044),scen,P); kwh_day=np.minimum(d["kwh"].values,cap_kwh)
        kwh=kwh_day*365
        pv=kwp*H.pv_kwh_kwp.values*(1-P["deg"])**t
        co=np.minimum(coincident(kwp,np.maximum(kwh_day,1e-6))*(1-P["deg"])**t,kwh)   # PV consumed by EV
        surplus=pv-co
        gross=kwh*rev_per_kwh*g
        grid_cost=(kwh-co)*sup*g
        fees=P["fee_pct"]*gross
        ev_margin=gross-grid_cost-fees
        # --- structure 1: operator owns chargers+canopy; PV to EV is free, surplus sold to host at ppa_disc*host tariff
        sol1=co*sup*g + surplus*hostt*P["ppa_disc"]*g
        gm1=gross-(kwh-co)*sup*g-fees
        op1=gm1+surplus*hostt*P["ppa_disc"]*g - P["host_share"]*gm1 - P["opex_chg"]*cx_chg - P["opex_pv"]*cx_pv
        # --- structure 2: host owns canopy, sells PV to operator (EV part) at ppa price and uses surplus itself at its tariff
        ppa=P["ppa_disc"]*hostt*g
        op2=(gross-(kwh-co)*sup*g-co*ppa-fees)*(1-0.05) - P["opex_chg"]*cx_chg   # 5% site lease
        host2=co*ppa + surplus*hostt*g + 0.05*(gross-(kwh-co)*sup*g-co*ppa-fees) - P["opex_pv"]*cx_pv
        # --- structure 3: hospital owns all; operator earns management fee on gross revenue
        fee3=P["mgmt_fee"]*gross
        host3=gross-(kwh-co)*sup*g-fees-fee3 + co*0 + surplus*hostt*g - P["opex_chg"]*cx_chg - P["opex_pv"]*cx_pv   # PV to EV valued via avoided EV grid cost
        host3=host3+co*0   # (co already avoids grid cost above)
        op3=fee3*0.85    # 15% of fee covers operator's cost to serve (OCPP/back-office/field service) [A]
        R["op1"][t]=op1;R["host2"][t]=host2;R["op2"][t]=op2;R["host3"][t]=host3;R["op3"][t]=op3;R["evgross"][t]=gross;R["evkwh"][t]=kwh;R["pvkwh"][t]=pv
    tv=0.5*np.maximum(0,1-T/25)*cx_pv     # canopy residual value [A]
    def npv(cf0,cf,r,tv_=0):
        df=(1+r)**-np.arange(0,T+1)[:,None]
        a=cf0*(-1)+0; tot=(cf*df).sum(0) + tv_*(1+r)**-T - cf0
        return tot
    res=pd.DataFrame(index=H.index)
    res["n_ac"]=n_ac;res["n_dc"]=n_dc;res["kwp"]=kwp;res["capex_chg"]=cx_chg;res["capex_pv"]=cx_pv;res["capex"]=cx_chg+cx_pv
    res["kwh_day_y5"]=R["evkwh"][min(5,T)]/365
    res["npv_s1"]=npv(cx_chg+cx_pv,R["op1"],P["disc_op"],tv)
    res["npv_s2_op"]=npv(cx_chg,R["op2"],P["disc_op"]);res["npv_s2_host"]=npv(cx_pv,R["host2"],P["disc_host"],tv)
    res["npv_s2"]=res.npv_s2_op+res.npv_s2_host
    res["npv_s3_host"]=npv(cx_chg+cx_pv,R["host3"],P["disc_host"],tv); res["npv_s3_op"]=npv(0*cx_pv,R["op3"],P["disc_op"])
    for name,cf,c0,r,tv_ in(("s1",R["op1"],cx_chg+cx_pv,P["disc_op"],tv),("s2_op",R["op2"],cx_chg,P["disc_op"],0),("s2_host",R["host2"],cx_pv,P["disc_host"],tv),("s3",R["host3"],cx_chg+cx_pv,P["disc_host"],tv)):
        cum=-c0+np.cumsum(cf[1:],0); pb=np.full(n,np.nan)
        for i in range(n):
            k=np.where(cum[:,i]>=0)[0]
            if len(k):
                k=k[0]; prev=cum[k-1,i] if k>0 else -c0[i]; pb[i]=k+(0-prev)/(cum[k,i]-prev) if cum[k,i]!=prev else k+1
        res[f"payback_{name}"]=pb
        res[f"irr_{name}"]=[irr([-c0[i]]+list(cf[1:,i])) for i in range(n)]
    res["margin_y5_s1"]=R["op1"][min(5,T)]
    res["year"]=y
    return res
