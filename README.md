# Decision-rights allocation replication

Reproduce the four manuscript tables and the paired risk-disclosure comparison using Python 3.9 or later and R with jsonlite. Run `sh reproduce.sh` from the package root. The script works offline and writes the four Markdown tables under tables/.

The numerical illustration uses quadrature. The exploratory booking table starts from the supplied case scores, prices and missing-answer bounds. The two holdout tables start from saved model responses and generated live availability. The disclosure study replays paired responses on 96 fresh synthetic bookings. Its audit independently reconstructs the two total losses. For additional simulator and instrument results, run `python3 -B research/booking/evaluate.py`, `python3 -B research/booking/mechanisms.py` and `python3 -B research/booking/instrument.py`.

The held-out comparison uses the same 192 bookings for both providers. Blank model replies remain part of the study. Exact verification costs 0.20 loss units and a wrong direct booking costs one.
