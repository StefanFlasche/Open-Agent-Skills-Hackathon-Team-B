# Reporting uncertainty

## What every result needs
- Central value (median for skewed outputs) and a 95% interval; 50%
  interval for plots.
- What kind of interval: credible (Bayesian), confidence (frequentist),
  uncertainty (simulation-based, mixed), prediction (includes noise of
  future observations).
- What the interval includes and, as important, what it does not (the
  register rows marked "sensitivity", "scenario" or "limitation").
- Probabilities for decisions: P(R > 1), P(cases exceed capacity), not only
  intervals.
- The main drivers (top PRCC / variance shares) and whether the conclusion
  survives the sensitivity analyses.
- Number of draws and any convergence diagnostics.

## Wording
- "We estimate X was <median> (95% uncertainty interval <lo>-<hi>). This
  includes uncertainty in <list>. It does not include <list>; varying
  <assumption> between <a> and <b> changed the estimate to <range>, so the
  conclusion that <...> holds / depends on <assumption>."
- Use "about" and round to the precision the interval supports: 1.35
  (1.29-1.40), not 1.3462 (1.2918-1.4020).
- Avoid "the model shows" for scenario results: "if contacts fall by 30%,
  the model projects ...".
- Very narrow intervals with large data usually mean random error is small,
  not that the result is right: systematic error (ascertainment, model
  structure) then dominates. Say so.

## Plots
- Fan charts (50% and 95% bands) for trajectories; mark where data end and
  projection begins, and where estimates rely on nowcasting.
- Tornado plots for one-way sensitivity; bar chart of PRCC or variance
  shares for global sensitivity.
- For model comparison, plot the models' intervals side by side, not only
  the pooled one.

## Checking calibration
An interval is only as good as its coverage.
- Simulation recovery: simulate data from the model with known parameters,
  refit, and count how often the 95% interval contains the truth (should be
  ~95%; ≥ 85% acceptable for approximate methods; report it).
- Posterior / bootstrap predictive checks: simulate data from the fitted
  model and compare with the observed data (counts, peaks, delays).
- Retrospective forecasts: refit with data up to earlier dates, project,
  and compare with what happened; score with interval coverage and the
  weighted interval score (WIS).
- Under-coverage usually means a missing source of uncertainty (process
  noise, overdispersion, a fixed parameter) or a structural error.
