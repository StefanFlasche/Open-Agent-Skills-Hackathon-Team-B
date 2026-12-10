---
name: uncertainty-analysis
description: Handles uncertainty in any epidemic modelling or estimation task
  (Rt, growth, projections, severity, intervention effects, scenario models).
  Builds an uncertainty register, propagates parameter-input and
  statistical-fitting uncertainty jointly into every output (Monte Carlo,
  Latin hypercube, posterior or bootstrap draws, correlations kept), and
  examines what the intervals do not contain - structural uncertainty from
  model choice and other assumptions - with sensitivity, scenario and
  multi-model analyses. Language-agnostic method rules; R tools that exchange
  CSV files so models in any language can use them. Use when a model output
  needs an uncertainty interval, when parameters come from the literature or
  from a previous fit, when asked for sensitivity analysis, tornado plots,
  scenario or what-if analysis, model comparison or ensembles, or "how sure
  are we".
---

# Uncertainty analysis for modelling tasks

A model output is only useful with an honest statement of how wrong it could
be. Two rules:
1. **Propagate** every quantifiable uncertainty - in parameter inputs and in
   the statistical fit - jointly through to the outputs. Never plug in point
   estimates where a distribution is known.
2. **Explore** what cannot be put in one interval - the choice of model
   structure and other assumptions - with sensitivity, scenario and
   multi-model analyses, and report how the conclusion depends on them.

Method rules are in `references/` as formulas and pseudocode. **R is the
default**; the bundled R tools exchange plain CSV files so a model written in
any language can be used with them.

This skill is general. Domain skills (for example `rt-estimation`) already
propagate the uncertainties specific to their method; use this skill around
them: for inputs they take as fixed, for sensitivity to their assumptions,
for downstream projections, and to compare models.

## Inputs
- Required: the model or analysis (code, or a description of its equations)
  and the outputs of interest (for example Rt today, cases in 4 weeks, peak
  date, CFR, effect of an intervention).
- Required: every parameter the model uses, with its value and source:
  - from a fit to the data: the fit itself (posterior draws, bootstrap
    draws, or estimates with a covariance matrix)
  - from the literature or experts: estimate, interval, interval level, and
    whether the estimate is a mean or median
  - fixed by definition (population size, dates): say so
- Optional: thresholds that matter for decisions (R = 1, bed capacity),
  alternative model structures, and the assumptions the user worries about.

## Tools and resources
- `references/sources.md`: taxonomy of uncertainty (parameter, fitting,
  stochastic, observation, structural, scenario, numerical, deep), a
  checklist of typical assumptions in outbreak models, and the uncertainty
  register template.
- `references/propagation.md`: how to represent inputs as distributions,
  keep correlations, combine fitted and external parameters, nested
  (parameter and stochastic) uncertainty, prediction versus confidence
  intervals, number of draws; pseudocode.
- `references/sensitivity.md`: one-way and tornado, threshold, scenario and
  multi-way analyses; global methods (Latin hypercube with PRCC, variance
  shares, Morris, Sobol); structural uncertainty with alternative models,
  ensembles and weights; when to report models separately.
- `references/reporting.md`: what to report, wording, plots, and how to
  check that intervals are calibrated.
- `scripts/` (base R only):
  - `params_from_ci.R`: turns reported estimates and intervals into
    distributions (normal, lognormal, gamma, Weibull, beta, uniform, fixed),
    checks they reproduce the reported values and flags those that cannot
  - `sensitivity.R design | analyse | run`: draws parameter sets (Latin
    hypercube or Monte Carlo, rank correlations, joint posterior draws kept
    together) plus one-way rows; after the model has run on each row,
    summarises outputs with intervals and P(output > threshold), partial rank
    correlations, first-order variance shares, tornado table, plots, and
    flags parameters whose plausible range changes the conclusion
  - `combine_models.R`: compares draws from several model variants per date
    or group, builds a weighted mixture, flags where the models' intervals
    do not overlap or their conclusions differ
  - `examples/projection_model.R`: a small model in the form `run` expects
  - `tests/run_tests.R`: tests; run after changing any script

## Instructions
1. **Language.** Use R unless the user or project uses another language. For
   a model in another language use the CSV route: `sensitivity.R design`
   → run the model on each row of `design.csv` → write `outputs.csv` with a
   `run` column → `sensitivity.R analyse`. Or implement the steps from the
   pseudocode in `references/`.
2. **Build the uncertainty register** (`references/sources.md`): one row per
   source - every parameter, the fitting, the data issues, the model
   structure and each key assumption - with its type, how big it might be,
   and how it will be handled: *propagate*, *sensitivity analysis*,
   *scenario*, or *state as a limitation*. Every row must end up in one of
   these; nothing is silently ignored. Save it as `uncertainty_register.md`
   or `.csv`.
3. **Represent parameter inputs as distributions** (`references/propagation.md`):
   - fitted parameters: use the joint draws (posterior, bootstrap) or the
     multivariate normal from the estimate and covariance, on the scale the
     fit used. Keep the parameters of one fit together, never sample them
     independently.
   - literature parameters: `params_from_ci.R`. Choose a family that
     respects the support (positive: lognormal or gamma; proportion: beta).
     If it reports a mismatch > 5%, try another family. Record the source.
   - known correlations between inputs from different sources (for example
     mean and SD of a delay): set them with `--corr`.
   - a parameter with no information: do not invent a narrow distribution.
     Use a wide one and say so, or treat it as a scenario (step 6).
4. **Propagate fitting and input uncertainty together.** Each simulation
   draws one parameter set, runs the whole chain (fit → derived quantities
   → projection) with it, and keeps one draw of the output. If a downstream
   fit uses an upstream estimate, redo it per draw or carry the upstream
   draws into it; plugging in a point estimate makes intervals too narrow.
   For projections, also include process noise and observation noise
   (prediction interval), not just parameter uncertainty (confidence
   interval), and say which the interval is. Use ≥ 1000 draws for reported
   2.5% and 97.5% quantiles; check `mc_se_q975` in `output_summary.csv` is
   small compared with the interval width.
5. **Find which inputs matter** with `sensitivity.R` (Latin hypercube, PRCC,
   variance shares, tornado). Report the 3-5 parameters that drive each
   output. If an input contributes most of the variance and comes from
   weak evidence, say that better data on it would help most.
6. **Structural and assumption uncertainty** (`references/sensitivity.md`).
   For each assumption in the register marked *sensitivity* or *scenario*:
   - run the model with the alternative (another model structure, another
     distribution family, another window, a changed reporting fraction,
     with or without a given mechanism)
   - compare with `combine_models.R` (same output, same dates)
   - if all variants agree on the conclusion, report the main model and say
     the result is robust to these assumptions
   - if they disagree, report the variants side by side and explain the
     condition under which each holds. Pool them (weighted mixture) only if
     the variants are plausible alternatives of similar credibility; never
     use a pooled interval to hide that the conclusion depends on an
     assumption.
   - threshold analysis: for a decision threshold, find how far an
     assumption must move to change the conclusion, and say whether that is
     plausible.
7. **Check calibration** where possible (`references/reporting.md`): refit
   on simulated data with known truth and check interval coverage, or
   compare earlier projections with what happened.
8. **Stop and tell the user** instead of reporting a single interval when:
   - an input that drives the output has no defensible source
   - model variants of similar credibility reach different conclusions
   - the intervals are dominated by an assumption rather than by data (then
     present scenarios, not a probability)
   - the model fails or gives non-finite outputs for part of the plausible
     parameter range

## Outputs
Save in the user's output folder (never in the skill folder):
- `uncertainty_register.md` (or `.csv`): every source, type, size and how
  it was handled.
- `params_fitted.csv`: the distributions used, with sources and mismatch.
- `design.csv`, `outputs.csv`, `output_summary.csv` (median, 50% and 95%
  intervals, P(output > threshold), Monte Carlo error),
  `sensitivity_indices.csv`, `tornado.csv`, `sensitivity_<output>.png`.
- `model_summaries.csv`, `model_disagreement.csv` for structural
  alternatives.
- A short text: the result with its interval; what the interval includes
  and what it does not; the main drivers; which assumptions the conclusion
  is and is not robust to.

## Success criteria
- Every row of the register is propagated, analysed for sensitivity, or
  listed as a limitation.
- No output that depends on an uncertain fitted or literature parameter
  is computed from point estimates only.
- Parameters from the same fit are drawn jointly; fitted distributions
  reproduce the reported intervals (mismatch ≤ 5%) or the deviation is
  explained.
- At least one structural alternative or key assumption is varied, and the
  report says whether the conclusion changes.
- The reported interval is labelled (credible, confidence, prediction) and
  its Monte Carlo error is small compared with its width.

## Limitations and human review
- Distributions for literature parameters assume the reported interval is
  well calibrated and applies to this outbreak; transferability is itself an
  assumption.
- PRCC assumes monotone relationships; variance shares from binning are
  approximate. Use full Sobol indices if interactions are suspected.
- Model weights in a mixture are a judgement. Equal weights are not neutral.
- Unknown unknowns (deep uncertainty) cannot be quantified. A person must
  judge whether the set of scenarios and model variants is wide enough, and
  whether the assumptions marked as limitations are acceptable for the
  decision at hand.
