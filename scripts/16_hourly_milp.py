"""Re-run the hospital portfolio MILP (09_milp.solve, unchanged) with hourly-demand economics: charger counts from the M(t)/M/c queue
target (P(wait in worst hour) <= 20%) and per-hospital PV coincidence, versus the original model (F).
Cases: base (all NPVs negative: MILP builds nothing for v_s1/v_s2/v_s3, so the coverage objective is the informative row),
upside_cheap (fast adoption + slow station build-out + capex -30%, the only case with positive NPVs), chargers_only_upside_cheap.
Cross-evaluation: portfolio chosen under F, valued with the H cash flows (how much does ignoring hourly demand cost?).
Outputs: data/processed/hourly_milp.json
"""
import sys, json, importlib.util, warnings; sys.path.insert(0, "scripts")
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
import hourly_fin as hf
from hosp_lib import *
spec = importlib.util.spec_from_file_location("milp09", "scripts/09_milp.py"); M9 = importlib.util.module_from_spec(spec); spec.loader.exec_module(M9)   # 09 guards its main block
H = M9.H; YEARS = M9.YEARS; print("profile source:", hf.SRC, "hospitals", len(H))
def table(variant, P, scen):
    ev = []
    for y in YEARS:
        r = hf.evaluate(variant, H, y, scen, P); r["cid"] = H.cid.values; r["i"] = np.arange(len(H))
        r["v_s1"] = r.npv_s1 / (1 + P["disc_op"]) ** (y - 2026); r["v_s2"] = r.npv_s2_op / (1 + P["disc_op"]) ** (y - 2026) + r.npv_s2_host / (1 + P["disc_host"]) ** (y - 2026); r["v_s3"] = r.npv_s3_host / (1 + P["disc_host"]) ** (y - 2026)
        ev.append(r)
    return pd.concat(ev, ignore_index=True)
CASES = {k: M9.CASES[k] for k in ("base", "upside_cheap", "chargers_only_upside_cheap")}
out = {"profile_source": hf.SRC}
for cname, (ov, scen) in CASES.items():
    P = dict(A); P.update(ov); Es = {v: table(v, P, scen) for v in ("F", "FQ", "H")}; out[cname] = {}
    for v, E in Es.items(): out[cname][f"mean_capex_{v}"] = float(E[E.year == 2030].capex.mean()); out[cname][f"mean_dc_{v}"] = float(E[E.year == 2030].n_dc.mean()); out[cname][f"mean_ac_{v}"] = float(E[E.year == 2030].n_ac.mean())
    kwh = hub_demand(H, 2032, scen, P)["kwh"].values; sols = {}
    for obj in ("v_s1", "v_s2", "cov"):
        for B in (4e6, 8e6):
            for v, E in Es.items():
                r = M9.solve(E, obj, B, tl=60, kwh=kwh); sols[(v, obj, B)] = r
                Ei = E.set_index(["i", "year"]); npv2 = float(sum(Ei.loc[(i, y), "v_s2"] for i, y in r["sel"])) if len(r["sel"]) else 0.0; npv1 = float(sum(Ei.loc[(i, y), "v_s1"] for i, y in r["sel"])) if len(r["sel"]) else 0.0
                bl = {}
                if obj != "cov":
                    for bn, order in (("by_demand_2030", np.argsort(-H.kwh_2030.values)), ("by_pop", np.argsort(-H.pop_3km.values))):
                        bb = max((M9.greedy(E, order, obj, B, y) for y in YEARS), key=lambda d: d["obj"]); bl[bn] = dict(npv=bb["obj"], n=len(bb["sel"]))
                out[cname][f"{obj}|{int(B / 1e6)}|{v}"] = dict(n=len(r["sel"]), obj=r["obj"], capex=r["capex"], gap=r["gap"], bound=r["bound"], sec=round(r["sec"], 1), npv_s1=npv1, npv_s2=npv2, baselines=bl, sel=[(int(H.cid[i]), y) for i, y in r["sel"]])
                print(cname, obj, int(B / 1e6), v, "n", len(r["sel"]), "obj", round(r["obj"] / (1e6 if obj != "cov" else 1), 3), "capex", round(r["capex"] / 1e6, 2), "gap", None if r["gap"] is None else round(r["gap"], 4), flush=True)
            # cross-evaluation: F-optimal portfolio valued with H cash flows
            if obj != "cov":
                EH = Es["H"].set_index(["i", "year"]); selF = sols[("F", obj, B)]["sel"]
                out[cname][f"cross|{obj}|{int(B / 1e6)}"] = dict(F_portfolio_under_H=float(sum(EH.loc[(i, y), obj] for i, y in selF)) if len(selF) else 0.0, H_optimal=float(sols[("H", obj, B)]["obj"]), F_portfolio_under_F=float(sols[("F", obj, B)]["obj"]))
                print("   cross", out[cname][f"cross|{obj}|{int(B / 1e6)}"], flush=True)
    # ranking effect inside the case (2030 build)
    rF = hf.evaluate("F", H, 2030, scen, P); rH = hf.evaluate("H", H, 2030, scen, P)
    out[cname]["rank_2030"] = dict(spearman_s1=float(rF.npv_s1.corr(rH.npv_s1, method="spearman")), top25_overlap_s1=int(len(set(rF.npv_s1.nlargest(25).index) & set(rH.npv_s1.nlargest(25).index))), share_pos_s1=dict(F=float((rF.npv_s1 > 0).mean()), H=float((rH.npv_s1 > 0).mean())), share_pos_s2=dict(F=float((rF.npv_s2 > 0).mean()), H=float((rH.npv_s2 > 0).mean())))
hf.save_tables(); json.dump(out, open("data/processed/hourly_milp.json", "w"), default=float, indent=1); print("saved")
