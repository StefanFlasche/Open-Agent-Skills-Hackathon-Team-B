# Outbreak Nowcast — Implementation Blueprint

## 1. The Reporting-Delay Triangle & Two-Stage Truncation
Given deduplicated confirmed cases with onset date `t` and reporting date `r = t + d` (`0 <= d <= D_max`), the reporting triangle `N[t, d]` is unobserved for all future reporting cells `t + d > T_cutoff`.

In surveillance systems with laboratory confirmation lag, the final 1–2 reporting days (`T_final < r <= T_cutoff`) can also carry a high share of pending `"Suspected case"` records (`susp_share > 5%`). Fitting the reporting-delay curve directly on those unfinalized days biases the delay distribution downward. Therefore:
1. Identify the latest finalized reporting day `T_final <= T_cutoff` where `n_susp / max(1, n_conf + n_susp) <= 0.05`.
2. Fit the **Primary NB-GAM** (`mgcv::gam(..., family = nb(), method = "REML")`) strictly on finalized cells `t + d <= T_final`:
   `log E[N_{t,d}] = alpha + s_time(t) + s_delay(d) + gamma_dow(t + d)`
3. Draw `B = 400` coefficient samples from `MASS::mvrnorm(B, coef(fit), vcov(fit))`, predict unobserved/unfinalized cells `t + d > T_final`, simulate Negative Binomial counts (`size = theta`), enforce `sim >= observed_already_confirmed`, and sum across `d = 0..D_max`.
4. Adjust for MCAR `date_onset` / `date_reporting` blanking (`f_blank = 1 / p_both_dates`) with binomial variance propagated across the `B = 400` draws.

## 2. Independent Non-Parametric Cross-Check: Empirical Mack Chain-Ladder
From finalized triangle rows `t + d <= T_final`, compute multiplicative development factors:
`f_d = sum(cum_N[, d]) / sum(cum_N[, d - 1])`
and cumulative reporting completeness `F(d) = prod_{k = d+1..D_max} (1 / f_k)`. Estimate recent 21-day window PMF alongside full-history PMF to audit reporting-delay drift.

## 3. Strictly Zero-Leakage Retrospective Validation
At past evaluation cutoffs `T_eval = T_cutoff - 14d` and `T_cutoff - 10d`:
- Strictly filter `date_reporting <= T_eval` before computing any delay distribution, blanking factor, or model fit.
- Score NB-GAM (Primary), Mack Chain-Ladder, Naive Raw Onset, Naive Flat Persistence, and Naive Shifted Reporting Date over `[T_eval - 9d, T_eval]` against eventual finalized ground-truth counts using `WIS`, `CRPS`, `MAE`, `RMSE`, `MAPE`, `Bias`, `50%/80%/95% PI coverage`, and `sharpness_rel95`.

## 4. Dual Real-Time Rt on Nowcasted Curve
Run BOTH `estimate_rt_epinow2()` and `estimate_rt_cori()` on the blanking-adjusted NB-GAM nowcasted onset series, and contrast against naive Cori 7d on unadjusted raw onset (which artificially drops below 1.0 due to right-truncation).
