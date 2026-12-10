---
name: human-review-report
description: Writes a separate human assessment file (HUMAN_REVIEW.md) for any
  modelling or estimation result (Rt, growth, projections, severity,
  intervention effects) so a person can judge whether the outcome is
  justified by the data and the method. Includes a crude back-of-envelope
  cross-check showing the rigorous answer is qualitatively right, a table of
  key assumptions and parameter choices, data-fitness checks, convergence,
  parameter-correlation and model-fit diagnostics as appropriate, red flags,
  a reviewer checklist and a verdict. Use after any analysis whose result
  will inform a decision, or when asked for a human review, sanity check,
  plausibility check, QA, audit or "can we trust this".
---

# Human assessment report

Every model result that will be used for a decision gets a separate file,
`HUMAN_REVIEW.md`, written for the person who must decide whether to trust
it. The file does not repeat the analysis. It shows why the result follows
from the data and the method, and where it might not, in a form a reviewer
can check in 15 minutes.

The central part is a **crude cross-check**: an independent, simple
calculation a reviewer can redo by hand, showing that the rigorous model's
answer is qualitatively right (same direction, same side of the threshold,
same order of magnitude), or explaining why it is not.

## Inputs
- Required: the analysis outputs (estimates with intervals, logs, warnings)
  and the data they came from.
- Required: the method and its settings (scripts, options, parameter values
  and their sources).
- Optional: posterior or bootstrap draws (for convergence and correlation
  diagnostics), covariance matrix of a fit, observed versus predicted
  values (for fit checks), simulation-validation results, sensitivity
  analyses (for example from the `uncertainty-analysis` skill).

## Tools and resources
- `templates/HUMAN_REVIEW_template.md`: the structure of the review file
  (9 sections). Copy it and fill every section.
- `references/crude_checks.md`: catalogue of crude cross-checks for Rt,
  growth, projections, attack rate, CFR, hospital demand, intervention
  effects, vaccine effectiveness and delays, with their argument and bias,
  and how to write the argument.
- `references/diagnostics.md`: which convergence, identifiability,
  fit and validation diagnostics apply to which fitting approach,
  thresholds, and what to do when they fail.
- `scripts/` (base R only):
  - `crude_checks.R rt | cfr | before-after`: week-on-week growth → R
    bracket [1 + r·Tg, exp(r·Tg)]; CFR bounds (naive, resolved, upper,
    mature cohort); growth before vs after an intervention with lag. With
    `--compare` / `--compare-value`, states whether the model result agrees.
  - `diagnostics.R`: R-hat and bulk ESS from draws with a chain column,
    correlation matrix and highly correlated pairs (draws or covariance),
    condition number, failed-Hessian check, predictive-interval coverage
    and runs; writes `diagnostic_flags.txt`.
  - `check_review.R`: checks the finished `HUMAN_REVIEW.md` has every
    section, no placeholders, a crude check with numbers and a stated
    agreement, an assumptions table, check boxes and a verdict.
  - `tests/run_tests.R`: tests; run after changing any script.

## Instructions
1. **Language.** R by default; the checks are simple arithmetic and can be
   done in any language or by hand. In another language follow the
   formulas in `references/`.
2. **State the question and headline result** exactly as it will be
   reported, with the date it refers to and the data extract date.
3. **Data fitness.** From the analysis logs and data: records used and
   excluded, completeness of recent data, duplicates and missing fields,
   changes in case definition or testing, and whether there is enough data
   for the method. Say which estimates the data can support.
4. **Crude cross-check** (`references/crude_checks.md`):
   - choose the check for the result type; use simpler data handling than
     the model (raw weekly counts)
   - exclude recent data the model nowcasts (for counts by onset: the last
     ~95th percentile of the reporting delay), or explain the bias
   - run `crude_checks.R` where it applies, with `--compare` to the model
     output; otherwise do the arithmetic in a small table
   - write the argument in words, then the numbers, then whether they
     agree. If they disagree, find the reason before going on; if none is
     found, say the model result is not supported.
5. **Key assumptions and parameter choices.** One row each: value, source,
   alternatives, effect if wrong, and whether it was tested (link the
   sensitivity analysis or the uncertainty register if the
   `uncertainty-analysis` skill was used). Separate choices made by the
   analyst (windows, thresholds, exclusions, priors) from those dictated by
   data.
6. **Diagnostics** (`references/diagnostics.md`), only those that apply:
   - MCMC: run `diagnostics.R --draws ... --chain-col chain`; report R-hat,
     ESS, divergences, trace plot
   - optimisation: convergence code, multiple starts, Hessian (`--vcov`)
   - correlation between parameters from draws or covariance; say what a
     high correlation means for the reported quantity
   - fit: predictive coverage (`--ppc`), residual patterns, overdispersion
   - method validation: simulation coverage if available
   - say which diagnostics do not apply and why
7. **Uncertainty and sensitivity**: what the intervals include and do not
   include; results of sensitivity analyses and structural alternatives;
   whether the conclusion changes.
8. **Red flags and open questions**: anything that could make the result
   wrong. If none, list the checks that found none.
9. **Verdict**: JUSTIFIED, PARTLY JUSTIFIED (which parts, under which
   conditions) or NOT JUSTIFIED, with the reason and what would change it.
   Be strict: a result whose crude check disagrees without explanation, or
   whose fit failed convergence, is not justified.
10. **Check the file** with `Rscript scripts/check_review.R --review
    <path>/HUMAN_REVIEW.md` and fix what it reports.

## Outputs
Save in the analysis output folder (never in the skill folder):
- `HUMAN_REVIEW.md`: the review, following the template.
- `review/crude_*.csv` and `review/diagnostics/*` (tables, flags, plots)
  referenced from the review.

## Success criteria
- `check_review.R` passes.
- The crude check uses numbers a reviewer can recompute from the data, and
  states agreement or explains disagreement.
- Every parameter that moves the headline result appears in the
  assumptions table with a source or a sensitivity result.
- Diagnostics appropriate to the fitting method are reported with
  thresholds; non-applicable ones are named with the reason.
- The verdict follows from the sections above it.

## Limitations and human review
- A crude check that agrees does not prove the model right: both can share
  the same data error (for example a change in testing). It shows the
  model is not doing something unexpected with the data.
- Diagnostics show that a fit converged and fits the data, not that its
  structure is right.
- The review is written by the same agent that did the analysis and may
  share its blind spots. It supports, and does not replace, review by a
  person with knowledge of the outbreak and the data.
