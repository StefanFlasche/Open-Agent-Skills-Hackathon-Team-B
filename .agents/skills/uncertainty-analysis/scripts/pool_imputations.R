#!/usr/bin/env Rscript
# Pool estimates across multiply imputed datasets with Rubin's rules, so the
# uncertainty from missing data is in the interval.
#
# Input CSV: one row per imputation (and per term): columns imputation,
# estimate, se, optional term. Estimates must be on a scale where they are
# roughly normal (log for ratios, logit for proportions); use --exp yes to
# report exp() of the pooled estimate and interval.
#
# Usage:
#   Rscript pool_imputations.R --input fits.csv [--exp yes] [--n-obs 500] \
#       [--out pooled.csv]

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "uncert_lib.R"))
opts <- parse_args(commandArgs(TRUE), list(input = "", exp = "no", `n-obs` = "", `df-complete` = "", out = ""))
d <- read_csv_checked(opts$input, "imputation results")
need_cols(d, c("imputation", "estimate", "se"), "input")
if (!"term" %in% names(d)) d$term <- "estimate"
d$estimate <- suppressWarnings(as.numeric(d$estimate)); d$se <- suppressWarnings(as.numeric(d$se))
if (any(!is.finite(d$estimate) | !is.finite(d$se) | d$se < 0)) fail("estimate and se must be numbers, se >= 0")
dfc <- if (opts$`df-complete` != "") as.numeric(opts$`df-complete`) else if (opts$`n-obs` != "") as.numeric(opts$`n-obs`) - 1 else Inf

res <- do.call(rbind, lapply(split(d, d$term), function(x) {
  m <- nrow(x)
  if (m < 2) fail("term '", x$term[1], "': need at least 2 imputations (got ", m, ")")
  if (anyDuplicated(x$imputation)) fail("term '", x$term[1], "': duplicate imputation numbers")
  Q <- mean(x$estimate); W <- mean(x$se^2); B <- var(x$estimate)
  Tv <- W + (1 + 1 / m) * B
  lambda <- if (Tv > 0) (1 + 1 / m) * B / Tv else 0
  v_old <- if (lambda > 0) (m - 1) / lambda^2 else Inf
  # Barnard-Rubin small-sample df
  v <- if (is.finite(dfc) && lambda > 0) { v_obs <- (dfc + 1) / (dfc + 3) * dfc * (1 - lambda); 1 / (1 / v_old + 1 / v_obs) } else v_old
  tq <- if (is.finite(v)) qt(0.975, v) else qnorm(0.975)
  r <- data.frame(term = x$term[1], m = m, estimate = Q, se = sqrt(Tv), lo = Q - tq * sqrt(Tv), hi = Q + tq * sqrt(Tv),
                  within_var = W, between_var = B, frac_missing_info = lambda, df = v,
                  se_complete_case_like = sqrt(W))
  r
}))
if (opts$exp == "yes") { res$exp_estimate <- exp(res$estimate); res$exp_lo <- exp(res$lo); res$exp_hi <- exp(res$hi) }
print(res, digits = 3, row.names = FALSE)
hi_fmi <- res$term[res$frac_missing_info > 0.3]
if (length(hi_fmi)) message("NOTE: more than 30% of the information is missing for: ", paste(hi_fmi, collapse = ", "),
                            ". Use more imputations (m >= 100 x fraction missing) and check the imputation model.")
few <- res$term[res$m < ceiling(100 * res$frac_missing_info)]
if (length(few)) message("NOTE: fewer imputations than the rule of thumb m >= 100 x FMI for: ", paste(few, collapse = ", "))
if (opts$out != "") { write.csv(res, opts$out, row.names = FALSE); cat("Wrote", opts$out, "\n") }
