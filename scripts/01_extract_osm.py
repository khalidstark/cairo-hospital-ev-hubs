"""Extract hospital-relevant OSM layers from the Geofabrik Egypt PBF (adapted from sibling cairo-solar-ev-hubs/scripts/01_extract_osm.py).
Layers: hospitals (amenity=hospital | healthcare=hospital), parking, buildings inside/near hospitals (second pass), clinics.
Run: python scripts/01_extract_osm.py   -> data/processed/osm_hospitals.parquet, osm_parking_all.parquet, osm_bldg_hosp.parquet"""
import osmium, geopandas as gpd, shapely.wkb as wkblib, pandas as pd
from shapely.geometry import box
BB=box(31.0,29.7,31.9,30.3); W=osmium.geom.WKBFactory()
KEYS=["name","name:en","name:ar","operator","operator:type","amenity","healthcare","emergency","beds","capacity","building","access","parking","ref","website","addr:city","addr:street","phone","start_date","healthcare:speciality","wikidata","wikipedia","height","building:levels","roof:shape","surface","fee","owner"]
def d(o,g):
    r={k:o.tags.get(k) for k in KEYS if o.tags.get(k) is not None}; r["osm_id"]=f"{type(o).__name__[0].lower()}{o.id}"; r["geometry"]=g; return r
H=[];P=[];C=[];B=[]
fp=osmium.FileProcessor("data/raw/osm/egypt.osm.pbf").with_locations().with_areas()
for o in fp:
    if not o.tags: continue
    k=type(o).__name__; t=o.tags
    isH = t.get("amenity")=="hospital" or t.get("healthcare")=="hospital"
    isP = t.get("amenity")=="parking"
    isC = t.get("amenity") in("clinic","doctors") or t.get("healthcare") in("clinic","centre")
    isB = t.get("building") is not None
    if not(isH or isP or isC or isB): continue
    try:
        if k=="Node": g=wkblib.loads(W.create_point(o))
        elif k=="Area": g=wkblib.loads(W.create_multipolygon(o))
        else: continue
    except Exception: continue
    if not g.intersects(BB): continue
    if isH: H.append(d(o,g))
    elif isP: P.append(d(o,g))
    elif isC: C.append(d(o,g))
    elif isB and k=="Area": B.append(d(o,g))
for n,r in(("hospitals",H),("parking_all",P),("clinics",C),("bldg_all",B)):
    g=gpd.GeoDataFrame(r,geometry="geometry",crs=4326); print(n,len(g),flush=True)
    g.to_parquet(f"data/raw/osm/osm_{n}.parquet")
