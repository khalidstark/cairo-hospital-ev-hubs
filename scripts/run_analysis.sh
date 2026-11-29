#!/bin/bash
# Re-run the whole analysis after data steps (01-05) are done. Run from repo root.
set -e
PY=./.venv/bin/python
$PY scripts/06_demand.py > data/processed/log_06.txt
$PY scripts/07_queueing.py > data/processed/log_07.txt
$PY scripts/08_dispatch_lp.py > data/processed/log_08.txt
$PY scripts/09_milp.py > data/processed/log_09.txt
$PY scripts/10_sensitivity.py > data/processed/log_10.txt 2>/dev/null
$PY scripts/11_unit_economics.py > data/processed/log_11.txt
$PY scripts/12_export_web.py > data/processed/log_12.txt 2>/dev/null
$PY scripts/13_meta.py
