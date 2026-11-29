"""TomTom helper (adapted from sibling). Reads TOMTOM_API_KEY from a local .env at runtime; never prints/stores it; only sends to api.tomtom.com."""
import requests
def _key():
    for l in open("/Users/khalid/projects/cairo-traffic/.env"):
        if l.startswith("TOMTOM_API_KEY="): return l.split("=",1)[1].strip().strip('"\'')
_K=None
def get(url,**p):
    global _K
    assert url.startswith("https://api.tomtom.com/")
    if _K is None: _K=_key()
    p["key"]=_K
    return requests.get(url,params=p,timeout=30)
