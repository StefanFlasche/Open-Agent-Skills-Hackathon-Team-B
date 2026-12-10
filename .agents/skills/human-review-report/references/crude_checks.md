# Crude cross-checks

A crude check is an independent, simple calculation that a reviewer can
redo by hand, which should agree with the rigorous result **qualitatively**:
same direction, same side of the decision threshold, same order of
magnitude. It does not have to match the value. It guards against bugs,
mis-specified inputs, wrong date conventions, unit errors and models that
fit the noise.

Rules:
- Use different and simpler data handling than the model (raw counts,
  weekly totals), so the same error does not affect both.
- Give a range, not a point, and say which way the crude method is biased.
- State the argument in words first, then the numbers.
- Decide in advance what counts as agreement: model value within the crude
  range; or at least the same direction/side of the threshold.
- If they disagree, the review must explain why before the result is used.
  Common reasons: incomplete recent data (crude check uses them, the model
  nowcasts), different reference dates, a structural feature the crude check
  ignores. If no reason is found, suspect the model.

## Catalogue

| Model result | Crude check | Argument | Bias of the crude check |
|---|---|---|---|
| Rt / R0 | Week-on-week ratio of cases → r = ln(ratio)/7 → R between 1 + r·Tg and exp(r·Tg) | For a gamma GI with mean Tg and shape k ≥ 1, R = (1 + r·Tg/k)^k, which lies between these bounds (Wallinga-Lipsitch) | Lags the model by about a week; recent weeks biased low unless the last ~95th percentile of the reporting delay is excluded; changes in testing appear as changes in R |
| Doubling time / growth rate | Days for weekly cases to double; log-linear fit by eye | Direct | Weekday and reporting effects |
| Projection over weeks | Continue the current weekly ratio; also R = 1 (flat) as a floor | A model that projects faster than constant growth needs a reason (rising R); one that projects slower needs depletion or interventions | Ignores depletion and interventions |
| Final size / attack rate | Cumulative cases / population, divided by ascertainment; final-size bound z = 1 − exp(−R0 z) | Upper bound for homogeneous mixing | Heterogeneity lowers it |
| CFR | Naive deaths / cases (lower), (deaths + unresolved) / cases (upper), deaths / (deaths + recovered), mature cohort | Any estimate must lie between the naive lower and the all-unresolved-die upper bound | Naive biased low in growing epidemics; resolved-case biased high if deaths resolve faster |
| Hospital or ICU demand | Current admissions × weekly ratio × length of stay / 7 | Little's law: occupancy = admission rate × mean stay | Changing stay or admission policy |
| Intervention effect | Growth rate in a window before vs after the intervention plus the delay to the data (incubation, + reporting for report dates); compare with an area or group without it | Effect must show in the data after the lag | Other changes at the same time; testing; depletion; regression to the mean |
| Vaccine effectiveness | Screening method: VE ≈ 1 − [PCV/(1−PCV)] / [PPV/(1−PPV)] (PCV share of cases vaccinated, PPV coverage) | Farrington | Confounding by age, exposure, timing |
| Delay distribution | Median and 90th percentile of raw delays among cases with onset more than the max delay ago | Not truncated in that subset | Older period may differ |
| Serial interval / GI | Median days between onset in infector and infectee in raw pairs | Direct | Ignores truncation and negative intervals |
| Number of infections | Cases / plausible range of ascertainment; seroprevalence × population | Bounds | Ascertainment unknown |

## Writing the argument

Good (illustrative numbers): "Cases with onset in week 2 (600) were 2.0
times those of week 1 (300), a growth rate of ln(2)/7 = 0.099 per day and a
doubling time of 7 days. With a mean generation interval of 5 days, R must
lie between 1 + 0.099 × 5 = 1.50 and exp(0.099 × 5) = 1.64. The model's
mean Rt over these two weeks was 1.55: within the crude range."

Not enough: "The crude estimate is similar."

## Bundled implementation
`scripts/crude_checks.R` implements the Rt, CFR and before-after checks and
writes the comparison table. For other quantities, do the arithmetic
explicitly in the review (a small table with the numbers used).
