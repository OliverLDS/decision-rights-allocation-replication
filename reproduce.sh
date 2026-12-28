#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset BOOKING_SENSITIVITY
python3 -B research/illustration.py
python3 -B research/pilot/analyze.py
python3 -B research/pilot/policy_value.py
for script in evaluate mechanisms analytics offline test_booking report; do
  python3 -B "research/booking/$script.py"
done
for service in '' cloudflare; do
  (
    cd research/holdout
    export BOOKING_SENSITIVITY="$service"
    python3 -B score.py
    Rscript --vanilla audit.R
    for script in sensitivity guard summary independent check; do
      python3 -B "$script.py"
    done
  )
done
python3 -B research/holdout/compare.py
python3 -B research/disclosure/study.py score
python3 -B research/disclosure/audit.py
python3 -B research/allocation/replay.py
python3 -B research/allocation/fresh.py score
python3 -B research/allocation/audit.py
python3 -B research/revision/revision.py
python3 -B research/revision/audit.py
python3 -B research/permissions/history.py
python3 -B research/permissions/score.py
python3 -B research/permissions/audit.py
python3 -B research/permissions/boundaries.py
python3 -B research/transfer/economics.py
Rscript --vanilla research/transfer/phase.R
python3 -B research/transfer/analyze.py
python3 -B research/transfer/bounds.py
python3 -B research/transfer/audit.py
python3 -B research/result_tables.py
