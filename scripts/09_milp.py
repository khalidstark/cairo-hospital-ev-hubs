"""Portfolio MILP: choose hospitals and build year (2026-2032) under capex budget, annual build limit and cannibalisation (hubs <2 km apart exclusive).
Objectives per structure: NPV (to 2026) of the capex-bearing party(ies). Also coverage objective (max EV kWh/day served in 2032). HiGHS via scipy.milp. Baselines: rank by beds / pop / demand.
Outputs data/processed/eval_base.parquet, web/data/portfolio.json, web/data/or_results.json"""
import sys,time,json; sys.path.insert(0,"scripts")
import numpy as np, pandas as pd, geopandas as gpd
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import lil_matrix
from scipy.spatial import cKDTree
from hosp_lib import *; import fin
G=gpd.read_parquet("data/processed/hospitals_master.parquet"); G=G[G.candidate].reset_index(drop=True)
H=pd.DataFrame(G.drop(columns="geometry"))
YEARS=list(range(2026,2035))
def table(P=A,scen="base"):
    ev=[]
    for y in YEARS:
        r=fin.evaluate(H,y,scen,P); r["cid"]=H.cid.values; r["i"]=np.arange(len(H))
        df={"s1":(P["disc_op"],r.npv_s1),"s2":(P["disc_op"],r.npv_s2)}
        r["v_s1"]=r.npv_s1/(1+P["disc_op"])**(y-2026)                       # to 2026
        r["v_s2"]=(r.npv_s2_op/(1+P["disc_op"])**(y-2026)+r.npv_s2_host/(1+P["disc_host"])**(y-2026))
        r["v_s3"]=r.npv_s3_host/(1+P["disc_host"])**(y-2026)
        ev.append(r)
    return pd.concat(ev,ignore_index=True)
def solve(E,obj,B,max_per_year=15,gap=0.005,tl=120,conflict=True,kwh=None):
    n=len(H); ny=len(YEARS); nv=n*ny
    idx=lambda i,k:i*ny+k
    Ei=E.set_index(["i","year"])
    capex=np.array([Ei.loc[(i,y),"capex"] for i in range(n) for y in YEARS])
    val=np.array([Ei.loc[(i,y),obj] for i in range(n) for y in YEARS]) if obj!="cov" else np.array([kwh[i] for i in range(n) for y in YEARS])*1.0
    rows=[];lo=[];hi=[]
    A_=lil_matrix((n+ny+1+ (0),nv)); r=0
    for i in range(n):
        for k in range(ny): A_[r,idx(i,k)]=1
        lo.append(0);hi.append(1);r+=1
    for k in range(ny):
        for i in range(n): A_[r,idx(i,k)]=1
        lo.append(0);hi.append(max_per_year);r+=1
    for i in range(n):
        for k in range(ny): A_[r,idx(i,k)]=capex[idx(i,k)]
    lo.append(0);hi.append(B)
    cons=[LinearConstraint(A_.tocsr(),lo,hi)]
    if conflict:
        xy=np.c_[G.geometry.to_crs(32636).x,G.geometry.to_crs(32636).y]; pairs=np.array(list(cKDTree(xy).query_pairs(2000)))
        if len(pairs):
            C=lil_matrix((len(pairs),nv))
            for p,(a,b) in enumerate(pairs):
                for k in range(ny): C[p,idx(a,k)]=1;C[p,idx(b,k)]=1
            cons.append(LinearConstraint(C.tocsr(),0,1))
    t=time.time()
    res=milp(-val,constraints=cons,integrality=np.ones(nv),bounds=Bounds(0,1),options=dict(mip_rel_gap=gap,time_limit=tl,disp=False))
    x=np.round(res.x).astype(int) if res.x is not None else np.zeros(nv,int)
    sel=[(i,YEARS[k]) for i in range(n) for k in range(ny) if x[idx(i,k)]]
    return dict(sel=sel,obj=float(val@x),capex=float(capex@x),gap=getattr(res,"mip_gap",None),status=res.status,sec=time.time()-t,bound=-res.mip_dual_bound if hasattr(res,"mip_dual_bound") and res.mip_dual_bound is not None else None)
def greedy(E,order,obj,B,year,max_per_year=15):
    Ei=E.set_index(["i","year"]); spent=0;sel=[]; xy=np.c_[G.geometry.to_crs(32636).x,G.geometry.to_crs(32636).y]
    for i in order:
        c=Ei.loc[(i,year),"capex"]
        if spent+c>B: continue
        if any(np.hypot(*(xy[i]-xy[j]))<2000 for j,_ in sel): continue
        if len(sel)>=max_per_year*3: break
        sel.append((i,year)); spent+=c
    return dict(sel=sel,obj=float(sum(Ei.loc[(i,year),obj] for i,_ in sel)),capex=spent)
CASES={  # name: (param overrides, EV scenario)
 "base":(dict(),"base"),
 "upside":(dict(st_elas=0.3),"high"),                                   # fast EV adoption AND slow station build-out
 "upside_cheap":(dict(st_elas=0.3,capex_mult=0.7),"high"),              # + capex -30%
 "chargers_only_base":(dict(cover=0.0),"base"),
 "chargers_only_upside_cheap":(dict(cover=0.0,st_elas=0.3,capex_mult=0.7),"high"),
}
if __name__=="__main__":
    out={}
    for cname,(ov,scen) in CASES.items():
        P=dict(A);P.update(ov); E=table(P,scen); E.to_parquet(f"data/processed/eval_{cname}.parquet")
        kwh=hub_demand(H,2032,scen,P)["kwh"].values; Ei=E.set_index(["i","year"]); out[cname]={"budgets":{},"baselines":{}}
        for obj in("v_s1","v_s2","v_s3"):
            for B in(2e6,4e6,8e6,16e6):
                r=solve(E,obj,B,tl=60)
                sel=[(int(H.cid[i]),y) for i,y in r["sel"]]
                out[cname]["budgets"][f"{obj}|{int(B/1e6)}"]=dict(n=len(sel),npv=r["obj"],capex=r["capex"],gap=r["gap"],sec=round(r["sec"],1),sel=sel)
                print(cname,obj,B/1e6,len(sel),round(r["obj"]/1e6,2),round(r["capex"]/1e6,2),"gap",None if r["gap"] is None else round(r["gap"],4),flush=True)
            for bn,order in(("by_beds",np.argsort(-H.beds_est.values)),("by_pop",np.argsort(-H.pop_3km.values)),("by_demand_2030",np.argsort(-H.kwh_2030.values)),("random",np.random.default_rng(1).permutation(len(H)))):
                best=max((greedy(E,order,obj,8e6,y) for y in YEARS),key=lambda d:d["obj"])
                out[cname]["baselines"][f"{obj}|{bn}"]=dict(npv=best["obj"],capex=best["capex"],n=len(best["sel"]))
        for B in(4e6,8e6):
            r=solve(E,"cov",B,kwh=kwh,tl=60); npv1=sum(Ei.loc[(i,y),"v_s1"] for i,y in r["sel"]); npv2=sum(Ei.loc[(i,y),"v_s2"] for i,y in r["sel"])
            out[cname]["budgets"][f"cov|{int(B/1e6)}"]=dict(n=len(r["sel"]),kwh=r["obj"],npv_s1=float(npv1),npv_s2=float(npv2),capex=r["capex"],gap=r["gap"],sel=[(int(H.cid[i]),y) for i,y in r["sel"]])
            print(cname,"cov",B/1e6,len(r["sel"]),round(r["obj"]),round(npv1/1e6,2))
    json.dump(out,open("data/processed/milp_results.json","w"),default=float)
