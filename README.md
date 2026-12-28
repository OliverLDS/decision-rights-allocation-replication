# Decision-rights allocation replication

This repository reproduces numerical results for *Decision-Rights Allocation: A Governance-Centric Perspective on LLM-Enabled Agentic Systems*. It contains synthetic cases, saved responses, simulation code and offline scoring. The paper studies when separate allocation and revision rights reduce expected loss.

## Run offline

Use Python 3.9 or later with the standard library, R with jsonlite, and a POSIX shell. From the repository root run

```sh
sh reproduce.sh
```

Keep Python assertions enabled. The script rewrites derived files in place and stops on a failed check. Run in a fresh clone to preserve local edits. No API key, model download or benchmark installation is required. PDF metadata can change when the figure is regenerated.

## Find a result

| Paper location | Generated results |
|---|---|
| Section 5, Table 2 | [Selection illustration](tables/sensitivity.md), [booking losses](research/booking/baseline.csv), [mechanism simulations](research/booking/mechanisms.csv) |
| Section 7.1, Tables 4–5 | [Nemotron](tables/holdout.md) and [GPT-OSS](tables/holdout_cloudflare.md) on the same 192 test cases |
| Sections 7.2–7.3 | [Disclosure protocol](research/disclosure/PLAN.md), [fixed-candidate replay and difficulty comparison](research/allocation/RESULTS.md) |
| Section 7.4, Table 6 | [Observed revision](tables/observed.md), [paired cases](research/revision/paired.csv) |
| Sections 7.5–7.6, Table 7 | [Signal reliability](tables/reliability.md), [thresholds](research/permissions/boundaries.csv) and [policy comparisons](research/permissions/RESULTS.md) |
| Section 7.6, Figure 1 | [Permission regions](research/transfer/permissions.pdf) and [65,340 fixed-strategy scenarios](research/transfer/economics.csv) |
| Section 7.7 | [Reviewer transfer](research/transfer/RESULTS.md), [batch coverage](research/transfer/coverage.csv) and [missing-review bounds](research/transfer/bounds.csv) |
| Appendix B, Table 8 | [Instrument checks](tables/formats.md) and [inventory pilot](research/pilot/summary.csv) |
| Appendix C, Table 9 | [Exploratory booking replay](tables/booking.md) |

Tables 1 and 3 describe design choices and sample reuse. The other seven tables are generated under tables/. The exploratory booking replay starts from recorded parsed decisions. The instrument uses the 64 local format checks and the initial eight four-item control calls in free3.jsonl. Preserved failed responses contribute to workflow outcomes under the specified defaults.

## Interpretation

A wrong direct booking costs one and an exact check costs 0.20 in the main simulation. A missing proposal forces verification. A missing review retains the assignment. The reliability study reuses contingent choices across simulated sensor laws. Its 12 scenarios per booking are dependent. Positive revision savings mean lower loss than binding. The logical ranges vary missing reviews while holding each choice fixed across true sensor laws. They are distinct from batch bootstrap intervals.

The tests check scoring and reproducibility on synthetic tasks. They do not establish real-world intervention rates, model rankings or the causal effect of batch size.
