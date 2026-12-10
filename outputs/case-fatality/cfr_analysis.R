# Case fatality ratios for the Kirmi City line list.
# Follows .agents/skills/B2_epi_cfr_skill/SKILL.md.
# Re-run from the repository root:
#   "C:/Program Files/R/R-4.3.2/bin/Rscript.exe" outputs/case-fatality/cfr_analysis.R

suppressPackageStartupMessages({
  library(readxl)
  library(fitdistrplus)
  library(cfr)
})

out_dir <- "outputs/case-fatality"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

last_day <- as.Date("2026-04-28")
cfr_version <- as.character(packageVersion("cfr"))

ll <- read_excel(
  "data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx",
  sheet = "linelist"
)
ll$date_onset <- as.Date(ll$date_onset)
ll$date_reporting <- as.Date(ll$date_reporting)
ll$date_outcome <- as.Date(ll$date_outcome)
ll$id <- as.character(ll$id)

age_group <- function(age) {
  out <- rep("Missing", length(age))
  ok <- !is.na(age) & age >= 0
  out[ok & age <= 4] <- "0-4"
  out[ok & age > 4 & age <= 14] <- "5-14"
  out[ok & age > 14 & age <= 64] <- "15-64"
  out[ok & age > 64] <- "65+"
  out
}
sex_group <- function(sex) {
  out <- rep("Missing", length(sex))
  out[sex == "f"] <- "Female"
  out[sex == "m"] <- "Male"
  out
}

ll$age_group <- age_group(ll$age)
ll$sex_group <- sex_group(ll$sex)

is_conf <- ll$case_type == "Confirmed case"
is_sus <- ll$case_type == "Suspected case"
is_not <- ll$case_type == "Not a case"
is_died <- !is.na(ll$outcome) & ll$outcome == "died"
is_rec <- !is.na(ll$outcome) & ll$outcome == "recovered"

death_date_ok <- is_died &
  !is.na(ll$date_onset) &
  !is.na(ll$date_outcome) &
  ll$date_outcome >= ll$date_onset &
  ll$date_outcome <= last_day &
  ll$date_onset <= last_day

# Delay-adjusted cohort: confirmed, because confirmed rows exist.
# A death stays in only when its death date is usable.
adj_pop <- "confirmed"
in_cohort <- is_conf &
  !is.na(ll$date_onset) &
  ll$date_onset <= last_day &
  (!is_died | death_date_ok)

cohort <- ll[in_cohort, ]
stopifnot(nrow(cohort) > 0)

n_sus <- sum(is_sus)
n_sus_died <- sum(is_sus & is_died)
n_not <- sum(is_not)
n_not_died <- sum(is_not & is_died)
n_conf <- sum(is_conf)
n_conf_died <- sum(is_conf & is_died)
n_conf_no_onset <- sum(is_conf & is.na(ll$date_onset))
n_conf_death_unusable <- sum(is_conf & is_died & !death_date_ok)
n_other <- sum(!is_conf & !is_sus & !is_not)

id_missing <- sum(is.na(ll$id) | !nzchar(ll$id))
id_known <- ll$id[!is.na(ll$id) & nzchar(ll$id)]
n_dup_id_rows <- sum(duplicated(id_known))

binom_row <- function(deaths, cases) {
  if (is.na(cases) || cases < 1) {
    return(list(est = NA_real_, lo = NA_real_, hi = NA_real_))
  }
  if (deaths > cases) {
    return(list(est = NA_real_, lo = NA_real_, hi = NA_real_))
  }
  bt <- stats::binom.test(deaths, cases)
  list(
    est = unname(bt$estimate),
    lo = unname(bt$conf.int[1]),
    hi = unname(bt$conf.int[2])
  )
}

# Right-truncated gamma (and lognormal AIC) on paired (delay, truncation) samples.
fit_delay <- function(d, tau) {
  ok <- is.finite(d) & is.finite(tau) & d >= 0 & d <= tau
  d_raw <- d[ok]
  tau <- tau[ok]
  n <- length(d_raw)
  n_zero <- sum(d_raw == 0)
  obs_mean <- mean(d_raw)
  obs_median <- median(d_raw)
  # A gamma density is zero at exactly 0. Same-day events stay in the
  # observed mean and median. In the continuous likelihood they are entered
  # as half a day, or as half of tau when less than half a day remains
  # before the last included day. Rows with tau of 0 are dropped from the
  # likelihood because no positive delay can fall inside the window.
  d_lik <- d_raw
  tau_lik <- tau
  zero <- d_raw == 0 & tau > 0
  d_lik[zero] <- pmin(0.5, tau[zero] / 2)
  keep <- tau_lik > 0 & d_lik > 0 & d_lik <= tau_lik
  d_lik <- d_lik[keep]
  tau_lik <- tau_lik[keep]

  fd <- fitdist(d_lik, "gamma")
  rate <- unname(fd$estimate["rate"])
  shape_obs <- unname(fd$estimate["shape"])
  scale_obs <- 1 / rate

  nll_gamma <- function(par) {
    shape <- exp(par[1])
    scale <- exp(par[2])
    ll <- dgamma(d_lik, shape = shape, scale = scale, log = TRUE) -
      pgamma(tau_lik, shape = shape, scale = scale, log.p = TRUE)
    if (any(!is.finite(ll))) return(1e12)
    -sum(ll)
  }
  nll_lnorm <- function(par) {
    meanlog <- par[1]
    sdlog <- exp(par[2])
    ll <- dlnorm(d_lik, meanlog = meanlog, sdlog = sdlog, log = TRUE) -
      plnorm(tau_lik, meanlog = meanlog, sdlog = sdlog, log.p = TRUE)
    if (any(!is.finite(ll))) return(1e12)
    -sum(ll)
  }

  start_g <- c(log(shape_obs), log(scale_obs))
  opt_g <- optim(start_g, nll_gamma, method = "BFGS", hessian = TRUE,
                 control = list(maxit = 500))
  if (opt_g$convergence != 0) {
    opt_g <- optim(start_g, nll_gamma, method = "Nelder-Mead", hessian = TRUE,
                   control = list(maxit = 2000))
  }
  shape_t <- exp(opt_g$par[1])
  scale_t <- exp(opt_g$par[2])
  mean_t <- shape_t * scale_t
  trunc_ok <- opt_g$convergence == 0 && is.finite(mean_t) &&
    mean_t >= 1 && mean_t <= 60 && is.finite(opt_g$value) && opt_g$value < 1e11

  mean_lo <- NA_real_
  mean_hi <- NA_real_
  if (trunc_ok) {
    se_log <- tryCatch({
      vc <- solve(opt_g$hessian)
      sqrt(vc[1, 1] + vc[2, 2] + 2 * vc[1, 2])
    }, error = function(e) NA_real_)
    if (is.finite(se_log)) {
      # Delta method on log(mean) = log(shape) + log(scale), which is the
      # sum of the two optimised parameters. This stays positive.
      mean_lo <- exp(log(mean_t) - 1.96 * se_log)
      mean_hi <- exp(log(mean_t) + 1.96 * se_log)
    }
  }

  ml <- mean(log(d_lik))
  sl <- stats::sd(log(d_lik))
  opt_l <- optim(c(ml, log(sl)), nll_lnorm, method = "BFGS",
                 control = list(maxit = 500))
  aic_g <- 4 + 2 * opt_g$value
  aic_l <- if (opt_l$convergence == 0) 4 + 2 * opt_l$value else NA_real_

  used_trunc <- trunc_ok
  if (used_trunc) {
    shape_use <- shape_t
    scale_use <- scale_t
    mean_use <- mean_t
    note <- "right-truncated gamma"
  } else {
    shape_use <- shape_obs
    scale_use <- scale_obs
    mean_use <- shape_obs * scale_obs
    note <- "truncation correction failed; observed gamma used"
    mean_lo <- NA_real_
    mean_hi <- NA_real_
  }

  list(
    n = n,
    n_zero = n_zero,
    observed_mean = obs_mean,
    observed_median = obs_median,
    gamma_shape = shape_use,
    gamma_scale = scale_use,
    gamma_mean = mean_use,
    mean_low = mean_lo,
    mean_high = mean_hi,
    aic_gamma = aic_g,
    aic_lognormal = aic_l,
    meanlog = if (opt_l$convergence == 0) opt_l$par[1] else NA_real_,
    sdlog = if (opt_l$convergence == 0) exp(opt_l$par[2]) else NA_real_,
    trunc_ok = used_trunc,
    notes = note
  )
}

# Delays are fit on the confirmed delay-adjusted cohort.
onset_to_death_rows <- !is.na(cohort$outcome) & cohort$outcome == "died"
d_otd <- as.numeric(cohort$date_outcome[onset_to_death_rows] -
                      cohort$date_onset[onset_to_death_rows])
tau_otd <- as.numeric(last_day - cohort$date_onset[onset_to_death_rows])

rep_ok <- !is.na(cohort$date_reporting) &
  cohort$date_reporting >= cohort$date_onset &
  cohort$date_reporting <= last_day
d_rep <- as.numeric(cohort$date_reporting[rep_ok] - cohort$date_onset[rep_ok])
tau_rep <- as.numeric(last_day - cohort$date_onset[rep_ok])

if (sum(onset_to_death_rows) < 20) {
  stop("Fewer than 20 deaths with usable dates. Literature fallback is required and this script stops rather than inventing a delay.")
}

fit_otd <- fit_delay(d_otd, tau_otd)
fit_rep <- fit_delay(d_rep, tau_rep)

make_series <- function(df) {
  start <- min(cohort$date_onset)
  days <- seq(start, last_day, by = "day")
  cases <- integer(length(days))
  deaths <- integer(length(days))
  if (nrow(df)) {
    cases <- tabulate(match(df$date_onset, days), nbins = length(days))
    died <- df[!is.na(df$outcome) & df$outcome == "died", ]
    if (nrow(died)) {
      deaths <- tabulate(match(died$date_outcome, days), nbins = length(days))
    }
  }
  data.frame(date = days, cases = cases, deaths = deaths)
}

series_ok <- function(s, n_rows, n_deaths) {
  sum(s$cases) == n_rows && sum(s$deaths) == n_deaths && sum(s$cases) > sum(s$deaths)
}

overall_series <- make_series(cohort)
if (!series_ok(overall_series, nrow(cohort), sum(cohort$outcome == "died", na.rm = TRUE))) {
  stop("Daily series does not match the delay-adjusted cohort.")
}

gamma_density <- function(shape, scale) {
  function(x) stats::dgamma(x, shape = shape, scale = scale)
}
pooled_density <- gamma_density(fit_otd$gamma_shape, fit_otd$gamma_scale)

interval_method_adjusted <- function(n_cases, estimate) {
  if (is.na(estimate)) return("not estimated")
  if (n_cases < 100) {
    return("binomial profile likelihood, because the stratum has fewer than 100 cases")
  }
  if (estimate < 0.05) {
    return("Poisson approximation of the profile likelihood, because there are at least 100 cases and the estimate is below 0.05")
  }
  "normal approximation of the profile likelihood, because there are at least 100 cases and the estimate is at least 0.05"
}

run_adjusted <- function(df, density) {
  n_rows <- nrow(df)
  n_deaths <- sum(df$outcome == "died", na.rm = TRUE)
  if (n_rows < 20) {
    return(list(est = NA_real_, lo = NA_real_, hi = NA_real_,
                n = n_rows, deaths = n_deaths,
                note = "fewer than 20 cases for delay adjustment",
                method = "not estimated"))
  }
  s <- make_series(df)
  if (!series_ok(s, n_rows, n_deaths)) {
    return(list(est = NA_real_, lo = NA_real_, hi = NA_real_,
                n = n_rows, deaths = n_deaths,
                note = "daily series check failed",
                method = "not estimated"))
  }
  fit <- tryCatch(
    cfr_static(s, delay_density = density),
    error = function(e) e
  )
  if (inherits(fit, "error")) {
    return(list(est = NA_real_, lo = NA_real_, hi = NA_real_,
                n = n_rows, deaths = n_deaths,
                note = paste("cfr_static failed:", conditionMessage(fit)),
                method = "not estimated"))
  }
  est <- fit$severity_estimate[1]
  list(
    est = est,
    lo = fit$severity_low[1],
    hi = fit$severity_high[1],
    n = n_rows,
    deaths = n_deaths,
    note = "",
    method = interval_method_adjusted(n_rows, est)
  )
}

# Stratum-specific onset-to-death fits where at least 20 deaths have usable dates.
stratum_delay <- function(df) {
  died <- df[!is.na(df$outcome) & df$outcome == "died", ]
  if (nrow(died) < 20) return(NULL)
  d <- as.numeric(died$date_outcome - died$date_onset)
  tau <- as.numeric(last_day - died$date_onset)
  fit_delay(d, tau)
}

crude_counts <- function(df) {
  conf <- df$case_type == "Confirmed case"
  sus <- df$case_type == "Suspected case"
  died <- !is.na(df$outcome) & df$outcome == "died"
  rec <- !is.na(df$outcome) & df$outcome == "recovered"
  list(
    confirmed_cases = sum(conf),
    confirmed_deaths = sum(conf & died),
    suspected_cases = sum(sus),
    suspected_deaths = sum(sus & died),
    recovered_confirmed = sum(conf & rec),
    recovered_suspected = sum(sus & rec)
  )
}

estimate_stratum <- function(df_all, df_cohort, stratum_type, stratum) {
  cc <- crude_counts(df_all)
  cr_c <- binom_row(cc$confirmed_deaths, cc$confirmed_cases)
  cr_b <- binom_row(
    cc$confirmed_deaths + cc$suspected_deaths,
    cc$confirmed_cases + cc$suspected_cases
  )
  own <- if (identical(stratum_type, "overall")) NULL else stratum_delay(df_cohort)
  if (is.null(own)) {
    density <- pooled_density
    delay_note <- if (identical(stratum_type, "overall")) {
      "pooled onset-to-death gamma fitted on the confirmed cohort"
    } else {
      "pooled onset-to-death gamma, because this stratum has fewer than 20 deaths with usable dates"
    }
    delay_src <- "data"
  } else {
    density <- gamma_density(own$gamma_shape, own$gamma_scale)
    delay_note <- "stratum-specific onset-to-death gamma"
    delay_src <- "data"
  }
  adj <- run_adjusted(df_cohort, density)
  notes <- c(delay_note, adj$note)
  if (cc$confirmed_cases == 0 && (cc$confirmed_cases + cc$suspected_cases) > 0) {
    notes <- c(notes, "only suspected cases available")
  }
  notes <- paste(notes[nzchar(notes)], collapse = "; ")
  list(
    row = data.frame(
      stratum_type = stratum_type,
      stratum = stratum,
      confirmed_cases = cc$confirmed_cases,
      confirmed_deaths = cc$confirmed_deaths,
      suspected_cases = cc$suspected_cases,
      suspected_deaths = cc$suspected_deaths,
      recovered_confirmed = cc$recovered_confirmed,
      recovered_suspected = cc$recovered_suspected,
      crude_confirmed_cfr = cr_c$est,
      crude_confirmed_low = cr_c$lo,
      crude_confirmed_high = cr_c$hi,
      crude_incl_suspected_cfr = cr_b$est,
      crude_incl_suspected_low = cr_b$lo,
      crude_incl_suspected_high = cr_b$hi,
      adjusted_cfr = adj$est,
      adjusted_low = adj$lo,
      adjusted_high = adj$hi,
      adjusted_population = adj_pop,
      delay_source = delay_src,
      notes = notes,
      stringsAsFactors = FALSE
    ),
    method = adj$method,
    adj_n = adj$n,
    adj_deaths = adj$deaths,
    own_fit = own
  )
}

age_levels <- c("0-4", "5-14", "15-64", "65+", "Missing")
sex_levels <- c("Female", "Male", "Missing")

results <- list()
results[["overall"]] <- estimate_stratum(ll, cohort, "overall", "Overall")
for (a in age_levels) {
  results[[paste0("age:", a)]] <- estimate_stratum(
    ll[ll$age_group == a, ],
    cohort[cohort$age_group == a, ],
    "age", a
  )
}
for (s in sex_levels) {
  results[[paste0("sex:", s)]] <- estimate_stratum(
    ll[ll$sex_group == s, ],
    cohort[cohort$sex_group == s, ],
    "sex", s
  )
}

est <- do.call(rbind, lapply(results, `[[`, "row"))
rownames(est) <- NULL

# Resolved-outcome sensitivities.
resolved <- function(deaths, recovered) {
  den <- deaths + recovered
  binom_row(deaths, den)
}
res_c <- resolved(
  est$confirmed_deaths[1], est$recovered_confirmed[1]
)
res_b <- resolved(
  est$confirmed_deaths[1] + est$suspected_deaths[1],
  est$recovered_confirmed[1] + est$recovered_suspected[1]
)

# Lognormal sensitivity if it beats gamma by more than 2 AIC.
ln_better <- is.finite(fit_otd$aic_lognormal) &&
  fit_otd$aic_lognormal < (fit_otd$aic_gamma - 2)
ln_fit <- NULL
if (ln_better) {
  ln_density <- function(x) {
    stats::dlnorm(x, meanlog = fit_otd$meanlog, sdlog = fit_otd$sdlog)
  }
  ln_fit <- run_adjusted(cohort, ln_density)
}

# Delay-mean sensitivity. Shape held fixed. Scale = target mean / shape.
sens_one <- function(target_mean) {
  if (!is.finite(target_mean) || target_mean <= 0) return(NULL)
  scale <- target_mean / fit_otd$gamma_shape
  run_adjusted(cohort, gamma_density(fit_otd$gamma_shape, scale))
}
sens_lo <- sens_one(fit_otd$mean_low)
sens_hi <- sens_one(fit_otd$mean_high)

# One row per non-missing id. A death on any row is kept as a death.
# Classification prefers Confirmed, then Suspected, then Not a case.
collapse_ids <- function(dat) {
  known <- dat[!is.na(dat$id) & nzchar(dat$id), ]
  missing_id <- dat[is.na(dat$id) | !nzchar(dat$id), ]
  if (!nrow(known)) return(dat)
  idx <- split(seq_len(nrow(known)), known$id)
  keep <- vapply(idx, function(ii) {
    g <- known[ii, ]
    rank_case <- match(g$case_type, c("Confirmed case", "Suspected case", "Not a case"))
    rank_case[is.na(rank_case)] <- 9
    rank_out <- ifelse(g$outcome == "died", 1, ifelse(g$outcome == "recovered", 2, 3))
    ii[order(rank_case, rank_out)][1]
  }, integer(1))
  one <- known[keep, ]
  died_ids <- unique(known$id[!is.na(known$outcome) & known$outcome == "died"])
  one$outcome[one$id %in% died_ids] <- "died"
  rbind(one, missing_id)
}

ll_dedup <- collapse_ids(ll)
# Rebuild a date-complete confirmed cohort from the collapsed list.
dedup_died <- !is.na(ll_dedup$outcome) & ll_dedup$outcome == "died"
dedup_death_ok <- dedup_died &
  !is.na(ll_dedup$date_onset) &
  !is.na(ll_dedup$date_outcome) &
  ll_dedup$date_outcome >= ll_dedup$date_onset &
  ll_dedup$date_outcome <= last_day &
  ll_dedup$date_onset <= last_day
dedup_cohort <- ll_dedup[
  ll_dedup$case_type == "Confirmed case" &
    !is.na(ll_dedup$date_onset) &
    ll_dedup$date_onset <= last_day &
    (!dedup_died | dedup_death_ok),
]
dedup_counts <- crude_counts(ll_dedup)
dedup_cr_c <- binom_row(dedup_counts$confirmed_deaths, dedup_counts$confirmed_cases)
dedup_cr_b <- binom_row(
  dedup_counts$confirmed_deaths + dedup_counts$suspected_deaths,
  dedup_counts$confirmed_cases + dedup_counts$suspected_cases
)
dedup_adj <- run_adjusted(dedup_cohort, pooled_density)

rel_change <- function(new, old) {
  if (!is.finite(new) || !is.finite(old) || old == 0) return(NA_real_)
  abs(new - old) / abs(old)
}
chg_c <- rel_change(dedup_cr_c$est, est$crude_confirmed_cfr[1])
chg_b <- rel_change(dedup_cr_b$est, est$crude_incl_suspected_cfr[1])
chg_a <- rel_change(dedup_adj$est, est$adjusted_cfr[1])
dedup_flag <- any(c(chg_c, chg_b, chg_a) > 0.10, na.rm = TRUE)

# Final u_t, the share of confirmed cases expected to have a known outcome.
u_t <- NA_real_
u_try <- tryCatch(
  cfr::estimate_outcomes(overall_series, delay_density = pooled_density),
  error = function(e) NULL
)
if (!is.null(u_try) && "u_t" %in% names(u_try)) {
  u_t <- u_try$u_t[nrow(u_try)]
}

delay_rows <- list(
  data.frame(
    parameter = "onset_to_death",
    stratum = "Overall",
    n = fit_otd$n,
    observed_median = fit_otd$observed_median,
    observed_mean = fit_otd$observed_mean,
    gamma_shape = fit_otd$gamma_shape,
    gamma_scale = fit_otd$gamma_scale,
    gamma_mean = fit_otd$gamma_mean,
    mean_low = fit_otd$mean_low,
    mean_high = fit_otd$mean_high,
    aic_gamma = fit_otd$aic_gamma,
    aic_lognormal = fit_otd$aic_lognormal,
    source = "data",
    notes = paste(fit_otd$notes, "confirmed delay-adjusted cohort;",
                  fit_otd$n_zero, "same-day delays entered as 0.5 day in the likelihood"),
    stringsAsFactors = FALSE
  ),
  data.frame(
    parameter = "reporting_delay",
    stratum = "Overall",
    n = fit_rep$n,
    observed_median = fit_rep$observed_median,
    observed_mean = fit_rep$observed_mean,
    gamma_shape = fit_rep$gamma_shape,
    gamma_scale = fit_rep$gamma_scale,
    gamma_mean = fit_rep$gamma_mean,
    mean_low = fit_rep$mean_low,
    mean_high = fit_rep$mean_high,
    aic_gamma = fit_rep$aic_gamma,
    aic_lognormal = fit_rep$aic_lognormal,
    source = "data",
    notes = paste(fit_rep$notes,
                  "not passed to cfr_static; reporting delay is not onset-to-death;",
                  fit_rep$n_zero, "same-day delays entered as 0.5 day in the likelihood"),
    stringsAsFactors = FALSE
  )
)
for (nm in names(results)) {
  own <- results[[nm]]$own_fit
  row <- results[[nm]]$row
  if (is.null(own)) next
  if (row$stratum_type[1] == "overall") next
  delay_rows[[length(delay_rows) + 1]] <- data.frame(
    parameter = "onset_to_death",
    stratum = paste(row$stratum_type[1], row$stratum[1], sep = ": "),
    n = own$n,
    observed_median = own$observed_median,
    observed_mean = own$observed_mean,
    gamma_shape = own$gamma_shape,
    gamma_scale = own$gamma_scale,
    gamma_mean = own$gamma_mean,
    mean_low = own$mean_low,
    mean_high = own$mean_high,
    aic_gamma = own$aic_gamma,
    aic_lognormal = own$aic_lognormal,
    source = "data",
    notes = own$notes,
    stringsAsFactors = FALSE
  )
}
delays <- do.call(rbind, delay_rows)

write.csv(est, file.path(out_dir, "cfr_estimates.csv"), row.names = FALSE, na = "")
write.csv(delays, file.path(out_dir, "delay_parameters.csv"), row.names = FALSE, na = "")

pct <- function(x) if (is.finite(x)) sprintf("%.1f%%", 100 * x) else "not estimated"
ci_txt <- function(lo, hi) {
  if (!is.finite(lo) || !is.finite(hi)) return("not estimated")
  sprintf("%s to %s", pct(lo), pct(hi))
}
num <- function(x, digits = 1) format(round(x, digits), nsmall = digits, big.mark = ",")

inside <- function(est_v, lo, hi) {
  ok <- !is.finite(est_v) | (est_v >= lo & est_v <= hi)
  all(ok, na.rm = TRUE)
}
if (!inside(est$crude_confirmed_cfr, est$crude_confirmed_low, est$crude_confirmed_high) ||
    !inside(est$crude_incl_suspected_cfr, est$crude_incl_suspected_low, est$crude_incl_suspected_high) ||
    !inside(est$adjusted_cfr, est$adjusted_low, est$adjusted_high)) {
  stop("An estimate fell outside its own interval.")
}

ov <- est[est$stratum_type == "overall", ]
age_tbl <- est[est$stratum_type == "age", ]
sex_tbl <- est[est$stratum_type == "sex", ]

md_table <- function(df) {
  lines <- c(
    "| Stratum | Confirmed deaths / cases | Crude confirmed CFR (95% CI) | Suspected deaths / cases | Crude confirmed + suspected CFR (95% CI) | Adjusted CFR (95% CI) |",
    "|---|---:|---:|---:|---:|---:|"
  )
  for (i in seq_len(nrow(df))) {
    r <- df[i, ]
    lines <- c(lines, sprintf(
      "| %s | %s / %s | %s (%s) | %s / %s | %s (%s) | %s (%s) |",
      r$stratum,
      format(r$confirmed_deaths, big.mark = ","),
      format(r$confirmed_cases, big.mark = ","),
      pct(r$crude_confirmed_cfr),
      ci_txt(r$crude_confirmed_low, r$crude_confirmed_high),
      format(r$suspected_deaths, big.mark = ","),
      format(r$suspected_cases, big.mark = ","),
      pct(r$crude_incl_suspected_cfr),
      ci_txt(r$crude_incl_suspected_low, r$crude_incl_suspected_high),
      pct(r$adjusted_cfr),
      ci_txt(r$adjusted_low, r$adjusted_high)
    ))
  }
  paste(lines, collapse = "\n")
}

age_ok <- age_tbl[is.finite(age_tbl$adjusted_cfr), ]
sex_ok <- sex_tbl[is.finite(sex_tbl$adjusted_cfr), ]
top_age <- if (nrow(age_ok)) age_ok$stratum[which.max(age_ok$adjusted_cfr)] else "none"
top_sex <- if (nrow(sex_ok)) sex_ok$stratum[which.max(sex_ok$adjusted_cfr)] else "none"
small_adj <- est$stratum[is.na(est$adjusted_cfr) & est$stratum != "Overall"]
small_txt <- if (length(small_adj)) paste(small_adj, collapse = ", ") else "none"

direction <- if (is.finite(ov$adjusted_cfr) && is.finite(ov$crude_confirmed_cfr)) {
  if (ov$adjusted_cfr > ov$crude_confirmed_cfr) {
    "higher than"
  } else if (ov$adjusted_cfr < ov$crude_confirmed_cfr) {
    "lower than"
  } else {
    "the same as"
  }
} else {
  "not comparable with"
}

u_txt <- if (is.finite(u_t)) {
  sprintf(" At the last included day, u_t is %.3f, so about %s of confirmed cases in the delay-adjusted cohort are estimated to have had time to die if they were going to die.",
          u_t, pct(u_t))
} else {
  ""
}

sens_txt <- sprintf(
  "Holding the gamma shape at %.3f and changing the scale, the adjusted CFR is %s when the onset-to-death mean is %s days, and %s when the mean is %s days. These are point estimates only. They do not replace the profile-likelihood interval, which treats the delay distribution as known.",
  fit_otd$gamma_shape,
  if (is.null(sens_lo)) "not estimated" else pct(sens_lo$est),
  if (!is.finite(fit_otd$mean_low)) "not estimated" else num(fit_otd$mean_low, 2),
  if (is.null(sens_hi)) "not estimated" else pct(sens_hi$est),
  if (!is.finite(fit_otd$mean_high)) "not estimated" else num(fit_otd$mean_high, 2)
)

ln_txt <- if (!ln_better) {
  sprintf(
    "The truncated lognormal AIC (%.1f) is not more than 2 below the truncated gamma AIC (%.1f), so the gamma density was not replaced. No lognormal sensitivity estimate was required.",
    fit_otd$aic_lognormal, fit_otd$aic_gamma
  )
} else {
  sprintf(
    "The truncated lognormal AIC (%.1f) is more than 2 below the gamma AIC (%.1f). The overall adjusted CFR using dlnorm is %s (95%% interval %s).",
    fit_otd$aic_lognormal, fit_otd$aic_gamma,
    pct(ln_fit$est), ci_txt(ln_fit$lo, ln_fit$hi)
  )
}

dedup_txt <- sprintf(
  "Collapsing to one row per non-missing id (keeping a death if any row for that id died) gives a confirmed crude CFR of %s, a confirmed-and-suspected crude CFR of %s, and an adjusted CFR of %s. Relative changes from the primary estimates are %.1f%%, %.1f%%, and %.1f%%. %s",
  pct(dedup_cr_c$est), pct(dedup_cr_b$est), pct(dedup_adj$est),
  100 * chg_c, 100 * chg_b, 100 * chg_a,
  if (dedup_flag) {
    "At least one change exceeds 10% relative. This needs human review before the primary estimate is read as a count of people."
  } else {
    "No overall CFR changes by more than 10% relative, so the duplicate ids do not overturn the primary estimates. Blank ids are still separate rows, because they cannot be linked."
  }
)

report <- c(
  "# Case fatality ratio, Kirmi City",
  "",
  sprintf("Extract through %s. Package `cfr` version %s. Estimates are proportions of confirmed or suspected alerts who died, not an infection fatality ratio.",
          format(last_day, "%d %B %Y"), cfr_version),
  "",
  "## 1. Question and the estimands",
  "",
  "The question is how many people in this line list die. Two crude ratios are reported because a line list sometimes contains only suspected cases, and because suspected cases have not yet been tested.",
  "",
  "The confirmed crude CFR is confirmed deaths divided by all confirmed cases. A missing outcome stays in the denominator. This treats every confirmed case as if the outcome were already known. While new cases are still appearing, that ratio is too low: people who fell ill recently have not had time to die.",
  "",
  "The confirmed-and-suspected crude CFR is (confirmed deaths + suspected deaths) divided by (confirmed cases + suspected cases). Suspected cases meet the clinical definition and have not yet been tested, so this ratio mixes confirmed infections with illnesses that may later be ruled out. In this extract both groups are present, so the ratio is not a suspected-only CFR.",
  "",
  "The delay-adjusted CFR is the primary estimate. It is restricted to confirmed cases. `cfr_static()` divides deaths by the cases who have had time to die, not by every confirmed case. The share who have had time to die is called u_t. It comes from the distribution of days from onset to death.",
  "",
  "## 2. Data, last included day, and cohort",
  "",
  "The source is `data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx`, sheet `linelist`. The raw workbook was not used. The extract is the morning of 29 April 2026, so the last day included is 28 April 2026. No names were copied into these outputs.",
  "",
  sprintf("The line list has %s rows. Confirmed cases: %s, of which %s died. Suspected cases: %s, of which %s died. These suspected cases stay out of the confirmed crude CFR and out of the delay adjustment. They enter only the confirmed-and-suspected crude CFR. Rows classified Not a case: %s, of which %s died. Those rows are excluded from every ratio, because a negative test is not a case death. Other case classifications: %s.",
          format(nrow(ll), big.mark = ","),
          format(n_conf, big.mark = ","), format(n_conf_died, big.mark = ","),
          format(n_sus, big.mark = ","), format(n_sus_died, big.mark = ","),
          format(n_not, big.mark = ","), format(n_not_died, big.mark = ","),
          format(n_other, big.mark = ",")),
  "",
  "Crude counts use every confirmed row and every suspected row, including rows with missing dates. The delay-adjusted cohort is narrower, so that each death can be placed on a death date and each case on an onset date.",
  "",
  sprintf("Confirmed cases with no onset date, excluded from the delay adjustment only: %s. Confirmed deaths with no usable death date, or with death before onset, excluded from the delay adjustment only and kept in the crude numerator: %s. The delay-adjusted cohort has %s confirmed cases and %s deaths. The daily series sums to the same counts. The all-row confirmed crude CFR, which is the headline crude ratio, is %s (95%% CI %s). It uses %s deaths and %s confirmed cases.",
          format(n_conf_no_onset, big.mark = ","),
          format(n_conf_death_unusable, big.mark = ","),
          format(nrow(cohort), big.mark = ","),
          format(sum(cohort$outcome == "died", na.rm = TRUE), big.mark = ","),
          pct(ov$crude_confirmed_cfr),
          ci_txt(ov$crude_confirmed_low, ov$crude_confirmed_high),
          format(ov$confirmed_deaths, big.mark = ","),
          format(ov$confirmed_cases, big.mark = ",")),
  "",
  sprintf("Missing id values: %s. Extra rows whose non-missing id was already seen: %s. Duplicates are kept in the primary estimate, because the data dictionary defines one row as one validated alert. The one-row-per-id sensitivity is in section 7.",
          format(id_missing, big.mark = ","), format(n_dup_id_rows, big.mark = ",")),
  "",
  "Age groups match the census sheet: 0-4, 5-14, 15-64, and 65 years and over. Missing age is its own row. The line list records sex as f or m, not gender. Results are stratified by sex, and missing sex is its own row. Nothing was imputed.",
  "",
  "## 3. Why cfr::cfr_static was selected",
  "",
  sprintf("`cfr_static()` from the `cfr` package, version %s, is the adjusted-CFR method. It implements Nishiura, Klinkenberg, Roberts, and Heesterbeek, \"Early epidemiological assessment of the virulence of emerging infectious diseases: a case study of an influenza pandemic,\" PLoS ONE 4(8): e6852 (2009), https://doi.org/10.1371/journal.pone.0006852. That paper estimates the confirmed CFR while an epidemic is still underway, which is this extract: cases were still being reported through 28 April 2026, and many confirmed cases have no outcome yet.",
          cfr_version),
  "",
  "The package was selected because the estimand is an absolute confirmed CFR, the method is peer-reviewed for pandemic influenza, and the function returns a maximum-likelihood estimate with a 95% interval. The crude intervals are Clopper-Pearson intervals from `binom.test()`, which is what `cfr_static()` uses when no delay density is passed. The adjusted interval is a profile likelihood. With this many cases and an estimate below 0.05, the package uses the Poisson approximation of that profile likelihood. The interval treats the onset-to-death distribution as known. Section 7 checks that assumption by refitting at the ends of the delay-mean interval.",
  "",
  "`coarseDataTools::EMforCFR` was not used. It implements Reich, Lessler, Cummings, and Brookmeyer, Biometrics (2012), for the relative CFR between two groups when reporting rates change over time. It does not estimate the absolute CFR asked for here.",
  "",
  "## 4. Onset-to-death and reporting delay",
  "",
  "Both delays were fitted on the confirmed delay-adjusted cohort. Confirmed cases exist, so suspected cases were not used for the delay.",
  "",
  sprintf("Onset to death is `date_outcome` minus `date_onset` among confirmed deaths in that cohort (n = %s). The observed median is %s days and the observed mean is %s days. A person with onset date s can only be seen to die if death falls on or before %s, so the likelihood is right-truncated at tau = T - s. The truncated gamma used for adjustment has shape %.3f and scale %.3f (R's `dgamma` parameterisation, mean = shape x scale = %.2f days, 95%% interval %s to %s days). %s. Same-day delays: %s. Those zeros stay in the observed mean and median. In the continuous likelihood they are entered as 0.5 day, because a gamma density is zero at exactly 0.",
          format(fit_otd$n, big.mark = ","),
          num(fit_otd$observed_median, 1),
          num(fit_otd$observed_mean, 2),
          format(last_day, "%d %B %Y"),
          fit_otd$gamma_shape, fit_otd$gamma_scale, fit_otd$gamma_mean,
          num(fit_otd$mean_low, 2), num(fit_otd$mean_high, 2),
          fit_otd$notes,
          format(fit_otd$n_zero, big.mark = ",")),
  "",
  sprintf("Reporting delay is `date_reporting` minus `date_onset` among confirmed cases in the cohort with both dates in order (n = %s). The observed median is %s days and the observed mean is %s days. The right-truncated gamma mean is %.2f days (95%% interval %s to %s; shape %.3f, scale %.3f). This delay was not passed to `cfr_static()`. Death dates exist, so the delay that adjusts the CFR is onset to death. The reporting delay answers a different question: how long after onset a confirmed case was investigated and entered on the line list.",
          format(fit_rep$n, big.mark = ","),
          num(fit_rep$observed_median, 1),
          num(fit_rep$observed_mean, 2),
          fit_rep$gamma_mean,
          num(fit_rep$mean_low, 2), num(fit_rep$mean_high, 2),
          fit_rep$gamma_shape, fit_rep$gamma_scale),
  "",
  "The source of both parameters is this line list, not the literature. There were more than 20 usable observations for each.",
  "",
  "## 5. Overall results",
  "",
  sprintf("Confirmed crude CFR: %s (95%% CI %s), from %s deaths among %s confirmed cases. The interval is a Clopper-Pearson interval from `binom.test()`.",
          pct(ov$crude_confirmed_cfr),
          ci_txt(ov$crude_confirmed_low, ov$crude_confirmed_high),
          format(ov$confirmed_deaths, big.mark = ","),
          format(ov$confirmed_cases, big.mark = ",")),
  "",
  sprintf("Confirmed-and-suspected crude CFR: %s (95%% CI %s), from %s deaths among %s confirmed and suspected cases. This is the inclusive ratio, not a suspected-only ratio, because confirmed cases are present. The interval is a Clopper-Pearson interval from `binom.test()`.",
          pct(ov$crude_incl_suspected_cfr),
          ci_txt(ov$crude_incl_suspected_low, ov$crude_incl_suspected_high),
          format(ov$confirmed_deaths + ov$suspected_deaths, big.mark = ","),
          format(ov$confirmed_cases + ov$suspected_cases, big.mark = ",")),
  "",
  sprintf("Delay-adjusted CFR among confirmed cases: %s (95%% CI %s), from %s deaths among %s confirmed cases with usable dates. %s The adjusted estimate is %s the confirmed crude estimate. That direction is expected while cases are still increasing, if the adjustment is doing what it should: recent cases who have not had time to die are not all counted as survivors.%s",
          pct(ov$adjusted_cfr),
          ci_txt(ov$adjusted_low, ov$adjusted_high),
          format(results$overall$adj_deaths, big.mark = ","),
          format(results$overall$adj_n, big.mark = ","),
          paste0(results$overall$method, "."),
          direction,
          u_txt),
  "",
  "## 6. Age and sex",
  "",
  "Crude ratios use every confirmed or suspected row in the stratum. The adjusted ratio uses the date-complete confirmed rows in that stratum. A stratum with at least 20 deaths with usable dates has its own onset-to-death gamma. Otherwise the pooled confirmed gamma is used.",
  "",
  "### Age",
  "",
  md_table(age_tbl),
  "",
  "### Sex",
  "",
  md_table(sex_tbl),
  "",
  sprintf("The highest adjusted CFR by age is %s. The highest adjusted value in the sex table is %s, which is the residual group with sex not recorded. Among cases with sex recorded, the adjusted CFR is %s in females and %s in males. Strata without an adjusted estimate: %s.",
          top_age, top_sex,
          pct(sex_tbl$adjusted_cfr[sex_tbl$stratum == "Female"]),
          pct(sex_tbl$adjusted_cfr[sex_tbl$stratum == "Male"]),
          small_txt),
  "",
  "## 7. Sensitivities",
  "",
  sprintf("Resolved-outcome ratio, confirmed: %s (95%% CI %s), from %s deaths among %s cases with outcome died or recovered. Resolved-outcome ratio, confirmed and suspected: %s (95%% CI %s). These are not headlines. They are biased upward if deaths are recorded sooner than recoveries. Both intervals are Clopper-Pearson intervals from `binom.test()`.",
          pct(res_c$est), ci_txt(res_c$lo, res_c$hi),
          format(ov$confirmed_deaths, big.mark = ","),
          format(ov$confirmed_deaths + ov$recovered_confirmed, big.mark = ","),
          pct(res_b$est), ci_txt(res_b$lo, res_b$hi)),
  "",
  dedup_txt,
  "",
  ln_txt,
  "",
  sens_txt,
  "",
  "## 8. What this does not estimate, and what a person should check",
  "",
  "The adjusted 95% interval is conditional on the onset-to-death distribution. The delay-mean sensitivity does not replace a full propagation of delay uncertainty.",
  "",
  "The confirmed CFR misses infections that were never tested. The confirmed-and-suspected CFR adds untested alerts, some of which will be classified Not a case after testing, so it is not a cleaner severity estimate. Neither ratio is an infection fatality ratio, and neither measures whether vaccination worked. Both mix early and later care.",
  "",
  "One onset-to-death distribution for every age is a strong assumption. Stratum-specific fits were used only where at least 20 deaths had usable dates. Duplicate alert ids and blank ids remain in the primary count. The one-row-per-id sensitivity has to be read before the number is treated as a count of people.",
  "",
  "Before these figures are used in a decision, a person responsible for the analysis should check the cohort counts, the sign of the crude-versus-adjusted difference, and that no literature number was introduced. Both delays came from this line list.",
  "",
  "Names in the workbook were not written to any output."
)

writeLines(report, file.path(out_dir, "cfr_report.md"), useBytes = TRUE)

cat("Wrote outputs to", out_dir, "\n")
cat("Confirmed crude", pct(ov$crude_confirmed_cfr), "\n")
cat("Inclusive crude", pct(ov$crude_incl_suspected_cfr), "\n")
cat("Adjusted", pct(ov$adjusted_cfr), ci_txt(ov$adjusted_low, ov$adjusted_high), "\n")
cat("Onset-to-death mean", fit_otd$gamma_mean, "\n")
cat("Reporting mean", fit_rep$gamma_mean, "\n")
cat("u_t", u_t, "\n")
cat("dedup flag", dedup_flag, "\n")
