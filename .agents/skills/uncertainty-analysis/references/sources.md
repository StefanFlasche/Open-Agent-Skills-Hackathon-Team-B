# Sources of uncertainty

## Taxonomy

| Type | What it is | Example in outbreak modelling | Default handling |
|---|---|---|---|
| Parameter input | Values taken from outside the data being analysed | GI from another outbreak, IFR from literature, test sensitivity, unit costs | Distribution from reported interval; propagate |
| Statistical fitting | Uncertainty of estimates fitted to the data | Regression coefficients, proportions, delay parameters, Rt | Joint posterior or bootstrap draws, or MVN with covariance; propagate |
| Missing data | Values not observed | Missing onset dates, covariates, outcomes | Multiple imputation (Rubin's rules) or per-draw imputation; sensitivity to the missingness assumption |
| Bias (systematic error) | Confounding, selection, misclassification | Unmeasured confounders in VE, test-seeking behaviour, imperfect tests | Quantitative bias analysis (E-value, misclassification); sensitivity |
| Analytic choices | Decisions by the analyst | Covariate set, exclusions, definitions, windows, deduplication rules | Pre-specify; rerun with alternatives |
| Stochastic (process) | Chance in transmission itself | Small outbreaks, superspreading, extinction | Stochastic simulation; overdispersion in likelihood; prediction intervals |
| Observation | How the data are generated from the process studied | Under-reporting, reporting delays, test sensitivity, misclassification, duplicates | Observation model in the fit; nowcasting; weights; sensitivity |
| Structural | The form of the model | SIR vs SEIR, homogeneous vs age-structured mixing, constant vs time-varying R, delay family | Alternative models; compare; report separately or ensemble |
| Assumption / scenario | Choices about the world not informed by data | Future contact rates, intervention uptake, importations, seasonality | Scenarios; threshold analysis |
| Numerical | Computation | Monte Carlo error, MCMC non-convergence, discretisation, optimiser local optima | Enough draws; diagnostics; multiple starts |
| Deep | No agreed model or probabilities | New pathogen behaviour, behavioural change | Wide scenarios; state as limitation |

Aleatory (chance) and epistemic (lack of knowledge) uncertainty behave
differently: more data reduces epistemic uncertainty but not process noise.
For a projection both matter; for an estimate of a parameter only epistemic.

## General checklist (any analysis)

Data
- source, population covered, selection into the data
- definitions (case, exposure, outcome) and their changes over time
- measurement and classification error; test accuracy
- missing values, duplicates, linkage, imputation
- denominators

Estimation
- independence of observations (clustering, repeated measures)
- model form, covariates, functional form, interactions
- distributional assumptions; overdispersion
- priors; small-sample behaviour; multiple comparisons

Inference
- confounding (measured and unmeasured), effect modification
- external validity: does the result transfer to the population and time
  it will be applied to
- extrapolation beyond the data (future, other groups)

## Checklist for outbreak and transmission models

Data and observation
- case definition and its changes; ascertainment (fraction of infections
  reported) and its changes over time
- reporting delays: distribution, changes over time, weekday effects
- test sensitivity and specificity; suspected cases counted how
- duplicates, missing dates, imputation
- denominator and population size

Natural history
- generation and serial interval (mean, SD, family, from where)
- incubation period; infectious period; latent period
- severity: CFR/IFR/IHR, onset-to-death or -admission delays, right
  censoring of outcomes
- asymptomatic fraction and their infectiousness
- immunity after infection and its waning

Transmission
- homogeneous mixing vs age, space or setting structure
- R constant within estimation windows; how R changes (step, smooth)
- overdispersion / superspreading
- importations
- depletion of susceptibles (matters when attack rates > ~10%)

Interventions and behaviour
- timing of effect (date implemented vs date effective)
- effect size and its uncertainty, coverage, adherence
- behaviour change not due to the intervention
- counterfactual used to judge if an intervention works

Model mechanics
- discrete vs continuous time; deterministic vs stochastic
- priors (and whether results move when they are widened)
- initial conditions; burn-in; projection horizon

## Uncertainty register template

Example rows (illustrative values):

| # | Source | Type | Current value / choice | Range or alternatives | Evidence | Expected influence | Handling | Result |
|---|---|---|---|---|---|---|---|---|
| 1 | GI mean | fitting | 2.79 d | 2.65-2.93 (95% CI) | 456 pairs | high on growth rate | propagate | in intervals |
| 2 | GI family | structural | lognormal | gamma, Weibull | ΔAIC 1.2 | low | sensitivity | Rt changes < 1% |
| 3 | Reporting fraction | observation | 0.6 | 0.4-0.8 | assumption | scales infections, not R | propagate | drives 44% of variance in infections |
| 4 | Homogeneous mixing | structural | yes | age-structured | none | unknown | limitation | not tested |

"Handling" must be one of: propagate, sensitivity, scenario, limitation.
"Result" is filled in at the end: what the analysis showed.
