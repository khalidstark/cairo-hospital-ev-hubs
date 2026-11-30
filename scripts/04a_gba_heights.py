"""Building heights at hospital buildings from GlobalBuildingAtlas LoD1 (Zhu et al. 2025, TUM; local copy in _shared_data).
For every hospital in hospitals_geo.parquet: area-weighted GBA height of GBA polygons whose centroid lies in the same search zone
04_master.py uses for footprints (campus polygon + 25 m, or 70 m around the point for buildings > 150 m2).
-> data/processed/hospital_heights.csv (cid, gba_h_m, gba_h_max_m, gba_area_m2, gba_n). Heights are model estimates from satellite imagery, not surveyed."""
import numpy as np, pandas as pd, geopandas as gpd, shapely, pyarrow.parquet as pq
from scipy.spatial import cKDTree
U=32636; D="/Users/khalid/projects/_shared_data/processed/"
H=gpd.read_parquet("data/processed/hospitals_geo.parquet").to_crs(U)
pts=np.c_[H.geometry.x,H.geometry.y]
xs=[];ys=[];hs=[];ar=[];ly=[]
for L in (1,2):
    pf=pq.ParquetFile(D+f"gba_cairo_layer{L}_utm36n.parquet")
    for b in pf.iter_batches(batch_size=200000,columns=["height","area_m2","geometry"]):
        g=shapely.from_wkb(b.column("geometry").to_numpy(zero_copy_only=False)); c=shapely.centroid(g)
        xs.append(shapely.get_x(c));ys.append(shapely.get_y(c));hs.append(b.column("height").to_numpy());ar.append(b.column("area_m2").to_numpy());ly.append(np.full(len(g),L))
x=np.concatenate(xs);y=np.concatenate(ys);h=np.concatenate(hs);a=np.concatenate(ar);ly=np.concatenate(ly)
print("GBA polygons",len(x),"height quantiles",np.nanquantile(h,[.05,.25,.5,.75,.95]).round(1))
t=cKDTree(np.c_[x,y]); rows=[]
for cid,p in zip(H.cid,pts):
    idx=np.array(t.query_ball_point(p,70)); 
    if len(idx): idx=idx[(a[idx]>150)&np.isfinite(h[idx])&(h[idx]>0)]
    if len(idx)==0: rows.append(dict(cid=cid,gba_h_m=np.nan,gba_h_max_m=np.nan,gba_area_m2=0.0,gba_n=0)); continue
    rows.append(dict(cid=cid,gba_h_m=float((h[idx]*a[idx]).sum()/a[idx].sum()),gba_h_max_m=float(h[idx].max()),gba_area_m2=float(a[idx].sum()),gba_n=len(idx)))
R=pd.DataFrame(rows); R.to_csv("data/processed/hospital_heights.csv",index=False)
print(R.describe().round(1).to_string()); print("with height",R.gba_h_m.notna().sum(),"of",len(R))
