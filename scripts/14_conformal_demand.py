"""Spatial-block split-conformal intervals around the per-hospital EV-demand proxy; NPV / rank uncertainty under the interval.

WHAT IS CALIBRATED (read before quoting any number):
 No observed charging demand exists in this repo (docs/OR_MODEL.md, Limits). The only held-out REAL signal is installed
 public-charger power (TomTom EV Search + OSM, kW) within 3 km of each hospital. We calibrate a CHARGER-FREE version of the demand
 proxy p_i = kwh_vis_2030 + kwh_pub_2030 / comp_i (the competition factor comp is removed because it is built from the
 observable itself) against y_i = log(kW_3km + 22) with a log-log OLS and split-conformal absolute residuals. 5 km blocks go whole
 into train / calibration / test, so coverage is measured on geography the fit never saw.
 The interval COVERS: how far installed-charger power at a location can deviate from what the proxy predicts (revealed supply).
 It does NOT cover: error versus true kWh/day (utilisation is unobserved), host-specific visitor energy (12% of hub energy, bed
 counts +-50%), non-demand drivers of installation (host choice, subsidy), the 2030 fleet path, or tariffs. Translating it to
 demand assumes demand scales proportionally with the observable: factor exp(+-q). That is an ASSUMPTION.
Outputs: data/processed/conformal_demand.json, data/processed/hospital_rank_uncertainty.parquet
"""
import sys, json, warnings; sys.path.insert(0, "scripts")
import numpy as np, pandas as pd, geopandas as gpd
from hosp_lib import *; import fin
warnings.filterwarnings("ignore")
P = "data/processed/"; rng = np.random.default_rng(26)
G0 = gpd.read_parquet(P + "hospitals_master.parquet"); G0 = G0[G0.candidate].reset_index(drop=True)
xy = G0.geometry.to_crs(32636); H = pd.DataFrame(G0.drop(columns="geometry")); H["x"] = xy.x.values; H["y"] = xy.y.values
comp = np.clip(9.0 / (H.ev_chargers_3km + 1), 0.6, 1.6)
H["p_demand"] = H.kwh_vis_2030 + H.kwh_pub_2030 / comp
H["p_pop"] = H.pop_3km.clip(lower=1)
H["blk"] = (H.x // 5000).astype(int) * 10000 + (H.y // 5000).astype(int); blocks = H.blk.unique()
y = np.log(H.ev_kw_3km.values + 22.0); print("hospitals", len(H), "5 km blocks", len(blocks))
def fit(x, yy): return np.polyfit(x, yy, 1)
def cq(res, alpha): n = len(res); k = min(n, int(np.ceil((n + 1) * (1 - alpha)))); return np.sort(np.abs(res))[k - 1]
def experiment(col, alpha, reps=400, spatial=True):
    xv = np.log(H[col].values); cov = []; qs = []; ids = H.blk.values
    for _ in range(reps):
        if spatial:
            perm = rng.permutation(blocks); n = len(perm)
            mtr = np.isin(ids, perm[: n // 2]); mca = np.isin(ids, perm[n // 2: 3 * n // 4]); mte = np.isin(ids, perm[3 * n // 4:])
        else:
            u = rng.random(len(H)); mtr = u < .5; mca = (u >= .5) & (u < .75); mte = u >= .75
        b = fit(xv[mtr], y[mtr]); q = cq(y[mca] - np.polyval(b, xv[mca]), alpha); r = y[mte] - np.polyval(b, xv[mte])
        cov.append((np.abs(r) <= q).mean()); qs.append(q)
    return dict(coverage_mean=float(np.mean(cov)), coverage_sd=float(np.std(cov)), coverage_p05=float(np.percentile(cov, 5)), q_median=float(np.median(qs)))
out = dict(n_sites=len(H), n_blocks=len(blocks), block_km=5)
for col in ("p_demand", "p_pop"):
    out[col] = {}
    for alpha in (0.1, 0.2):
        s = dict(spatial_block=experiment(col, alpha), naive_random=experiment(col, alpha, spatial=False)); out[col][f"alpha{alpha}"] = s
        print(f"{col:9s} target {1 - alpha:.0%}: spatial-block cov {s['spatial_block']['coverage_mean']:.3f} (sd {s['spatial_block']['coverage_sd']:.3f}, p05 {s['spatial_block']['coverage_p05']:.3f}) q={s['spatial_block']['q_median']:.2f} | naive random cov {s['naive_random']['coverage_mean']:.3f}")
K = 5; xv = np.log(H.p_demand.values); perm = rng.permutation(blocks); fold = H.blk.map({b: i % K for i, b in enumerate(perm)}).values; res = np.zeros(len(H)); pr = np.zeros(len(H)); slopes = []
for k in range(K):
    b = fit(xv[fold != k], y[fold != k]); slopes.append(b[0]); pr[fold == k] = np.polyval(b, xv[fold == k]); res[fold == k] = y[fold == k] - pr[fold == k]
r2 = 1 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum(); sp = pd.Series(pr).corr(pd.Series(y), method="spearman")
out.update(oof_r2_log=float(r2), oof_spearman=float(sp), fit_slopes=[float(s) for s in slopes]); print(f"block-CV R2 {r2:.3f}, Spearman {sp:.3f}, slopes {np.round(slopes, 2)}")
Q90, Q80 = cq(res, 0.1), cq(res, 0.2); out.update(q90=float(Q90), q80=float(Q80), mult90=[float(np.exp(-Q90)), float(np.exp(Q90))], mult80=[float(np.exp(-Q80)), float(np.exp(Q80))])
print(f"cross-fitted conformal half-width: q80 {Q80:.2f} q90 {Q90:.2f} -> 90% demand factor x{np.exp(-Q90):.2f}..x{np.exp(Q90):.2f}")
# ---------- NPV vs demand multiplier grid (build 2030, base fleet), per hospital
GRID = np.exp(np.linspace(-3, 3, 13)); NP = {k: [] for k in ("s1", "s2", "s3")}
for m in GRID:
    Pm = dict(A); Pm["demand_mult"] = m; r = fin.evaluate(H, 2030, "base", Pm)
    NP["s1"].append(r.npv_s1.values); NP["s2"].append(r.npv_s2.values); NP["s3"].append(r.npv_s3_host.values)
NP = {k: np.array(v).T for k, v in NP.items()}
def interp(M, mult):
    lm = np.log(GRID); o = np.empty(mult.shape, float)
    for s in range(M.shape[0]): o[s] = np.interp(np.log(mult[s]), lm, M[s])
    return o
i1 = int(np.argmin(abs(np.log(GRID)))); base = fin.evaluate(H, 2030, "base", A); print("consistency at m=1:", float(np.abs(NP["s1"][:, i1] - base.npv_s1.values).max()))
site = pd.DataFrame(dict(cid=H.cid, kwh_2030=H.kwh_2030, d_lo90=H.kwh_2030 * np.exp(-Q90), d_hi90=H.kwh_2030 * np.exp(Q90)))
summ = {}; N = 2000
for st in ("s1", "s2", "s3"):
    M = NP[st]; lo, md, hi = [interp(M, np.full(len(H), f)) for f in (np.exp(-Q90), 1.0, np.exp(Q90))]
    lo8, hi8 = [interp(M, np.full(len(H), f)) for f in (np.exp(-Q80), np.exp(Q80))]
    site[f"npv_{st}_lo"], site[f"npv_{st}_med"], site[f"npv_{st}_hi"] = lo, md, hi
    s = dict(share_npv_pos_lower90=float((lo > 0).mean()), share_npv_pos_median=float((md > 0).mean()), share_npv_pos_upper90=float((hi > 0).mean()), share_npv_pos_upper80=float((hi8 > 0).mean()),
             median_npv_lo=float(np.median(lo)), median_npv_med=float(np.median(md)), median_npv_hi=float(np.median(hi)), n_sites=len(H))
    e = rng.choice(res, size=(len(H), N)); vals = interp(M, np.exp(e)); s["expected_share_npv_pos"] = float((vals > 0).mean()); site[f"p_npv_pos_{st}"] = (vals > 0).mean(1)
    if st in ("s1", "s2"):
        for dep in ("indep", "block_shared"):
            if dep == "indep": e = rng.choice(res, size=(len(H), N))
            else:
                ub = np.unique(H.blk.values); be = rng.choice(res, size=(len(ub), N)); e = be[np.searchsorted(ub, H.blk.values)]
            sc = interp(M, np.exp(e)); rank = (-sc).argsort(0).argsort(0) + 1; pt = (-md).argsort().argsort() + 1; lo5 = np.percentile(sc, 5, 1); hi95 = np.percentile(sc, 95, 1); rr = {}
            for k in (10, 25, 50):
                ptop = (rank <= k).mean(1); top = np.where(pt <= k)[0]; rest = np.where(pt > k)[0]
                rr[f"k{k}"] = dict(n_p_in_topk_ge_0_9=int((ptop[top] >= .9).sum()), n_p_in_topk_ge_0_5=int((ptop[top] >= .5).sum()), mean_p_pointtopk=float(ptop[top].mean()),
                                   n_rank_p95_le_k=int((np.percentile(rank, 95, 1)[top] <= k).sum()), n_interval_nonoverlap_vs_rest=int(sum(lo5[i] > hi95[rest].max() for i in top)), n_outside_with_p_ge_0_2=int((ptop[rest] >= .2).sum()))
                if dep == "indep" and k == 25 and st == "s1": site["p_top25_s1"] = ptop; site["rank_p05_s1"] = np.percentile(rank, 5, 1); site["rank_p95_s1"] = np.percentile(rank, 95, 1); site["rank_pt_s1"] = pt
            s[f"rank_{dep}"] = rr
    summ[st] = s; print(st, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if not k.startswith("rank")})
    if st in ("s1", "s2"): print("   k25 indep", s["rank_indep"]["k25"], "\n   k25 block", s["rank_block_shared"]["k25"], "\n   k10 indep", s["rank_indep"]["k10"])
# also upside_cheap case: share NPV>0 under interval (S2)
Pm = dict(A); Pm.update(st_elas=0.3, capex_mult=0.7); up = {}
for nm, f in (("lo90", np.exp(-Q90)), ("med", 1.0), ("hi90", np.exp(Q90))):
    Pm["demand_mult"] = f; r = fin.evaluate(H, 2030, "high", Pm); up[nm] = dict(share_s1_pos=float((r.npv_s1 > 0).mean()), share_s2_pos=float((r.npv_s2 > 0).mean()))
out["upside_cheap_share_npv_pos"] = up; print("upside_cheap:", up)
out["site_level_base_2030_build"] = summ
out["definitions"] = dict(demand="kwh_2030 per hospital (visitors + catchment), interval = x exp(+-q)", npv="fin.evaluate, build 2030, base fleet, 12-year, S1 operator / S2 operator+host / S3 hospital; demand_mult applied globally")
json.dump(out, open(P + "conformal_demand.json", "w"), indent=1); site.round(3).to_parquet(P + "hospital_rank_uncertainty.parquet"); print("saved")
