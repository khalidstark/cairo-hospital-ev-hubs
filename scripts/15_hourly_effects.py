"""Hourly-demand effects for the hospital hubs. Patches fin.design / fin.coincident (monkeypatch, original files untouched) so that
 F  = original model (peak-hour Erlang C with 12% AC / 8% DC peak shares, shared EV_SHAPE for PV coincidence)
 H  = per-hospital hourly shape (visitor/staff pattern blended with public shape by energy share) + M(t)/M/c queue design (P(wait in worst hour) <= 20%)
 Hs = as H but the AC arrival shape is sharpened until its peak hour carries 12% (same peak share as F): isolates the shape-peak assumption.
Fallback profile is an ASSUMPTION (hourly_demand.py). If /Users/khalid/projects/_shared_data/population/READY exists the adapter is used.
Outputs: data/processed/hourly_effects.json, data/processed/hourly_queue_tables.json (cache)
"""
import sys, json, os, warnings; sys.path.insert(0, "scripts")
import numpy as np, pandas as pd, geopandas as gpd
from hosp_lib import *; import fin; import hourly_demand as hd
warnings.filterwarnings("ignore")
P = "data/processed/"
src = "population_surface" if hd.POP.available() else "fallback_assumption"; print("hourly profile source:", src)
G0 = gpd.read_parquet(P + "hospitals_master.parquet"); H = pd.DataFrame(G0[G0.candidate].drop(columns="geometry")).reset_index(drop=True)
n = len(H)
import hourly_fin as hf
AC, DC, nearest_bin, design_orig = hf.AC, hf.DC, hf.nearest_bin, hf.design_orig
def run(variant, Pm=A, scen="base", year=2030): return hf.evaluate(variant, H, year, scen, Pm)
res = {"profile_source": src}
# ---- validation: does M(t)/M/c with flat peak shapes reproduce the original stationary Erlang-C design?
dd = hub_demand(H, 2034, "base", A); ref = np.array([design_orig(k, s, A) for k, s in zip(dd["kwh"], dd["sess"])])
tdc = hd.max_daily_kwh(hd.erlang_peak_shape(0.08), 2, **DC); tac = hd.max_daily_kwh(hd.erlang_peak_shape(0.12), 6, **AC)
res["validation_flat_peak_shapes"] = dict(msg="M(t)/M/c with a single-peak flat shape vs original stationary Erlang C: max daily kWh for 2 DC / 6 AC", orig_2dc=float(hd.max_daily_kwh(hd.erlang_peak_shape(0.08), 2, **DC)), orig_6ac=tac,
    erlang_c_2dc_kwh=float(next(a for a in np.arange(1, 4000, 1.0) if servers_needed((0.35 * (a + 1)) / 30.0 * 0.08 * (40 / 60)) > 2)), erlang_c_6ac_kwh=float(next(a for a in np.arange(1, 6000, 1.0) if servers_needed((0.65 * (a + 1)) / 12.0 * 0.12 * 2.0) > 6)))
print(res["validation_flat_peak_shapes"])
# ---- ranking / NPV / charger counts, build year 2030 (design year 2034), base fleet
outs = {v: run(v) for v in ("F", "FQ", "H", "Hs")}
cmp = {}
for v, r in outs.items():
    d = dict(mean_n_ac=float(r.n_ac.mean()), mean_n_dc=float(r.n_dc.mean()), mean_capex=float(r.capex.mean()), mean_capex_chg=float(r.capex_chg.mean()), mean_npv_s1=float(r.npv_s1.mean()), mean_npv_s2=float(r.npv_s2.mean()), median_npv_s1=float(r.npv_s1.median()),
             best_npv_s1=float(r.npv_s1.max()), n_npv_s1_pos=int((r.npv_s1 > 0).sum()), median_kwh_day_y5=float(r.kwh_day_y5.median()))
    top = H.sort_values("kwh_2030", ascending=False).head(50).index; d["top50_mean_npv_s1"] = float(r.npv_s1[top].mean()); d["top50_mean_npv_s2"] = float(r.npv_s2[top].mean())
    cmp[v] = d
for va, v in (("F", "FQ"), ("F", "H"), ("F", "Hs"), ("FQ", "H")):
    for st in ("npv_s1", "npv_s2"):
        a, b = outs[va][st], outs[v][st]; row = dict(spearman=float(a.corr(b, method="spearman")))
        for k in (10, 25, 50): row[f"top{k}_overlap"] = int(len(set(a.nlargest(k).index) & set(b.nlargest(k).index)))
        cmp[f"rank_{va}_vs_{v}_{st}"] = row
res["effects_2030_build_base"] = cmp; print(json.dumps(cmp, indent=1))
# ---- upside_cheap (the only case with positive NPVs) : share positive, S2 mean
Pu = dict(A); Pu.update(st_elas=0.3, capex_mult=0.7); up = {}
for v in ("F", "FQ", "H", "Hs"):
    r = run(v, Pu, "high"); up[v] = dict(share_s1_pos=float((r.npv_s1 > 0).mean()), share_s2_pos=float((r.npv_s2 > 0).mean()), mean_npv_s2=float(r.npv_s2.mean()), mean_capex=float(r.capex.mean()))
res["upside_cheap_2030_build"] = up; print(json.dumps(up, indent=1))
# ---- break-even kWh/day for a standard hub, S1-style steady state (copy of 11_unit_economics.hub, chargers only, 14%, 12y)
def hub(kwh_day, n_ac, n_dc, disc=0.14, T=12, share_dc=0.35):
    P_ = A; fx = P_["fx"]; capex = (n_ac * P_["capex_ac"] + n_dc * P_["capex_dc60"]) + (P_["conn_fixed"] + P_["xfmr_per_kw"] * (n_ac * 22 + n_dc * 60) * 0.5)
    rev = (1 - share_dc) * P_["retail_ac"] + share_dc * P_["retail_dc"]
    m = kwh_day * (rev - P_["ev_supply"]) / fx * 365 - P_["fee_pct"] * kwh_day * rev / fx * 365; m = m * (1 - P_["host_share"]) - P_["opex_chg"] * capex
    return capex, -capex + sum(m / (1 + disc) ** t for t in range(1, T + 1))
def be_fixed(n_ac, n_dc):
    lo, hi = 1, 20000
    for _ in range(60):
        mid = (lo + hi) / 2
        if hub(mid, n_ac, n_dc)[1] > 0: hi = mid
        else: lo = mid
    return hi
def be_sized(designer):
    grid = np.arange(20, 4001, 10.0)
    for L in grid:
        na, nd = designer(L); c, v = hub(L, na, nd)
        if v >= 0: return float(L), int(na), int(nd), float(c)
    return None
def des_var(variant, vs):
    lab, C_ = hf.context(H); hf.CTX_C = C_; cl = int(np.bincount(lab).argmax())
    return lambda L: hf.design_for(variant, vs, L, cl)
be = {"standard_hub_4AC_2DC_fixed": float(be_fixed(4, 2)), "queue_sized_flat_F": be_sized(lambda L: design(L, 0)),
      "queue_sized_flat_FQ_mtmc": be_sized(des_var("FQ", 0.12)), "queue_sized_hourly_H_vis12pct": be_sized(des_var("H", 0.12)), "queue_sized_hourly_Hs_vis12pct": be_sized(des_var("Hs", 0.12))}
res["break_even_kwh_day_chargers_only_op14"] = be; print(json.dumps(be))
res["feasibility_standard_hub"] = dict(max_kwh_day_4AC_2DC_queue_ok_F=float(max(L for L in np.arange(10, 3000, 10.0) if design(L, 0) == (4, 2) or (design(L, 0)[0] <= 4 and design(L, 0)[1] <= 2))),
                                       max_kwh_day_4AC_2DC_queue_ok_FQ=float(min(hd.max_daily_kwh(hd.erlang_peak_shape(0.12), 4, **AC), hd.max_daily_kwh(hd.erlang_peak_shape(0.08), 2, **DC))),
                                       max_kwh_day_4AC_2DC_queue_ok_H=float(min(hd.max_daily_kwh(hf.mix(0.12, hf.context(H)[1][int(np.bincount(hf.context(H)[0]).argmax())]), 4, **AC), hd.max_daily_kwh(hf.mix(0.12, hf.context(H)[1][int(np.bincount(hf.context(H)[0]).argmax())]), 2, **DC))))
print(res["feasibility_standard_hub"])
# ---- battery LP vs hourly profile (archetypes; flat EV supply and illustrative TOU)
pvh = fin.PVH; price_flat = np.full(24, A["ev_supply"]); price_tou = np.array([0.6] * 6 + [1.0] * 12 + [1.6] * 4 + [1.0] * 2) * A["ev_supply"]; bl = {}
for beds in (200, 400, 1000):
    Hx = H.iloc[:1].copy(); Hx["beds_est"] = beds; Hx["pop_3km"] = H.pop_3km.median(); Hx["ev_chargers_3km"] = H.ev_chargers_3km.median(); dm = hub_demand(Hx, 2032)
    L = float(dm["kwh"].iloc[0]); vs = float(dm["kwh_vis"].iloc[0] / dm["kwh"].iloc[0]); kwp = float(fin.canopy_kwp(pd.DataFrame(dict(beds_est=[beds], parking_surface_m2=[0.0])))[0]); hk = np.full(24, beds * 150 * A["kwh_m2"] / 8760)
    for nm, shp in (("shared_EV_SHAPE", fin.EV_SHAPE), ("hourly_hospital", hf.mix(vs, hf.context(H)[1][int(np.bincount(hf.context(H)[0]).argmax())]))):
        for tn, pr in (("flat 2.74", price_flat), ("illustrative TOU", price_tou)):
            sav = hd.battery_value(pvh, kwp, 250, L, shp, hk, pr, days=range(0, 365, 15)) / A["fx"]
            bl[f"{beds}beds|{nm}|{tn}"] = dict(ev_kwh_day=round(L), kwp=round(kwp), saving_usd_yr=float(sav), payback_yr=float(250 * A["capex_kwh"] / sav) if sav > 1 else None)
res["battery_lp_hourly"] = bl; print(json.dumps(bl, indent=1))
json.dump(res, open(P + "hourly_effects.json", "w"), indent=1, default=float)
hf.save_tables()
print("saved")
