"""Hospital master table with bed estimates, vehicle visits, dwell, EV demand by year, ranking. -> data/processed/hospitals_master.parquet/csv"""
import sys; sys.path.insert(0,"scripts")
import geopandas as gpd, pandas as pd, numpy as np, re
from hosp_lib import *
H=gpd.read_parquet("data/processed/hospitals_geo.parquet")
H=size_beds(H)
pat,staff=visits(H); H["veh_day"]=pat+staff; H["veh_day_pat"]=pat; H["veh_day_staff"]=staff
H["dwell_h"]=(pat*A["dwell_pat"]+staff*A["dwell_staff"])/(pat+staff)
for y in (2026,2030,2035):
    d=hub_demand(H,y); H[f"ev_visits_{y}"]=d["evs"]; H[f"kwh_vis_{y}"]=d["kwh_vis"]; H[f"kwh_pub_{y}"]=d["kwh_pub"]; H[f"kwh_{y}"]=d["kwh"]
H["host_load_kw"]=H.gfa_m2*A["kwh_m2"]/8760
H["private_hint"]=H.name.fillna("").str.contains("private|international|specialized|Dar |Cleopatra|Saudi|Anglo|Hayat|Alfa",case=False)
# TomTom
import json,os
C=json.load(open("data/raw/tomtom/hosp_cache.json")) if os.path.exists("data/raw/tomtom/hosp_cache.json") else {}
f=lambda c,k,sub=None:(C.get(str(c),{}).get(k) if sub is None else (C.get(str(c),{}).get(k) or {}).get(sub))
H["frc"]=[f(c,"flow","frc") for c in H.cid]; H["ff_speed"]=[f(c,"flow","freeFlowSpeed") for c in H.cid]; H["cur_speed"]=[f(c,"flow","currentSpeed") for c in H.cid]
H["tt_ev_2km"]=[len(C[str(c)]["ev"]) if str(c) in C and isinstance(C[str(c)].get("ev"),list) else np.nan for c in H.cid]
H["tt_parking_300m"]=[len(C[str(c)]["park"]) if str(c) in C and isinstance(C[str(c)].get("park"),list) else np.nan for c in H.cid]
H["spaces_est"]=np.maximum(H.parking_surface_m2/25.0,H.beds_est*0.5).round()
H["candidate"]=H.beds_est>=100
# calibration against anchors: name patterns -> reported beds (see docs/research/web_research.md); weak, order-of-magnitude only
anch=[("Dar Al Fouad",138,"IFC 2005-07 (outdated)"),("Saudi German",300,"vaidam (unverified)"),("Al-Azhar University Specialized",None,""),("As-Salam International|Salam Hospital;As-Salam",300,"blog (unverified)"),("Cleopatra Hospital$",200,"blog (unverified)")]
rows=[]
for pat_,b,src in anch:
    if b is None: continue
    m=H[H.name.fillna("").str.contains(pat_,regex=True)&~H.name.fillna("").str.contains("Careers")]
    for _,r in m.iterrows(): rows.append(dict(name=r["name"],reported=b,est=round(r.beds_est),footprint_m2=round(r.bldg_footprint_m2),src=src))
cal=pd.DataFrame(rows); cal.to_csv("data/processed/bed_calibration.csv",index=False); print(cal.to_string())
if len(cal): print("median est/reported",(cal.est/cal.reported).median().round(2))
H.to_parquet("data/processed/hospitals_master.parquet"); H.drop(columns="geometry").to_csv("data/processed/hospitals_master.csv",index=False)
print(len(H),H.candidate.sum()); print(H[H.candidate][["beds_est","veh_day","dwell_h","kwh_2026","kwh_2030","kwh_2035","kwh_pub_2030","kwh_vis_2030"]].describe().round(1).to_string())
