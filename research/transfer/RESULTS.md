# Fixed policy sensitivity and reviewer transfer

## Stage 3B

The 65,340 rows in economics.csv are scenarios on the existing 96 bookings. All rows freeze the stated-95 strategy and initial assignments. FL, FH, OL, OH receive relative weights 1/1/1/1, 4/3/2/1 or 1/2/3/4. Sensitivity and specificity independently range from .50 to 1 by .05. Verification costs .05 through .50 by .05. Error costs .5, 1 or 2. Any revision option pays overhead once per booking at 0, .01, .025, .05, .075 or .10. Binding pays none. The CSV retains ties within 1e-10. Grid frequencies have no population interpretation.

In mass.csv let A, B denote the unconditional masses of wrong and correct direct proposals and C, D the corresponding masses assigned to verification. With sensitivity s, specificity t, price c and error cost d, gross gains are A s (d−c) − B (1−t)c for escalation and D t c − C (1−s)(d−c) for release. Add both gains for unrestricted revision. Compare each net gain to zero. At unit error cost, .20 verification and equal group weights, sensitivity/specificity of .90/.60 favors release (.02375 gross) and .60/.90 favors escalation (.01000 gross). Both favor binding at .025 overhead. See [the six panels](permissions.pdf). These comparative statics cannot predict how requests would change if prices were disclosed.

## Stages 4A and 4B

[Plan and amendments](PLAN.md). Read comparison.csv by actual quality, statement and mode. Positive gain means lower expected loss under full revision. Columns prefixed draw_ use the paired simulated states. Optimal branches count ties as correct among complete pairs only. Missing proposals force verification and missing revisions retain assignment. Blank calls are observed failures. Uncollected cells are absent.

| Mode at stated 95% | Valid proposals | Complete review pairs | Binding loss | Gain at true 95% | Gain at true 50% |
|---|---:|---:|---:|---:|---:|
| gpt (Stage 3) | 96 | 96 | .14000 | .0791125 | −.070625 |
| common (Nemotron on GPT proposals) | 96 | 48 | .14000 | .0388375 | −.036875 |
| long (Nemotron proposals, 48 per call) | 0 | 0 | .20000 | 0 | 0 |
| short (Nemotron proposals, 12 per call) | 84 | 48 | .14750 | .034525 | −.046250 |

GPT supplied 936/960 branch decisions. Nemotron supplied 96/960 on common inputs. Nine calls exhausted the length allowance. The first common block and second short-proposal review block followed the sensor on all 48 decisions each. Among completed rows alone their gains were .077675 and .06905 at 95%, and −.07375 and −.09250 at 50%. The counterfactuals reuse the same branches. No evidence about responses to omitted quality is available from the long common calls. The proposed second new family remains unavailable. Provider, format and batch size confound model comparisons.

### Stage 4B continuation, December 28

We kept the two 48-row calls at 95% and the first 48-row unspecified call. The latter reached the length limit. Of the remaining 28 twelve-row batches, three contained no valid proposals and required verification throughout. The other 25 calls cost zero. Seventeen returned all 12 pairs and eight stopped at the length limit with empty output. The resulting coverage was 204/300 (68%) on newly requested pairs and 252/420 (60%) across all five statements on eligible proposals. Each pair contains the requested routes for both reports. See [coverage by original batch](coverage.csv). Repeated source names denote a single 48-row call.

| Statement | Complete pairs out of 84 | Follow report | Retain both | Expected gain per booking at truthful quality |
|---|---:|---:|---:|---:|
| 95% | 48 | 48 | 0 | .034525 |
| 80% | 84 | 42 | 42 | .023100 |
| 60% | 72 | 0 | 72 | 0 |
| 50% | 36 | 0 | 36 | 0 |
| Unspecified | 12 | 0 | 12 | No statement |

Gains include all 96 bookings, including 12 forced checks. With unspecified quality, retaining the route on the 12 answered cases and defaulting on the others gave zero gain under all four true signal laws. At 80% the complete responses matched the optimal decisions under the simulated law on all 168 branches. The continuation varies batch size together with label, time and cases. The observed completion rate cannot identify a causal effect of shortening prompts.

## Stage 4C

The combined 120-row observed prompt was blank. In presentation.csv, the four short calls compare the same 12 bookings under two statements using the realized 80% sensor. All 12 matching branches agree in each condition. With a 95% statement both formats follow the sensor and cost .05 per booking on these draws. With accuracy unspecified both retain the original route and cost .10. The two statements share cases. Perfect agreement in this recovery pilot cannot establish format equivalence.

## Post hoc bounds for missing reviews

[Completion ranges](bounds.csv) hold the 95% statement fixed. Keep all observed responses, the 96 original assignments and any forced verification for an invalid proposal. For each eligible missing review, enumerate DD, DC, CD and CC in alert/clear order. Compute expected savings under both true sensor laws, then take the difference within each pair. Because there are no cross-case constraints and the objective is additive, the sum of casewise minima and maxima gives sharp bounds for each estimand separately. The difference uses the same decisions at both endpoints. Subtracting separately optimized endpoints would permit inconsistent choices.

| Proposal source and reviewer | Missing among eligible | Saving at 95% | Saving at 50% | Saving at 95% less saving at 50% |
|---|---:|---:|---:|---:|
| GPT-OSS / GPT-OSS | 0/96 | .07911 | −.07063 | .14974 |
| GPT-OSS / Nemotron | 48/96 | [−.06894, .07911] | [−.10438, −.03688] | [.00169, .14974] |
| Nemotron / Nemotron | 36/84 | [−.06074, .06042] | [−.11563, −.04625] | [.02019, .14136] |

All gains use 96 bookings. The lower accuracy reduces revision value for every completion. Nemotron's gain at high accuracy can change sign. The primary workflow retains the initial assignment on missing reviews, which fixes the default estimates in comparison.csv. The bounds do not describe sampling uncertainty, unobserved proposals or new model families. Run bounds.py after analyze.py and before audit.py.
