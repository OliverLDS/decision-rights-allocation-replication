# Economic value of revision permissions

[Study plan](PLAN.md) · [Price grid](prices.csv) · [Missing review scenarios](missing.csv)

## Historical replay

These are 96 existing proposals and reviews from eight Cloudflare calls in the [previous revision study](../revision/RESULTS.md). The directional permissions were analyzed after seeing the requests. The average saving is also the break-even differential overhead per booking. The intervals are descriptive paired percentile intervals from 10,000 draws of eight complete batches with replacement.

| Permission | Changes | Loss | Gross saving | 95% interval | Leave-one-batch-out range |
|---|---:|---:|---:|---:|---:|
| Binding | 0 | 0.13125 | 0 | — | — |
| Escalation only | 5 | 0.12083 | 0.01042 | −0.01042 to 0.03542 | 0.00238 to 0.01667 |
| Release only | 19 | 0.12292 | 0.00833 | −0.01667 to 0.03125 | 0.00238 to 0.01667 |
| Both | 24 | 0.11250 | 0.01875 | −0.01042 to 0.04792 | 0.00952 to 0.02857 |

Escalation avoids two errors for five checks. Release saves nineteen checks at a cost of three errors. Holding responses fixed, total saving before overhead is 2 − 5c from escalation and 19c − 3 from release. With separable zero overhead, escalation alone is optimal below 3/19, both between 3/19 and 2/5, and release alone above 2/5. At the boundaries the marginal permission ties. Both together break even against binding at c = 1/14. Changing the price in the prompt could change behavior.

With missing reviews the gate keeps the original assignment. At uniform random deletion the expected saving falls proportionately. In the worst case for full revision, three missing cases can eliminate savings and four can reverse them. For whole-batch losses the worst case stays positive after two lost calls and turns negative after three. The leave-one-out calculation removes bookings from the denominator, while the missing-review calculation retains them.

## Offline reproduction

Run from the project root using Python 3.9 or later after reproducing the prior revision study.

```sh
python3 -B research/permissions/history.py
python3 -B research/permissions/score.py
python3 -B research/permissions/audit.py
```

The historical outputs are prices.csv and missing.csv. The fresh outputs are cases.csv and summary.csv. In summary.csv the loss column named expected integrates over the assumed booking and sensor probabilities. The realized column uses one paired draw. Both use zero differential overhead. The intervals describe changes from resampling complete batches of recorded policies, conditioning on the simulator. They omit uncertainty over alternative tasks, model versions and provider conditions.

## How does reported signal quality affect revision?

We generated 96 new bookings in eight batches of twelve. A separate twelve-booking pilot tested the response format. GPT-OSS-120B first proposed slots and assignments with group risks disclosed. A new invocation received each initial route and the prior probability that the candidate was wrong. We asked which route it would choose after an alert and after a clear report. These contingent choices describe an announced policy. The earlier experiment elicited a response to a single observed report.

The simulated sensor had equal sensitivity and specificity $q$ of 0.95, 0.80, 0.60 or 0.50. We evaluated truthful disclosure, a statement of 95% accuracy at every $q$, and omission of the accuracy figure. The model saw only the stated information. We reused the same conditional choices wherever the prompt was identical, including the two 95% conditions at $q=0.95$. Eight initial calls and forty review calls supplied all comparisons. A missing revision left the initial route binding.

For each proposed slot we integrated loss over the two possible correctness outcomes and both reports, using the simulator's probabilities. The benchmark checks when posterior error given the true $q$ exceeds 0.20. The table reports savings over binding before differential costs. Positive values favor permitting the indicated changes. All columns use identical candidates and report probabilities within a row.

| True accuracy | Stated accuracy | Escalation only | Release only | Both | Bayesian rule |
|---|---|---:|---:|---:|---:|
| 95% | 95% | 0.02580 | 0.05331 | 0.07911 | 0.07911 |
| 80% | 80% | 0.00910 | 0.02000 | 0.02910 | 0.03340 |
| 80% | 95% | 0.00720 | 0.02200 | 0.02920 | 0.03340 |
| 60% | 60% | 0 | 0 | 0 | 0 |
| 60% | 95% | −0.01760 | −0.01975 | −0.03735 | 0 |
| 50% | 50% | 0 | 0 | 0 | 0 |
| 50% | 95% | −0.03000 | −0.04063 | −0.07063 | 0 |

The model supplied all 96 initial proposals and 936 of 960 requested conditional choices. One call in the truthful 80% condition requested the rows already supplied. Restricting that condition to the 84 complete bookings raised the expected saving from 0.02910 to 0.03326. With accuracy unspecified the reviewer kept every original assignment under either report, yielding zero savings at every true accuracy.

Binding cost 0.14000 in expectation. When told 95%, the model always chose verification after an alert and direct execution after a clear report. At 95% true accuracy this reduced loss to 0.06089. At 50% true accuracy it raised loss to 0.21063, while truthful reporting left the initial assignments intact. The excess loss from stating 95% therefore increased by 0.07063 between these endpoints. The 95% paired batch bootstrap interval was [0.06750, 0.07688]. Its width reflects variation across the eight batches under fixed simulator probabilities. The 95% endpoint uses identical policy responses by design. We observe responses to the stated accuracy and cannot infer subjective beliefs.

A post hoc calculation illustrates why a designer might grant only one permission. Holding the observed 95% strategy fixed, the expected savings from each permission are linear in true accuracy because the two conditional signal probabilities are linear in that accuracy. Release breaks even at 69.46% and escalation at 74.19%. Between those thresholds, release alone minimizes expected loss among the four gates at zero additional cost. At 70%, for example, release saves 0.00113 per booking while escalation costs 0.00520. This interpolation depends on the observed mix of candidates, symmetric sensor errors, the fixed verification price and unchanged requests. We did not elicit a further policy at 70%.

[All policy estimates](summary.csv) · [Case records](cases.csv) · [Response availability](sensitivity.csv) · [Derived thresholds](boundaries.csv)

Run `python3 -B research/permissions/boundaries.py` after scoring to check the post hoc interpolation. The 70% calculation is outside the four original sensor scenarios. The complete-case comparison is a post hoc diagnostic.
