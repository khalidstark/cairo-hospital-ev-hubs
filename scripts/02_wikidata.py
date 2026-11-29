"""Wikidata hospitals in Greater Cairo bbox with coordinates, beds (P1083 capacity / bed count), via WDQS. CC0."""
import requests, json
Q="""SELECT ?h ?hLabel ?hLabelAr ?coord ?cap ?beds ?inst ?opLabel WHERE {
 ?h wdt:P31/wdt:P279* wd:Q16917 . ?h wdt:P17 wd:Q79 .
 OPTIONAL{?h wdt:P625 ?coord} OPTIONAL{?h wdt:P1083 ?cap} OPTIONAL{?h wdt:P137 ?op}
 OPTIONAL{?h rdfs:label ?hLabelAr FILTER(lang(?hLabelAr)='ar')}
 SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""
r=requests.get("https://query.wikidata.org/sparql",params={"query":Q,"format":"json"},headers={"User-Agent":"GIW26-hospital-ev-hubs-hackathon/0.1 (research; contact via GitHub repo cairo-hospital-ev-hubs)"},timeout=120)
r.raise_for_status(); b=r.json()["results"]["bindings"]
json.dump(b,open("data/raw/wikidata_hospitals.json","w"),ensure_ascii=False)
print(len(b), sum('cap' in x for x in b), sum('coord' in x for x in b))
for x in b:
    if 'cap' in x: print(x['hLabel']['value'],x['cap']['value'],x.get('coord',{}).get('value'))
