#!/usr/bin/env Rscript
# Fit diagnostics for the human review: convergence, parameter correlation
# (identifiability) and predictive checks. Give whichever inputs exist.
#
#   --draws draws.csv [--chain-col chain] [--params a,b,c]
#        posterior / MCMC draws, one column per parameter. With a chain column:
#        rank-normalised split R-hat and bulk ESS per parameter. Without:
#        ESS only (single chain). Also the correlation matrix of the draws.
#        Bootstrap draws work too (convergence columns are then not meaningful).
#   --vcov vcov.csv        covariance matrix of a maximum-likelihood fit (first
#        column = names): correlations, condition number, non-positive
#        variances (failed Hessian).
#   --ppc ppc.csv --obs-col y --lo-col lo --hi-col hi
#        observed values with their predictive interval (e.g. 95%): share
#        inside, and longest run of consecutive points outside on one side.
#   --corr-threshold 0.8   flag pairs with |correlation| at or above this
#
# Usage:
#   Rscript diagnostics.R --draws draws.csv --chain-col chain --out-dir review/diag

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "review_lib.R"))

opts <- parse_args(commandArgs(TRUE), list(draws = "", `chain-col` = "", params = "",
  vcov = "", ppc = "", `obs-col` = "", `lo-col` = "lo", `hi-col` = "hi",
  level = "0.95", `corr-threshold` = "0.8", `out-dir` = "diagnostics"))
if (opts$draws == "" && opts$vcov == "" && opts$ppc == "") fail("give at least one of --draws, --vcov, --ppc")
thr <- suppressWarnings(as.numeric(opts$`corr-threshold`))
if (!is.finite(thr) || thr <= 0 || thr > 1) fail("--corr-threshold must be in (0, 1]")
od <- opts$`out-dir`; dir.create(od, showWarnings = FALSE, recursive = TRUE)
flags <- character()

if (opts$draws != "") {
  d <- read_csv_checked(opts$draws, "draws")
  ch <- if (opts$`chain-col` != "") { need_cols(d, opts$`chain-col`, "draws"); d[[opts$`chain-col`]] } else rep(1, nrow(d))
  pars <- if (opts$params != "") strsplit(opts$params, ",")[[1]] else
    setdiff(names(d)[vapply(d, is.numeric, logical(1))], c(opts$`chain-col`, ".iteration", "iteration", ".draw", "draw"))
  need_cols(d, pars, "draws")
  if (!length(pars)) fail("no numeric parameter columns in draws")
  nch <- length(unique(ch))
  tab <- do.call(rbind, lapply(pars, function(p) {
    x <- d[[p]]; ok <- is.finite(x)
    q <- quantile(x[ok], c(0.025, 0.5, 0.975), names = FALSE)
    data.frame(parameter = p, mean = mean(x[ok]), sd = sd(x[ok]), q025 = q[1], median = q[2], q975 = q[3],
               rhat = if (nch > 1) rhat(x[ok], ch[ok]) else NA_real_,
               ess_bulk = if (sd(x[ok]) > 0) ess(x[ok], ch[ok]) else NA_real_,
               non_finite = sum(!ok))
  }))
  tab$flag <- ifelse(!is.na(tab$rhat) & tab$rhat > 1.01, "R-hat > 1.01",
              ifelse(!is.na(tab$ess_bulk) & tab$ess_bulk < 400, "ESS < 400",
              ifelse(tab$non_finite > 0, "non-finite draws", "")))
  write.csv(tab, file.path(od, "convergence.csv"), row.names = FALSE)
  cat(sprintf("Draws: %d rows, %d chain(s), %d parameters\n", nrow(d), nch, length(pars)))
  print(tab, digits = 3, row.names = FALSE)
  if (nch == 1) flags <- c(flags, "only one chain: R-hat cannot be computed; run >= 4 chains from dispersed starts for MCMC")
  for (i in which(tab$flag != "")) flags <- c(flags, paste0(tab$parameter[i], ": ", tab$flag[i]))
  if (length(pars) >= 2) {
    C <- cor(d[, pars], use = "pairwise.complete.obs")
    write.csv(data.frame(parameter = rownames(C), C, check.names = FALSE), file.path(od, "correlation_draws.csv"), row.names = FALSE)
    hc <- corr_flags(C, thr)
    if (nrow(hc)) {
      cat("\nHighly correlated parameter pairs (draws):\n"); print(hc, digits = 3, row.names = FALSE)
      for (i in seq_len(nrow(hc))) flags <- c(flags, sprintf("%s and %s correlated %.2f: weakly identified separately; report combinations or fix one with justification",
                                                             hc$param1[i], hc$param2[i], hc$correlation[i]))
    }
    png(file.path(od, "correlation_draws.png"), 900, 800, res = 120)
    k <- length(pars); par(mar = c(7, 7, 3, 2))
    image(1:k, 1:k, C[, k:1], zlim = c(-1, 1), col = hcl.colors(41, "Blue-Red 3"), axes = FALSE, xlab = "", ylab = "",
          main = "Posterior correlation")
    axis(1, 1:k, pars, las = 2, cex.axis = 0.8); axis(2, 1:k, rev(pars), las = 1, cex.axis = 0.8)
    for (i in 1:k) for (j in 1:k) text(i, k - j + 1, sprintf("%.2f", C[i, j]), cex = 0.7)
    dev.off()
  }
  if (nch > 1) {
    png(file.path(od, "trace.png"), 1200, 250 * min(length(pars), 6), res = 110)
    par(mfrow = c(min(length(pars), 6), 1), mar = c(2, 4, 1.5, 1))
    for (p in head(pars, 6)) {
      plot(NA, xlim = c(1, max(table(ch))), ylim = range(d[[p]], finite = TRUE), ylab = p, xlab = "", main = "")
      for (j in seq_along(unique(ch))) lines(d[[p]][ch == unique(ch)[j]], col = j)
    }
    dev.off()
  }
}

if (opts$vcov != "") {
  v <- read_csv_checked(opts$vcov, "vcov")
  nm <- v[[1]]; V <- as.matrix(v[, -1, drop = FALSE]); rownames(V) <- nm
  if (nrow(V) != ncol(V)) fail("vcov must be square (first column = names)")
  dv <- diag(V)
  if (any(!is.finite(dv) | dv <= 0)) flags <- c(flags, paste0("non-positive or missing variance for: ",
      paste(nm[!is.finite(dv) | dv <= 0], collapse = ", "), " - the Hessian failed; the fit may not have converged"))
  ok <- is.finite(dv) & dv > 0
  C <- V[ok, ok, drop = FALSE] / sqrt(outer(dv[ok], dv[ok]))
  ev <- eigen(C, symmetric = TRUE, only.values = TRUE)$values
  cond <- if (min(ev) > 0) max(ev) / min(ev) else Inf
  write.csv(data.frame(parameter = rownames(C), C, check.names = FALSE), file.path(od, "correlation_vcov.csv"), row.names = FALSE)
  cat(sprintf("\nCovariance: %d parameters, condition number of the correlation matrix %.3g\n", nrow(C), cond))
  print(round(C, 3))
  if (cond > 1000) flags <- c(flags, sprintf("condition number %.3g > 1000: some parameter combinations are poorly identified", cond))
  hc <- corr_flags(C, thr)
  for (i in seq_len(nrow(hc))) flags <- c(flags, sprintf("%s and %s correlated %.2f (vcov)", hc$param1[i], hc$param2[i], hc$correlation[i]))
}

if (opts$ppc != "") {
  p <- read_csv_checked(opts$ppc, "ppc")
  if (opts$`obs-col` == "") fail("--ppc needs --obs-col")
  need_cols(p, c(opts$`obs-col`, opts$`lo-col`, opts$`hi-col`), "ppc")
  y <- as.numeric(p[[opts$`obs-col`]]); lo <- as.numeric(p[[opts$`lo-col`]]); hi <- as.numeric(p[[opts$`hi-col`]])
  ok <- is.finite(y) & is.finite(lo) & is.finite(hi)
  side <- ifelse(y[ok] < lo[ok], -1, ifelse(y[ok] > hi[ok], 1, 0))
  inside <- mean(side == 0)
  rl <- rle(side); run <- if (any(rl$values != 0)) max(rl$lengths[rl$values != 0]) else 0
  lev <- as.numeric(opts$level)
  res <- data.frame(points = sum(ok), share_inside = inside, nominal = lev,
                    below = sum(side < 0), above = sum(side > 0), longest_run_outside = run)
  write.csv(res, file.path(od, "predictive_check.csv"), row.names = FALSE)
  cat("\nPredictive check:\n"); print(res, digits = 3, row.names = FALSE)
  if (inside < lev - 0.1) flags <- c(flags, sprintf("only %.0f%% of observations inside the %.0f%% predictive interval: intervals too narrow or model misspecified", 100 * inside, 100 * lev))
  if (run >= 5) flags <- c(flags, sprintf("%d consecutive observations outside the interval on one side: systematic misfit", run))
  if (abs(res$below - res$above) > 0.5 * max(1, res$below + res$above) && res$below + res$above >= 5)
    flags <- c(flags, "misfit mostly on one side: bias")
}

writeLines(if (length(flags)) paste("-", flags) else "- no diagnostic flags", file.path(od, "diagnostic_flags.txt"))
cat("\nFlags:\n", if (length(flags)) paste("-", flags, collapse = "\n") else "- none", "\n", sep = "")
cat("Wrote diagnostics to", od, "\n")
