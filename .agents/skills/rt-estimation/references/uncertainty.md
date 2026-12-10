# Uncertainty in Rt

## Sources and how to handle them

| Source | Handled by | In the bundled scripts |
|---|---|---|
| Poisson noise in cases | posterior (Cori), sampling distribution (growth), multinomial allocation (Wallinga-Teunis) | yes |
| Overdispersion (clustering, reporting batches, weekdays) | quasi-likelihood φ in Cori and Wallinga-Teunis, quasi-Poisson in growth | yes (default; `--overdispersion none` turns it off) |
| GI or SI parameters | draw parameters from their fitted distribution (MVN on the fitting scale) or from literature mean and SD with standard errors | yes |
| Choice of GI distribution | rerun with the second-best family or a literature GI; report if Rt changes | manual: rerun with `--gi` |
| Reporting delay parameters | parameter draws | yes |
| Nowcast of unreported cases | negative binomial draws | yes |
| Case status (suspected, positivity) | each row counted with probability = weight | yes (`--weight-col`) |
| Missing onset dates | imputed per draw | yes |
| Imported cases | counted in infectiousness, not as offspring | yes (`--imported-col`) |
| Changes in ascertainment, testing, case definition | not in the intervals: run `check_ascertainment.R` and report its flags | checked, not propagated |
| Reporting delay changing over time | stability warning; rerun with recent delay; growth by report date as a nowcast-free check | checked |
| Incubation parameters (Rt by infection date) | parameter draws | yes |
| Method choice | run more than one method | yes |
| Structural model assumptions (homogeneous mixing, constant R in window) | sensitivity analysis (window length, strata) | manual: `--window` |

## Propagation recipe (language neutral)

```
for k in 1..N (N ≥ 500 for reporting, 100–200 while exploring):
    θ_GI  ← draw GI parameters
    θ_rep ← draw reporting-delay parameters
    cases ← impute missing dates, keep each row with probability = weight
    N_t   ← nowcast(cases, θ_rep)
    w     ← discretise(θ_GI)
    R[k,t] ← one draw from each method given (N_t, w)
report quantiles 2.5, 25, 50, 75, 97.5 % of R[,t] and P(R[,t] > 1)
```

Draw once per method per k (not the posterior mean) so the intervals combine
data and parameter uncertainty.

## Ascertainment checks (`check_ascertainment.R`)

Flags, per week of onset (or test) and over the last 4 complete weeks:
- number tested changes by more than ×1.5 week on week, or in the last week
  against the 3 before: testing changed, so counts can change without
  transmission changing
- positivity above 20%: testing is likely missing cases; if the number tested
  cannot grow, case counts understate growth and Rt is pulled towards 1
- share of alerts investigated or validated changes by more than 10
  percentage points: case finding changed
- more than 20% of recent suspected cases untested: recent counts depend on
  the positivity assumed for them

Interpretation: positivity rising while the number tested stays flat is what
real growth looks like when most people tested have other illnesses. It is
also what a testing ceiling looks like. Look at untested alerts and waiting
times to tell them apart.

## Checking the method itself

`scripts/validate.R` simulates outbreaks with known Rt and reports the 95%
coverage and bias of each method (results in `methods.md`). Run it after
changing any script; coverage of the renewal methods should stay ≥ 0.85.

## What to report

- Median and 95% interval (credible interval for Bayesian methods, otherwise
  "uncertainty interval"); also 50% for plots.
- P(R > 1): more useful for decisions than an interval.
- Date convention and lag (infection, onset or report date).
- Completeness of each estimate and the reliability cut-off (default 80%).
- What the interval does not include (ascertainment changes, GI family).

Wording:
- "Rt for cases with onset around <date> (infections about one incubation
  period earlier) was <median> (95% interval <lo>–<hi>); the probability
  that it was above 1 is <P>."
- Avoid "Rt is now X" when the latest reliable estimate is a week old: say
  for which date it holds.
- Intervals that look very narrow with large case counts mainly show that
  random noise is small. Systematic errors (GI, reporting) dominate: say so.
