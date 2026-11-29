"""Per hospital: TomTom Traffic Flow (FRC, speeds), EV station search r=2 km (cat 7309), parking search r=300 m (cats 7369 open parking, 7313 garage).
Cached in data/raw/tomtom/hosp_*.json. ~700 calls, 0.12 s apart."""
import pandas as pd, json, os, time, sys
sys.path.insert(0,"scripts"); from tt import get
H=pd.read_parquet("data/processed/hospitals_master.parquet"); H=H[H.candidate]   # candidates only (est. beds>=100) to respect quota
F="data/raw/tomtom/hosp_cache.json"; C=json.load(open(F)) if os.path.exists(F) else {}
n=0
def save(): json.dump(C,open(F,"w"))
for _,r in H.iterrows():
    k=str(r.cid); e=C.setdefault(k,{})
    if "flow" not in e:
        x=get("https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/12/json",point=f"{r.lat},{r.lon}",unit="KMPH",thickness=1); n+=1
        if x.status_code==429: print("429 stop"); break
        e["flow"]={k2:x.json()["flowSegmentData"].get(k2) for k2 in("frc","currentSpeed","freeFlowSpeed","confidence")} if x.status_code==200 else {"err":x.status_code}
        time.sleep(0.1)
    if "ev" not in e:
        x=get("https://api.tomtom.com/search/2/categorySearch/electric%20vehicle%20station.json",lat=r.lat,lon=r.lon,radius=2000,limit=50,categorySet=7309); n+=1
        if x.status_code==429: print("429 stop"); break
        e["ev"]=[{"id":z["id"],"name":z["poi"].get("name"),"dist":z.get("dist"),"conn":z.get("chargingPark",{}).get("connectors")} for z in x.json().get("results",[])] if x.status_code==200 else {"err":x.status_code}
        time.sleep(0.1)
    if "park" not in e:
        x=get("https://api.tomtom.com/search/2/categorySearch/parking.json",lat=r.lat,lon=r.lon,radius=300,limit=50,categorySet="7369,7313"); n+=1
        if x.status_code==429: print("429 stop"); break
        e["park"]=[{"id":z["id"],"name":z["poi"].get("name"),"dist":z.get("dist"),"cat":z["poi"].get("categories")} for z in x.json().get("results",[])] if x.status_code==200 else {"err":x.status_code}
        time.sleep(0.1)
    if n%100==0: save()
save(); print("calls",n,"cached",len(C))
