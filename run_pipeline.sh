#!/usr/bin/env bash
# Chay lai toan luong RQ1 -> RQ2 -> RQ3 (seed co dinh = 42) va ghi log.
# Dung: bash run_pipeline.sh <xAPI-Edu-Data.csv> <data.csv>
set -e
XAPI="${1:-F:/xAPI-Edu-Data.csv}"; UCI="${2:-C:/Users/Admin/Downloads/data.csv}"
ROOT="$(cd "$(dirname "$0")" && pwd)"
echo "== RQ1 =="; (cd "$ROOT/rq1" && python -I rq1_behavior_personas.py "$XAPI" 3 > run_log.txt 2>&1 && tail -1 run_log.txt)
echo "== RQ2 (weighted) =="; (cd "$ROOT/rq2" && python -I rq2_risk_profiles.py "$UCI" weighted > run_log_weighted.txt 2>&1 && tail -1 run_log_weighted.txt)
echo "== RQ2 (equal) =="; (cd "$ROOT/rq2" && python -I rq2_risk_profiles.py "$UCI" equal > outputs_equal_run_log.txt 2>&1 && tail -1 outputs_equal_run_log.txt)
echo "== RQ2 rules =="; (cd "$ROOT/rq2" && python -I rq2_rules.py > rules_log.txt 2>&1 && tail -2 rules_log.txt)
echo "== RQ3 =="; (cd "$ROOT/rq3" && python -I rq3_rules_engine.py > run_log.txt 2>&1 && tail -1 run_log.txt)
echo "== XONG =="
