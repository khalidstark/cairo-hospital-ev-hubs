"""Export everything the web app needs to web/data/ (all small). Re-run after TomTom pass finishes (scripts/05) and 06_demand."""
import sys,json; sys.path.insert(0,"scripts")
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import mapping
from hosp_lib import *; import fin
G=gpd.read_parquet("data/processed/hospitals_master.parquet"); G=G[G.candidate].reset_index(drop=True)
Q=pd.read_csv("data/processed/queue_designs.csv").set_index("cid")
M=json.load(open("data/processed/milp_results.json"))
ev={c:pd.read_parquet(f"data/processed/eval_{c}.parquet") for c in("base","upside","upside_cheap")}
feats=[]
r2=lambda x,n=0:None if x is None or (isinstance(x,float) and np.isnan(x)) else round(float(x),n)
for i,r in G.iterrows():
    fin_={}
    for c,E in ev.items():
        e30=E[(E.i==i)&(E.year==2030)].iloc[0]
        d=dict(capex=r2(e30.capex),capex_chg=r2(e30.capex_chg),capex_pv=r2(e30.capex_pv),kwp=r2(e30.kwp),n_ac=int(e30.n_ac),n_dc=int(e30.n_dc),kwh_y5=r2(e30.kwh_day_y5))
        for s,col in(("s1","s1"),("s2","s2_op"),("s3","s3")):
            d[s]=dict(npv=r2(e30[f"npv_{'s3_host' if s=='s3' else s}"]),payback=r2(e30[f"payback_{col}"],1),irr=r2(e30[f"irr_{col}"],3))
        d["s2h"]=dict(npv=r2(e30.npv_s2_host),payback=r2(e30.payback_s2_host,1),irr=r2(e30.irr_s2_host,3))
        d["s2"]["npv"]=r2(e30.npv_s2)   # joint
        Ei=E[E.i==i].sort_values("year"); ok=Ei[Ei.npv_s2>0]
        d["first_viable_year_s2"]=int(ok.year.iloc[0]) if len(ok) else None
        fin_[c]=d
    q=Q.loc[r.cid]
    feats.append(dict(type="Feature",geometry=mapping(r.geometry),properties=dict(
        cid=int(r.cid),name=r["name"],name_ar=r["name_ar"],src=r["src"],osm_ids=r["osm_ids"],beds_est=r2(r.beds_est),veh_day=r2(r.veh_day),veh_day_pat=r2(r.veh_day_pat),veh_day_staff=r2(r.veh_day_staff),dwell_h=r2(r.dwell_h,1),
        kwh_2026=r2(r.kwh_2026),kwh_2030=r2(r.kwh_2030),kwh_2035=r2(r.kwh_2035),kwh_vis_2030=r2(r.kwh_vis_2030),kwh_pub_2030=r2(r.kwh_pub_2030),
        ev_visits_2030=r2(r.ev_visits_2030,1),ev_visits_2035=r2(r.ev_visits_2035,1),
        footprint_m2=r2(r.bldg_footprint_m2),site_poly_m2=r2(r.site_poly_m2),spaces_est=r2(r.spaces_est),spaces_src=r.spaces_src,parking_osm_m2=r2(r.parking_surface_m2),parking_sat_m2=r2(r.get("parking_sat_m2")),
        floors=r2(r.floors_used,1),floors_src=r.floors_src,height_m=r2(r.get("gba_h_m"),1),host_load_kw=r2(r.host_load_kw),
        pv_kwh_kwp=r2(r.pv_kwh_kwp),pop_1km=r2(r.pop_1km),pop_3km=r2(r.pop_3km),road_class=r.road_class,frc=r.frc,ff_speed=(r2(r.ff_speed) if r.ff_speed and r.ff_speed>0 else None),cur_speed=(r2(r.cur_speed) if r.ff_speed and r.ff_speed>0 else None),d_substation_m=r2(r.d_substation_m),
        ev_chargers_1km=int(r.ev_chargers_1km),ev_chargers_3km=int(r.ev_chargers_3km),ev_kw_3km=r2(r.ev_kw_3km),tt_ev_2km=r2(r.tt_ev_2km),tt_parking_300m=r2(r.tt_parking_300m),
        q2030=dict(n_ac=int(q.n_ac_2030),n_dc=int(q.n_dc_2030),util=r2(q.util_2030,3)),q2035=dict(n_ac=int(q.n_ac_2035),n_dc=int(q.n_dc_2035),util=r2(q.util_2035,3)),fin=fin_)))
json.dump(dict(type="FeatureCollection",features=feats),open("web/data/hospitals.geojson","w"),ensure_ascii=False,separators=(",",":"))
# portfolios
port={}
for c in("base","upside","upside_cheap","chargers_only_base","chargers_only_upside_cheap"):
    port[c]={}
    for k,v in M[c]["budgets"].items():
        port[c][k]=dict(n=v["n"],capex=v["capex"],npv=v.get("npv",v.get("npv_s1")),gap=v["gap"],kwh=v.get("kwh"),sel=v["sel"])
    port[c]["baselines"]=M[c]["baselines"]
json.dump(port,open("web/data/portfolio.json","w"),default=float)
# existing chargers, substations
C=pd.read_parquet("data/processed/chargers_all.parquet"); json.dump([dict(lon=round(a,5),lat=round(b,5),kw=r2(k),dc=bool(d),name=n,brand=br) for a,b,k,d,n,br in zip(C.lon,C.lat,C.kw,C.dc,C["name"],C.brand)],open("web/data/existing_chargers.json","w"),ensure_ascii=False)
S=gpd.read_parquet("data/processed/osm_power_pts.parquet"); S=S[S.power=="substation"]; S["geometry"]=S.geometry.centroid
S[["name","voltage","geometry"]].to_file("web/data/substations.geojson",driver="GeoJSON")
# footprints + parking near candidates (for canopy view)
B=pd.read_parquet("data/raw/overture_buildings_all.parquet")
Bg=gpd.GeoDataFrame(B.drop(columns="wkb"),geometry=gpd.GeoSeries.from_wkb(B.wkb,crs=4326),crs=4326)
zone=gpd.GeoSeries(G.geometry,crs=4326).to_crs(32636).buffer(110).to_crs(4326).union_all()
Bs=Bg[Bg.intersects(zone)][["geometry"]].copy(); Bs["geometry"]=Bs.geometry.simplify(0.000005); Bs.to_file("web/data/buildings.geojson",driver="GeoJSON",COORDINATE_PRECISION=6)
P=gpd.read_parquet("data/raw/osm/osm_parking_all.parquet"); P=P[P.geometry.geom_type.isin(["Polygon","MultiPolygon"])]; P[["geometry"]].to_file("web/data/parking.geojson",driver="GeoJSON")
print("buildings",len(Bs),"parking",len(P))
