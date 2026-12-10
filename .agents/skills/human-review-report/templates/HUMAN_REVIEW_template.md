# Human review: <analysis name>

Prepared <date> for <reviewer / audience>. Analysis outputs: <path>.
This file is for the person who must decide whether the result can be used.
It sets out why the result follows from the data and the method, and where
it might not.

## 1. Question and headline result
- Question: <what was asked, in one sentence>
- Headline result: <value, interval, date it refers to, P(threshold)>
- Method: <model / estimator, software, version of the skill or script>
- Data: <source file, extract date, rows used, rows excluded and why>

## 2. Data fitness
| Check | Result | Consequence |
|---|---|---|
| Records used / excluded | <n used, n excluded, reasons> | <...> |
| Completeness of recent data | <e.g. last 13 days < 80% reported> | <estimates after date X not reported> |
| Duplicates, missing key fields | <...> | <...> |
| Changes in case definition, testing, reporting | <...> | <...> |
| Enough data for the method | <cases per window, events, pairs> | <...> |

## 3. Crude cross-check
Why the rigorous answer is qualitatively right, shown with arithmetic a
reviewer can redo by hand.

Argument: <the simple reasoning, e.g. "cases doubled every N days; with a
generation interval of G days any plausible R must lie between 1 + rG and
exp(rG)">.

| Period / quantity | Crude data | Crude result (range) | Model result | Agreement |
|---|---|---|---|---|
| <...> | <...> | <...> | <...> | <within range / same direction / DISAGREE> |

Conclusion: <does the crude check support the direction and approximate size
of the model result? If not, why do they differ, and which should be
trusted?>

Known biases of the crude check: <e.g. ignores reporting delay, weekly
ratio lags R, naive CFR biased low while outcomes are pending>.

## 4. Key assumptions and parameter choices
| # | Assumption or parameter | Value used | Source / evidence | Alternatives considered | Effect if wrong | Tested? |
|---|---|---|---|---|---|---|
| 1 | <...> | <...> | <...> | <...> | <...> | <sensitivity result / not tested> |

Choices made by the analyst (not dictated by the data): <window lengths,
thresholds, exclusions, priors, distribution families>.

## 5. Diagnostics
Only those that apply to the method used.

| Diagnostic | Threshold | Result | Pass? |
|---|---|---|---|
| Convergence (R-hat, ESS, divergences, or optimiser codes, multiple starts) | R-hat < 1.01, ESS > 400 | <...> | <...> |
| Parameter correlation / identifiability | abs(r) < 0.8, condition number < 1000 | <...> | <...> |
| Fit to data (posterior predictive / residuals) | ~95% inside 95% PI, no long runs | <...> | <...> |
| Overdispersion | <...> | <...> | <...> |
| Method validation (simulation recovery, coverage) | coverage >= 85% | <...> | <...> |
| Monte Carlo error | small vs interval width | <...> | <...> |

## 6. Uncertainty and sensitivity
- Included in the interval: <sources propagated>
- Not included: <sources not propagated, and why>
- Sensitivity analyses: <table or summary; does the conclusion change?>
- Structural alternatives: <other models / methods and whether they agree>

## 7. Red flags and open questions
- <anything that could make the result wrong, or that the analyst could
  not resolve; say "none found" with the checks that were done if so>

## 8. Reviewer checklist
- [ ] The headline matches the outputs (numbers, dates, units)
- [ ] The crude check agrees qualitatively, or the disagreement is explained
- [ ] Every key assumption has a source or a sensitivity analysis
- [ ] Diagnostics pass, or failures are explained and their impact assessed
- [ ] Data limitations are reflected in which estimates are reported
- [ ] What the interval does not include is stated
- [ ] The wording does not claim more than the analysis supports (cause,
      precision, recency)

## 9. Verdict
<JUSTIFIED | PARTLY JUSTIFIED | NOT JUSTIFIED>: <one or two sentences on
why, and what would change the verdict>.
