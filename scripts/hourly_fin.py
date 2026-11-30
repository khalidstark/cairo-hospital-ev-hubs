"""Hospital repo: plug the hourly M(t)/M/c design and per-hospital PV coincidence into fin.evaluate (monkeypatch; fin.py untouched).
Variants: F = original; FQ = flat peak shares (12% AC / 8% DC) with M(t)/M/c queue (isolates stationary-vs-transient queueing from shape); H = hourly shape + M(t)/M/c queue design; Hs = H with AC arrival shape sharpened to a 12% peak hour (the flat model's peak share).
Fallback profile is an ASSUMPTION; with /Users/khalid/projects/_shared_data/population/READY the adapter in hourly_demand.py supplies the shape.
"""
import sys, json, os; sys.path.insert(0, "scripts")
import numpy as np, pandas as pd
from hosp_lib import *; import fin; import hourly_demand as hd
P = "data/processed/"; SRC = "population_surface" if hd.POP.available() else "fallback_assumption"
BINS = np.array([0.0, 0.06, 0.12, 0.2, 0.35, 0.6, 1.0]); AC = dict(sess_min=120.0, dc_share=0.65, sess_kwh=12.0); DC = dict(sess_min=40.0, dc_share=0.35, sess_kwh=30.0)
TF = P + "hourly_queue_tables.json"; TAB = json.load(open(TF)) if os.path.exists(TF) else {}
def mix(vs, base): return hd._n(float(np.clip(vs, 0, 1)) * hd.HOSP_VIS + (1 - float(np.clip(vs, 0, 1))) * base)   # hospital visitor/staff pattern + catchment base shape
CTX = {}
def context(Hh):
    """per-hospital catchment shape cluster: real surface arrival curve of the unit containing the hospital (k-means, 8) or the public fallback."""
    key = len(Hh)
    if key not in CTX:
        if hd.POP.available():
            S, _ = hd.surface_shapes(Hh.lat.values, Hh.lon.values); lab, C = hd.cluster_shapes(S, 8)
        else: lab, C = np.zeros(len(Hh), int), hd.PUBLIC[None, :]
        CTX[key] = (lab, C)
    return CTX[key]
def sharpen(shape, peak):
    lo, hi = 0.2, 6.0
    for _ in range(40):
        g = 0.5 * (lo + hi); s = shape ** g; s /= s.sum()
        if s.max() < peak: lo = g
        else: hi = g
    return s
def qtab(variant, kind, b, need, cap=None, cl=0, base=None):
    """Max daily kWh servable by c = 1, 2, ... chargers (list index c-1), extended lazily until it reaches `need` kWh/day."""
    key = f"{SRC}|{variant}|{kind}|{b:.2f}|{cl}"; tab = TAB.setdefault(key, []); cap = cap or (12 if kind == "dc" else 40)
    while (not tab or tab[-1] < need) and len(tab) < cap:
        shp = mix(BINS[b], base if base is not None else hd.PUBLIC)
        if variant == "FQ": shp = hd.erlang_peak_shape(0.12 if kind == "ac" else 0.08)          # control: the flat model's peak shares (12% AC / 8% DC) but M(t)/M/c instead of stationary Erlang C
        elif kind == "ac" and variant == "Hs": shp = sharpen(shp, 0.12)
        kw = AC if kind == "ac" else DC
        tab.append(hd.max_daily_kwh(shp, len(tab) + 1, **kw))
    return tab
def save_tables(): json.dump(TAB, open(TF, "w"))
def nearest_bin(v): return int(np.abs(BINS - v).argmin())
def design_for(variant, vs, kwh_day, cl=0):
    b = 0 if variant == "FQ" else nearest_bin(vs); base = CTX_C[cl] if CTX_C is not None else None
    tdc = qtab(variant, "dc", b, kwh_day, cl=cl, base=base); tac = qtab(variant, "ac", b, kwh_day, cl=cl, base=base)
    n_dc = 0 if 0.35 * kwh_day < 15 else next((c + 1 for c, q in enumerate(tdc) if q >= kwh_day), len(tdc))
    return max(2, next((c + 1 for c, q in enumerate(tac) if q >= kwh_day), len(tac))), n_dc
CTX_C = None
state = dict(i=0, variant="F", SH=None, n=0); design_orig = fin.design; coin_orig = fin.coincident
def _design_h(kwh_day, sess_day, Pm=A):
    state["i"] += 1; vs = min(sess_day * Pm["kwh_session"] / max(kwh_day, 1e-9), 1.0)
    cl = int(state["LAB"][(state["i"] - 1) % len(state["LAB"])]); a, d = design_for(state["variant"], vs, kwh_day, cl); return int(a), int(d)
def _coin_h(kwp, L):
    kwp = np.atleast_1d(kwp).astype(float); L = np.atleast_1d(L).astype(float); o = np.zeros(len(kwp)); SH = state["SH"]
    for i in range(len(kwp)): o[i] = np.minimum(fin.PVH * kwp[i], L[i] * SH[i][fin.HOD]).sum()
    return o
def evaluate(variant, Hh, year, scen="base", Pm=A, **kw):
    """fin.evaluate under the chosen variant. Hh must be the full hospital frame in fixed order (shapes are per row)."""
    if variant == "F": return fin.evaluate(Hh, year, scen, Pm, **kw)
    global CTX_C
    lab, CTX_C = context(Hh); vsh = (Hh.kwh_vis_2030 / Hh.kwh_2030).values
    state.update(i=0, variant=variant, LAB=lab, SH=np.stack([mix(v, CTX_C[l]) for v, l in zip(vsh, lab)]))
    fin.design = _design_h
    if variant != "FQ": fin.coincident = _coin_h
    try: return fin.evaluate(Hh, year, scen, Pm, **kw)
    finally: fin.design = design_orig; fin.coincident = coin_orig
