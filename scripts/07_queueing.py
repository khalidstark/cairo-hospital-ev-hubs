"""M/M/c (Erlang C) charger-count sizing. Output web/data/queue_table.json + per-hospital design in hospitals_master."""
import sys; sys.path.insert(0,"scripts"); import json, numpy as np, pandas as pd, math
from hosp_lib import *
# generic table: c servers vs offered load -> P(wait), mean wait (min) for service time s
tab=[]
for kind,s_min in(("AC 22 kW, 2 h stay",120),("DC 60 kW, 40 min",40)):
    for c in(1,2,3,4,6,8):
        for util in(.1,.2,.3,.4,.5,.6,.7,.8,.9):
            a=c*util; pw=erlang_c(c,a); wq=pw*s_min/(c-a)
            tab.append(dict(kind=kind,c=c,util=util,p_wait=round(pw,4),mean_wait_min=round(wq,1)))
json.dump(tab,open("web/data/queue_table.json","w"))
t=pd.DataFrame(tab); 
for kind in t.kind.unique():
    k=t[(t.kind==kind)&(t.p_wait<=0.2)].groupby("c").util.max(); print(kind,"max utilisation with P(wait)<=20%:",k.to_dict())
# per hospital designs for 2030 and 2035 base demand
H=pd.read_parquet("data/processed/hospitals_master.parquet"); H=H[H.candidate].copy()
for y in(2030,2035):
    d=hub_demand(H,y); des=[design(k,s) for k,s in zip(d["kwh"],d["sess"])]
    H[f"n_ac_{y}"]=[x[0] for x in des];H[f"n_dc_{y}"]=[x[1] for x in des]
    cap=(H[f"n_ac_{y}"]*22*0.2+H[f"n_dc_{y}"]*60*0.25)*24
    H[f"util_{y}"]=np.minimum(d["kwh"]/(H[f"n_ac_{y}"]*22*24+H[f"n_dc_{y}"]*60*24),1)
print(H[["n_ac_2030","n_dc_2030","util_2030","n_ac_2035","n_dc_2035","util_2035"]].describe().round(2).to_string())
H[["cid","n_ac_2030","n_dc_2030","util_2030","n_ac_2035","n_dc_2035","util_2035"]].to_csv("data/processed/queue_designs.csv",index=False)
