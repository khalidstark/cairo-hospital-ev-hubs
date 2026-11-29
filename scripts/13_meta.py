"""web/data/meta.json: headline numbers + assumptions for the app (computed from outputs)."""
import sys,json; sys.path.insert(0,"scripts")
import numpy as np, pandas as pd
from hosp_lib import A
M=json.load(open("data/processed/milp_results.json")); S=json.load(open("web/data/sensitivity.json")); U=json.load(open("web/data/unit_economics.json"))
E=pd.read_parquet("data/processed/eval_base.parquet") if False else None
meta=dict(
 title="Hospital EV Hubs, Greater Cairo",
 universe=dict(osm_hospital_campuses=234,overture_added=620,candidates=515),
 cases={"base":"Base: sibling fleet path (11,100 EVs in 2026, 52,000 in 2030, 159,000 in 2035), station build-out elasticity 0.6, capex as modelled",
        "upside":"Upside: EV adoption growth doubled (high) and stations grow slower (elasticity 0.3)",
        "upside_cheap":"Upside + capex -30%",
        "chargers_only_base":"Base without canopy","chargers_only_upside_cheap":"Upside + capex -30%, no canopy"},
 structures={"s1":"Operator-owned (operator funds chargers + canopy, pays host 10% of margin, sells surplus PV to host)",
             "s2":"Host-financed canopy via PPA (host owns canopy, operator owns chargers; PPA = 85% of host tariff)",
             "s3":"Hospital-owned, operator management fee (15% of gross charging revenue)"},
 breakeven_kwh_day=U["breakeven"],
 milp={c:{k:dict(n=v["n"],npv=v.get("npv"),capex=v["capex"],gap=v["gap"]) for k,v in M[c]["budgets"].items()} for c in M},
 baselines={c:M[c]["baselines"] for c in M},
 assumptions={k:v for k,v in A.items() if not isinstance(v,dict)},
 verdict=["EV-led hospital hubs do not pay in the base case under any of the three structures: the best portfolio NPV is zero because no site clears 12 years at 14% (operator) or 10% (host).",
          "Break-even needs about 820 kWh/day per hub with chargers only (about 1,430 with a 100 kWp canopy at USD 850/kWp); the median modelled hospital reaches 240 kWh/day by 2035.",
          "Hospital visitors are only ~12% of modelled kWh; the hub sells to the catchment public, so a hospital is a host site (parking, grid, security), not a captive customer.",
          "The canopy is the weakest asset (USD 850/kWp loses at every tested hospital tariff over 12 years); rooftop PV at ~USD 550/kWp is positive over 25 years at EGP 2.79/kWh.",
          "A hub becomes investable when three things coincide: EV adoption on the high path, slower station build-out, and capex about 30% lower; then host-financed canopy (S2) is the best structure."]
)
json.dump(meta,open("web/data/meta.json","w"),default=float)
