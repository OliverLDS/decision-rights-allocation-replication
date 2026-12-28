# Comparing allocators on frozen candidate actions

## Replay of the disclosure study

Each row in replay.csv keeps the model's proposed slot and the simulated live state fixed. The learned rule estimates first-slot disappearance from the earlier 48 Cloudflare calibration bookings (12 per group). It uses only the proposed slot, group and cached times at test time. The rates for FL, FH, OL and OH are 0/12, 0/12, 2/12 and 10/12. For a first-eligible candidate, the error estimate is the removal frequency. For the next eligible slot it is one minus that frequency. A later slot costs one with certainty. The rule verifies at estimated error of 0.20 or higher. Its historical outcome data constitute an information advantage over a model with no calibration examples in its prompt. This comparison matches inputs at decision time.

| Information given to model | Model | Historically calibrated rule | Informed group threshold | Informed candidate-specific rule |
|---|---:|---:|---:|---:|
| Probabilities withheld | 0.5021 | 0.2125 | 0.2979 | 0.1583 |
| Probabilities disclosed | 0.1313 | 0.1646 | 0.1313 | 0.1313 |

All entries are mean realized losses on the same 96 cases per row. Both informed benchmarks use true group probabilities. The group threshold ignores the slot. The fresh test follows up the difference between the two informed benchmarks when the candidates came from the withheld condition.

## Reproduce

From the repository root run `python3 -B research/allocation/replay.py`, `python3 -B research/allocation/fresh.py score` and `python3 -B research/allocation/audit.py`. Scoring uses saved responses. See the [fresh protocol](PLAN.md) for treatment construction, missing data and the primary contrast.

## Fresh test

We next varied execution difficulty within each risk group on 48 fresh bookings. Half required converting a customer-clock minimum to schedule time and excluding a blocked slot. GPT-OSS-120B proposed all 48 candidates. A second call per batch asked the same model to route those candidates without changing them. Both external rules received the same inputs. Only one of four routing calls returned decisions. The other three reached the generation limit. Under the prespecified common verification default, the model, the group rule and the candidate-specific rule each cost 0.2167 per booking. Their realized loss differences were zero in all four batches. This tie provides little evidence about model routing because the default determined 36 assignments.

As an additional deployment comparison, we let the external rules route all available candidates even when the model router was silent. Mean loss was 0.2875 for the group rule and 0.1875 for the candidate-specific rule. The latter's advantage was 0.0667 per simple booking and 0.1333 per difficult booking. These estimates exclude routing overhead and depend on known simulator probabilities. With one usable routing batch, the experiment leaves open whether the model detects difficult cases well enough to justify self-allocation.

Mean direct-candidate error was 0.50 in each difficulty stratum. The common-default losses were 0.2500 for simple and 0.1833 for difficult bookings. These 24-case subgroup means include fallback assignments.
