#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset BOOKING_SENSITIVITY
python3 -B research/illustration.py
python3 -B research/booking/report.py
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
