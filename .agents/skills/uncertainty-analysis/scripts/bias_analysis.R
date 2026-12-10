#!/usr/bin/env Rscript
# Quantitative bias analysis for uncertainty that a fitted model does not
# contain: unmeasured confounding and misclassification.
#
#   evalue    E-value (VanderWeele & Ding 2017): how strong an unmeasured
#             confounder would have to be, with both exposure and outcome
#             (risk-ratio scale), to explain away the estimate or its CI.
#   misclass  probabilistic bias analysis of a 2x2 table for misclassification
#             of the exposure (or, with --classify outcome, of the outcome),
#             with sensitivity and specificity drawn from distributions.
#
# Usage:
#   Rscript bias_analysis.R evalue --estimate 1.8 --lo 1.3 --hi 2.5 \
#       --type RR|OR|HR [--rare-outcome yes|no]
#   Rscript bias_analysis.R misclass --a 120 --b 80 --c 300 --d 500 \
#       --se "beta,40,10" --sp "beta,95,5" [--se-controls ... --sp-controls ...] \
#       [--classify exposure|outcome] [--n 10000] [--seed 1] [--out bias.csv]
#     a = exposed cases, b = unexposed cases, c = exposed non-cases,
#     d = unexposed non-cases. Distributions: "beta,a,b", "uniform,min,max",
#     "triangular,min,mode,max" or a fixed number. Separate --se-controls /
#     --sp-controls make the misclassification differential.

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "uncert_lib.R"))

args <- commandArgs(TRUE)
if (!length(args) || !args[1] %in% c("evalue", "misclass")) fail("first argument must be evalue or misclass")
cmd <- args[1]
opts <- parse_args(args[-1], list(estimate = "", lo = "", hi = "", type = "RR", `rare-outcome` = "no",
  a = "", b = "", c = "", d = "", se = "", sp = "", `se-controls` = "", `sp-controls` = "",
  classify = "exposure", n = "10000", seed = "1", out = ""))
num <- function(x, what) { v <- suppressWarnings(as.numeric(x)); if (!is.finite(v)) fail("--", what, " must be a number"); v }

to_rr <- function(x, type, rare) {
  if (type == "RR" || rare) return(x)
  if (type == "OR") return(sqrt(x))                                   # common outcome
  if (type == "HR") return((1 - 0.5^sqrt(x)) / (1 - 0.5^sqrt(1 / x)))  # common outcome
  stop("type must be RR, OR or HR")
}
evalue_rr <- function(rr) { if (rr < 1) rr <- 1 / rr; rr + sqrt(rr * (rr - 1)) }

if (cmd == "evalue") {
  type <- toupper(opts$type); if (!type %in% c("RR", "OR", "HR")) fail("--type must be RR, OR or HR")
  rare <- opts$`rare-outcome` == "yes"
  est <- num(opts$estimate, "estimate"); if (est <= 0) fail("--estimate must be > 0 (ratio scale)")
  rr <- to_rr(est, type, rare)
  e_est <- evalue_rr(rr)
  e_ci <- NA
  if (opts$lo != "" && opts$hi != "") {
    lo <- to_rr(num(opts$lo, "lo"), type, rare); hi <- to_rr(num(opts$hi, "hi"), type, rare)
    if (lo > hi) fail("--lo must be below --hi")
    e_ci <- if (lo <= 1 && hi >= 1) 1 else if (rr > 1) evalue_rr(lo) else evalue_rr(hi)
  }
  cat(sprintf("Estimate %s %.3g%s -> risk-ratio scale %.3g\n", type, est,
              if (type != "RR" && !rare) " (common outcome approximation)" else "", rr))
  cat(sprintf("E-value for the estimate: %.2f\n", e_est))
  if (is.finite(e_ci)) cat(sprintf("E-value for the confidence limit closest to 1: %.2f%s\n", e_ci,
                                   if (e_ci == 1) " (the interval already includes 1)" else ""))
  cat(sprintf(paste0("Interpretation: an unmeasured confounder associated with both exposure and outcome by a risk ratio ",
                     "of %.2f each, beyond the measured covariates, could explain away the estimate; weaker confounding could not.\n"), e_est))
  cat("Compare with the strength of known confounders in the data or literature before calling the result robust.\n")
  if (opts$out != "") write.csv(data.frame(type = type, estimate = est, rr_scale = rr, evalue_estimate = e_est,
                                           evalue_ci = e_ci), opts$out, row.names = FALSE)
}

parse_dist <- function(s, n, what) {
  if (s == "") fail("--", what, " is required")
  p <- strsplit(s, ",")[[1]]
  if (length(p) == 1) { v <- num(p, what); if (v <= 0 || v > 1) fail("--", what, " must be in (0, 1]"); return(rep(v, n)) }
  v <- suppressWarnings(as.numeric(p[-1])); if (any(!is.finite(v))) fail("--", what, ": bad numbers in '", s, "'")
  x <- switch(p[1],
    beta = { if (length(v) != 2 || any(v <= 0)) fail("--", what, ": beta needs two positive parameters"); rbeta(n, v[1], v[2]) },
    uniform = { if (length(v) != 2 || v[1] >= v[2]) fail("--", what, ": uniform needs min < max"); runif(n, v[1], v[2]) },
    triangular = { if (length(v) != 3 || !(v[1] <= v[2] && v[2] <= v[3]) || v[1] == v[3]) fail("--", what, ": triangular needs min <= mode <= max")
      u <- runif(n); f <- (v[2] - v[1]) / (v[3] - v[1])
      ifelse(u < f, v[1] + sqrt(u * (v[3] - v[1]) * (v[2] - v[1])), v[3] - sqrt((1 - u) * (v[3] - v[1]) * (v[3] - v[2]))) },
    fail("--", what, ": unknown distribution '", p[1], "' (beta, uniform, triangular or a number)"))
  if (any(x < 0 | x > 1)) fail("--", what, " must lie in [0, 1]")
  x
}

if (cmd == "misclass") {
  set.seed(as.integer(opts$seed))
  cnt <- sapply(c("a", "b", "c", "d"), function(k) num(opts[[k]], k))
  if (any(cnt < 0)) fail("cell counts must be >= 0")
  if (any(cnt == 0)) message("NOTE: a zero cell; 0.5 added to every cell for the odds ratio")
  n <- as.integer(num(opts$n, "n")); if (n < 100) fail("--n must be >= 100")
  if (!opts$classify %in% c("exposure", "outcome")) fail("--classify must be exposure or outcome")
  se1 <- parse_dist(opts$se, n, "se"); sp1 <- parse_dist(opts$sp, n, "sp")
  diff <- opts$`se-controls` != "" || opts$`sp-controls` != ""
  se0 <- if (opts$`se-controls` != "") parse_dist(opts$`se-controls`, n, "se-controls") else se1
  sp0 <- if (opts$`sp-controls` != "") parse_dist(opts$`sp-controls`, n, "sp-controls") else sp1
  a <- cnt[1]; b <- cnt[2]; c0 <- cnt[3]; d <- cnt[4]
  or <- function(a, b, c, d) { if (min(a, b, c, d) == 0) { a <- a + .5; b <- b + .5; c <- c + .5; d <- d + .5 }; (a * d) / (b * c) }
  crude <- or(a, b, c0, d)
  se_log <- sqrt(sum(1 / pmax(cnt, 0.5)))
  # correct: observed positives X among a group of size N -> true = (X - (1-Sp)N) / (Se + Sp - 1)
  corr <- function(X, N, se, sp) (X - (1 - sp) * N) / (se + sp - 1)
  if (opts$classify == "exposure") {
    # groups: cases (a+b), non-cases (c+d); misclassified variable: exposure
    A <- corr(a, a + b, se1, sp1); B <- (a + b) - A
    C <- corr(c0, c0 + d, se0, sp0); D <- (c0 + d) - C
  } else {
    # groups: exposed (a+c), unexposed (b+d); misclassified variable: outcome
    A <- corr(a, a + c0, se1, sp1); C <- (a + c0) - A
    B <- corr(b, b + d, se0, sp0); D <- (b + d) - B
  }
  ok <- A > 0 & B > 0 & C > 0 & D > 0 & (se1 + sp1 > 1) & (se0 + sp0 > 1)
  if (mean(ok) < 0.5) message("WARNING: ", round(100 * (1 - mean(ok))), "% of draws give impossible corrected counts; ",
                              "the sensitivity/specificity distributions are inconsistent with the data")
  if (!any(ok)) fail("no draw gives a valid corrected table")
  or_sys <- (A * D / (B * C))[ok]
  or_tot <- exp(log(or_sys) + rnorm(length(or_sys), 0, sqrt(1 / A[ok] + 1 / B[ok] + 1 / C[ok] + 1 / D[ok])))
  q <- function(x) quantile(x, c(0.5, 0.025, 0.975), names = FALSE)
  res <- data.frame(
    analysis = c("conventional (random error only)", "bias-adjusted (systematic only)", "bias-adjusted (systematic + random)"),
    median = c(crude, q(or_sys)[1], q(or_tot)[1]),
    lo = c(exp(log(crude) - 1.96 * se_log), q(or_sys)[2], q(or_tot)[2]),
    hi = c(exp(log(crude) + 1.96 * se_log), q(or_sys)[3], q(or_tot)[3]))
  cat(sprintf("Probabilistic bias analysis: %s misclassification (%s), %d draws, %.0f%% valid\n",
              opts$classify, if (diff) "differential" else "non-differential", n, 100 * mean(ok)))
  print(res, digits = 3, row.names = FALSE)
  ratio <- res$median[3] / res$median[1]
  cat(sprintf("Bias-adjusted OR is %.2f times the conventional estimate; the conventional interval %s the bias-adjusted median.\n",
              ratio, if (res$median[3] >= res$lo[1] && res$median[3] <= res$hi[1]) "contains" else "does NOT contain"))
  if (opts$out != "") write.csv(res, opts$out, row.names = FALSE)
}
