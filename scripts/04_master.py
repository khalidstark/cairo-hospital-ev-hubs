"""Hospital master table: dedupe OSM hospitals into campuses, attach building footprints (Overture/MS/Google/OSM), parking (OSM), roads, power,
WorldPop, PVGIS, existing chargers. Output data/processed/hospitals_geo.parquet (+ geojson later)."""
import geopandas as gpd, pandas as pd, numpy as np, shapely, rasterio, re
from shapely.geometry import Point
from scipy.spatial import cKDTree
U=32636
h=gpd.read_parquet("data/raw/osm/osm_hospitals.parquet").to_crs(U)
h=h[h.geometry.notna()].copy()
h["name_any"]=h["name:en"].fillna(h["name"]).fillna(h["name:ar"])
# --- campus clustering: union of 60 m buffers
buf=h.geometry.buffer(60)
cl=gpd.GeoDataFrame(geometry=[shapely.union_all(buf.values)],crs=U).explode(index_parts=False).reset_index(drop=True)
h["cid"]=h.geometry.apply(lambda g: int(np.where(cl.geometry.intersects(g.centroid))[0][0]) if cl.geometry.intersects(g.centroid).any() else -1)
rows=[]
for cid,g in h.groupby("cid"):
    areas=g[g.geometry.geom_type.isin(["Polygon","MultiPolygon"])]
    poly=shapely.union_all(areas.geometry.values) if len(areas) else None
    # prefer named, english, area record for naming
    g2=g.assign(a=g.geometry.area, nm=g.name_any.notna()).sort_values(["nm","a"],ascending=False)
    top=g2.iloc[0]
    names=g2.name_any.dropna().tolist()
    ar=g2["name:ar"].fillna(g2["name"]).dropna().tolist()
    beds=pd.to_numeric(g.beds,errors="coerce").dropna()
    rows.append(dict(cid=cid,name=names[0] if names else None,name_ar=ar[0] if ar else None,osm_ids=";".join(g.osm_id),n_osm=len(g),
        operator=g.operator.dropna().iloc[0] if g.operator.notna().any() else None, wikidata=g.wikidata.dropna().iloc[0] if g.wikidata.notna().any() else None,
        beds_osm=beds.max() if len(beds) else np.nan, site_poly_m2=poly.area if poly is not None else np.nan,
        geometry=poly if poly is not None else shapely.union_all(g.geometry.values).centroid))
H=gpd.GeoDataFrame(rows,crs=U)
H["src"]="OSM"
# --- add Overture Maps places (category hospital, name contains hospital word, confidence>=0.6) not within 150 m of an OSM campus; dedupe among themselves at 100 m
O=pd.read_parquet("data/raw/overture_places_hosp.parquet")
O=O[O.name.fillna("").str.contains("hospital|مستشفى|مستشفي",case=False)&(O.confidence>=0.6)]
O=gpd.GeoDataFrame(O,geometry=gpd.points_from_xy(O.lon,O.lat),crs=4326).to_crs(U).sort_values("confidence",ascending=False)
from scipy.spatial import cKDTree as _T
t0=_T(np.c_[[g.centroid.x for g in H.geometry],[g.centroid.y for g in H.geometry]])
O=O[t0.query(np.c_[O.geometry.x,O.geometry.y])[0]>150]
keep=[];kt=[]
for i,(_,r) in enumerate(O.iterrows()):
    if any(np.hypot(r.geometry.x-x,r.geometry.y-y)<100 for x,y in kt): continue
    keep.append(i);kt.append((r.geometry.x,r.geometry.y))
O=O.iloc[keep]
add=gpd.GeoDataFrame(dict(cid=np.arange(len(H),len(H)+len(O)),name=O.name.values,name_ar=None,osm_ids="ovt:"+O.id.values,n_osm=0,operator=None,wikidata=None,beds_osm=np.nan,site_poly_m2=np.nan,src="Overture"),geometry=O.geometry.values,crs=U)
H=pd.concat([H,add],ignore_index=True); H=gpd.GeoDataFrame(H,geometry="geometry",crs=U)
H["pt"]=H.geometry.centroid
H["has_poly"]=H.site_poly_m2.notna()
print("campuses",len(H),"with polygon",H.has_poly.sum(),"named",H.name.notna().sum())
# --- buildings
B=pd.read_parquet("data/raw/overture_buildings_all.parquet")
Bg=gpd.GeoDataFrame(B.drop(columns="wkb"),geometry=gpd.GeoSeries.from_wkb(B.wkb,crs=4326),crs=4326).to_crs(U)
Bg["area"]=Bg.geometry.area; Bg["cen"]=Bg.geometry.centroid
foot=[];nb=[];flo=[]
Bsi=Bg.sindex
for _,r in H.iterrows():
    search=r.geometry.buffer(25) if r.has_poly else r.pt.buffer(70)
    idx=Bsi.query(search,predicate="intersects"); s=Bg.iloc[idx]
    if r.has_poly: s=s[np.array([search.contains(c) for c in s.cen],dtype=bool)]
    else: s=s[s["area"]>150]   # for point-only hospitals keep substantial buildings within 70 m
    foot.append(s['area'].sum()); nb.append(len(s)); flo.append(pd.to_numeric(s.num_floors,errors="coerce").max())
H["bldg_footprint_m2"]=foot;H["n_bldg"]=nb;H["floors_ovt"]=flo
# --- parking within 200 m
P=gpd.read_parquet("data/raw/osm/osm_parking_all.parquet").to_crs(U)
P=P[P.geometry.geom_type.isin(["Polygon","MultiPolygon"])]; P["multi"]=P.parking.isin(["multi-storey","underground"])|P.building.notna()
pa=[];pm=[];pn=[]
for _,r in H.iterrows():
    zone=r.geometry.buffer(150)
    s=P[P.geometry.intersects(zone)]
    pa.append(s[~s.multi].geometry.intersection(zone).area.sum()); pm.append(s[s.multi].geometry.area.sum()); pn.append(len(s))
H["parking_surface_m2"]=pa;H["parking_multi_m2"]=pm;H["n_parking_polys"]=pn
# --- roads, power
R=gpd.read_parquet("data/processed/osm_roads.parquet").to_crs(U)
rank={"motorway":6,"trunk":5,"primary":4,"secondary":3,"tertiary":2}
Rs=R.assign(r=R.highway.str.replace("_link","").map(rank))
sj=gpd.sjoin_nearest(gpd.GeoDataFrame(H[["cid"]],geometry=H.pt,crs=U),Rs[["highway","name","geometry"]].rename(columns={"name":"road_name"}),distance_col="d_road",how="left").drop_duplicates("cid")
H=H.merge(sj[["cid","highway","road_name","d_road"]],on="cid",how="left").rename(columns={"highway":"road_class"})
Pw=gpd.read_parquet("data/processed/osm_power_pts.parquet").to_crs(U); Pw=Pw[Pw.power=="substation"]
Pl=gpd.read_parquet("data/processed/osm_power_lines.parquet").to_crs(U)
t=cKDTree(np.c_[Pw.geometry.centroid.x,Pw.geometry.centroid.y]); H["d_substation_m"]=t.query(np.c_[H.pt.x,H.pt.y])[0]
H["d_hvline_m"]=H.pt.apply(lambda p: Pl.distance(p).min())
# --- WorldPop 1 and 3 km
with rasterio.open("data/raw/worldpop/egy_ppp_2020.tif") as ds:
    ll=gpd.GeoSeries(H.pt,crs=U).to_crs(4326)
    from rasterio.windows import from_bounds
    p1=[];p3=[]
    for p in ll:
        w=from_bounds(p.x-0.035,p.y-0.035,p.x+0.035,p.y+0.035,ds.transform); a=ds.read(1,window=w.round_offsets().round_lengths(),masked=True)
        tr=ds.window_transform(w.round_offsets().round_lengths())
        ys,xs=np.mgrid[0:a.shape[0],0:a.shape[1]]; X,Y=rasterio.transform.xy(tr,ys,xs); X=np.array(X).reshape(a.shape);Y=np.array(Y).reshape(a.shape)
        dx=(X-p.x)*96000;dy=(Y-p.y)*111000;d=np.hypot(dx,dy); v=np.ma.filled(a,0)
        p1.append(v[d<1000].sum());p3.append(v[d<3000].sum())
H["pop_1km"]=p1;H["pop_3km"]=p3
# --- PVGIS grid interpolation (inverse-distance on 54 points of PVcalc)
pg=pd.read_csv("data/processed/pvgis_yield_grid.csv"); ll=gpd.GeoSeries(H.pt,crs=U).to_crs(4326)
H["lon"]=ll.x.values;H["lat"]=ll.y.values
def idw(lo,la):
    d=np.hypot((pg.lon-lo)*0.866,pg.lat-la)+1e-3; w=1/d**2; return float((pg.kwh_kwp*w).sum()/w.sum())
H["pv_kwh_kwp"]=[idw(a,b) for a,b in zip(H.lon,H.lat)]
# --- existing chargers within 1 and 3 km
C=gpd.GeoDataFrame(pd.read_parquet("data/processed/chargers_all.parquet").drop(columns="geometry"),geometry=gpd.points_from_xy(*[pd.read_parquet("data/processed/chargers_all.parquet")[c] for c in("lon","lat")]),crs=4326).to_crs(U)
ct=cKDTree(np.c_[C.geometry.x,C.geometry.y]); pts=np.c_[H.pt.x,H.pt.y]
H["ev_chargers_1km"]=[len(x) for x in ct.query_ball_point(pts,1000)]
H["ev_chargers_3km"]=[len(x) for x in ct.query_ball_point(pts,3000)]
H["ev_kw_3km"]=[C.kw.iloc[x].sum() for x in ct.query_ball_point(pts,3000)]
H["geometry"]=H.pt; H=H.drop(columns=["pt"]).set_geometry("geometry").to_crs(4326)
H.to_parquet("data/processed/hospitals_geo.parquet")
print(H.drop(columns="geometry").describe().T[["count","mean","50%","max"]].round(1).to_string())
