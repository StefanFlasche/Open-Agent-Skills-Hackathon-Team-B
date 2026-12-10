#!/usr/bin/env Rscript
# Tests for the uncertainty-analysis scripts. Run: Rscript scripts/tests/run_tests.R
get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
TD <- get_script_dir(); SD <- dirname(TD)
source(file.path(SD, "uncert_lib.R"))
tmp <- tempfile("unc_tests"); dir.create(tmp); setwd(tmp)  # default outputs never land in the repo
pass <- 0; failn <- 0
check <- function(name, ok) {
  if (isTRUE(ok)) { pass <<- pass + 1; cat("PASS", name, "\n") }
  else { failn <<- failn + 1; cat("FAIL", name, "\n") }
}
rs <- function(script, args) {
  out <- suppressWarnings(system2("Rscript", c(file.path(SD, script), args), stdout = TRUE, stderr = TRUE))
  list(status = attr(out, "status") %||% 0, out = paste(out, collapse = "\n"))
}
`%||%` <- function(a, b) if (is.null(a)) b else a
wcsv <- function(d, f) { p <- file.path(tmp, f); write.csv(d, p, row.names = FALSE); p }

## 1. dist_from_ci recovers known parameters
truth <- list(normal = c(2, 0.5), lognormal = c(0.3, 0.4), gamma = c(4, 2),
              weibull = c(2.5, 3), beta = c(8, 12))
for (f in names(truth)) {
  p <- truth[[f]]; q <- qdist(f, c(0.025, 0.5, 0.975), p[1], p[2])
  fit <- dist_from_ci(f, q[2], q[1], q[3])
  check(paste("dist_from_ci recovers", f), max(abs(c(fit$p1, fit$p2) - p) / abs(p)) < 0.01 && fit$mismatch < 1e-3)
}
# mean-type estimate
q <- qgamma(c(0.025, 0.975), 4, 2)
fit <- dist_from_ci("gamma", 2, q[1], q[2], estimate_type = "mean")
check("dist_from_ci with mean estimate", abs(fit$p1 - 4) / 4 < 0.02)
# 90% interval
q <- qlnorm(c(0.05, 0.5, 0.95), 1, 0.2)
fit <- dist_from_ci("lognormal", q[2], q[1], q[3], level = 0.9)
check("dist_from_ci with 90% interval", abs(fit$p2 - 0.2) < 0.002)
# a skewed interval that a normal cannot match gives a large mismatch
fit <- dist_from_ci("normal", 1, 0.9, 3)
check("mismatch flags a family that cannot fit", fit$mismatch > 0.05)

## 2. sampling
set.seed(1)
spec <- data.frame(name = c("a", "b", "c"), family = c("normal", "gamma", "fixed"),
                   p1 = c(0, 2, 5), p2 = c(1, 1, NA), stringsAsFactors = FALSE)
X <- draw_params(spec, 2000, "lhs")
check("LHS marginal normal", suppressWarnings(ks.test(X$a, "pnorm"))$p.value > 0.05)
check("LHS marginal gamma", suppressWarnings(ks.test(X$b, "pgamma", 2, 1))$p.value > 0.05)
check("LHS stratified (one draw per stratum)", all(table(cut(pnorm(X$a), seq(0, 1, length.out = 2001))) == 1))
check("fixed parameter constant", all(X$c == 5))
C <- matrix(c(1, 0.7, 0.7, 1), 2, dimnames = list(c("a", "b"), c("a", "b")))
X2 <- draw_params(spec, 2000, "lhs", corr = C)
check("rank correlation imposed", abs(cor(X2$a, X2$b, method = "spearman") - 0.7) < 0.05)
check("marginals kept after correlation", isTRUE(all.equal(sort(X2$a), sort(X$a))) ||
        suppressWarnings(ks.test(X2$a, "pnorm"))$p.value > 0.05)
joint <- data.frame(u = rnorm(500)); joint$v <- joint$u + rnorm(500, 0, 0.1)
X3 <- draw_params(spec, 1000, "mc", joint = joint)
check("joint draws keep their correlation", cor(X3$u, X3$v) > 0.95)

## 3. sensitivity measures
set.seed(2)
Xs <- data.frame(x1 = runif(2000), x2 = runif(2000), x3 = runif(2000))
y <- 5 * Xs$x1 + 1 * Xs$x2 + rnorm(2000, 0, 0.1)
pr <- prcc(Xs, y)
check("PRCC ranks influential parameters first", pr$parameter[which.max(abs(pr$prcc))] == "x1" &&
        abs(pr$prcc[pr$parameter == "x3"]) < 0.1)
fo <- first_order_binned(Xs, y)
check("first-order shares near analytic values (0.96, 0.04, 0)",
      abs(fo["x1"] - 25 / 26) < 0.05 && abs(fo["x2"] - 1 / 26) < 0.03 && fo["x3"] < 0.02)
check("PRCC handles a single parameter", nrow(prcc(Xs["x1"], y)) == 1)

## 4. CLI: params_from_ci
p_ok <- wcsv(data.frame(name = c("R", "gi"), family = c("lognormal", "gamma"),
                        estimate = c(1.3, 5), lo = c(1.1, 4), hi = c(1.5, 6.2), source = c("x", "y")), "p.csv")
r <- rs("params_from_ci.R", c("--input", p_ok, "--out", file.path(tmp, "pf.csv")))
check("params_from_ci runs", r$status == 0 && file.exists(file.path(tmp, "pf.csv")))
r <- rs("params_from_ci.R", c("--input", wcsv(data.frame(name = "a", family = "cauchy", estimate = 1, lo = 0, hi = 2), "bad1.csv"), "--out", file.path(tmp, "x.csv")))
check("unknown family rejected clearly", r$status != 0 && grepl("unknown family", r$out))
r <- rs("params_from_ci.R", c("--input", wcsv(data.frame(name = "a", family = "gamma", estimate = 1, lo = 2, hi = 1), "bad2.csv"), "--out", file.path(tmp, "x.csv")))
check("lo >= hi rejected clearly", r$status != 0 && grepl("parameter 'a'", r$out))
r <- rs("params_from_ci.R", c("--input", wcsv(data.frame(name = "a", family = "beta", estimate = 0.5, lo = 0.2, hi = 1.2), "bad3.csv"), "--out", file.path(tmp, "x.csv")))
check("beta outside (0,1) rejected", r$status != 0 && grepl("beta", r$out))
r <- rs("params_from_ci.R", c("--input", wcsv(data.frame(nm = "a"), "bad4.csv")))
check("missing column rejected", r$status != 0 && grepl("missing column", r$out))
r <- rs("params_from_ci.R", c("--input", wcsv(data.frame(name = "a", family = "normal", estimate = 1, lo = 0.9, hi = 3), "skew.csv"), "--out", file.path(tmp, "x.csv")))
check("mismatch warning printed", r$status == 0 && grepl("cannot reproduce", r$out))

## 5. CLI: sensitivity design / analyse (language-neutral route) and run
pf <- file.path(tmp, "pf.csv")
r <- rs("sensitivity.R", c("design", "--params", pf, "--n", "300", "--out", file.path(tmp, "design.csv")))
d <- read.csv(file.path(tmp, "design.csv"))
check("design has samples and one-way rows", r$status == 0 && sum(d$type == "sample") == 300 &&
        sum(d$type == "base") == 1 && sum(d$type %in% c("low", "high")) == 4)
o <- data.frame(run = d$run, out = d$R * 10 + d$gi)  # external model stand-in
r <- rs("sensitivity.R", c("analyse", "--design", file.path(tmp, "design.csv"), "--outputs",
                           wcsv(o, "outputs.csv"), "--threshold", "15", "--out-dir", file.path(tmp, "an")))
tor <- read.csv(file.path(tmp, "an", "tornado.csv"))
check("analyse writes summary, indices, tornado", r$status == 0 &&
        all(file.exists(file.path(tmp, "an", c("output_summary.csv", "sensitivity_indices.csv", "tornado.csv")))))
check("tornado swing correct", abs(tor$swing[tor$parameter == "gi"] -
        diff(qgamma(c(0.025, 0.975), read.csv(pf)$p1[2], read.csv(pf)$p2[2]))) < 1e-6)
r <- rs("sensitivity.R", c("run", "--params", wcsv(data.frame(name = c("R", "gi_mean", "gi_sd", "report", "cases0"),
         family = c("lognormal", "normal", "lognormal", "beta", "fixed"), p1 = c(0.3, 2.8, 0.36, 13, 1500),
         p2 = c(0.02, 0.07, 0.04, 8.5, NA)), "pp.csv"), "--model", file.path(SD, "examples", "projection_model.R"),
         "--n", "200", "--out-dir", file.path(tmp, "run")))
check("run with example model", r$status == 0 && file.exists(file.path(tmp, "run", "sensitivity_cases_week4.png")))
r <- rs("sensitivity.R", c("design", "--params", p_ok))
check("design refuses unfitted parameters", r$status != 0 && grepl("params_from_ci", r$out))
bad_c <- data.frame(name = c("R", "gi"), R = c(1, 1.2), gi = c(1.2, 1))
r <- rs("sensitivity.R", c("design", "--params", pf, "--corr", wcsv(bad_c, "c.csv"), "--out", file.path(tmp, "x.csv")))
check("invalid correlation rejected", r$status != 0 && grepl("correlation", r$out))
r <- rs("sensitivity.R", c("foo"))
check("unknown subcommand rejected", r$status != 0)
r <- rs("sensitivity.R", c("design", "--params", pf, "--n", "3"))
check("too few draws rejected", r$status != 0 && grepl("--n", r$out))

## 6. CLI: combine_models
set.seed(3)
a <- wcsv(data.frame(R = rlnorm(400, log(1.3), 0.03)), "ma.csv")
b <- wcsv(data.frame(R = rlnorm(400, log(0.95), 0.03)), "mb.csv")
r <- rs("combine_models.R", c("--draws", paste(a, b, sep = ","), "--labels", "A,B", "--col", "R",
                              "--threshold", "1", "--out-dir", file.path(tmp, "cm")))
dis <- read.csv(file.path(tmp, "cm", "model_disagreement.csv"))
check("combine flags conflicting conclusions", r$status == 0 && dis$conclusion_differs && dis$intervals_disjoint)
r <- rs("combine_models.R", c("--draws", a, "--col", "R"))
check("combine needs two models", r$status != 0)
r <- rs("combine_models.R", c("--draws", paste(a, b, sep = ","), "--col", "R", "--weights", "1,-1"))
check("negative weights rejected", r$status != 0)

## 7. bias analysis
r <- rs("bias_analysis.R", c("evalue", "--estimate", "3.9", "--lo", "1.8", "--hi", "8.7", "--type", "RR"))
check("E-value matches published example (7.26, CI 3.00)", r$status == 0 && grepl("estimate: 7.26", r$out) && grepl("closest to 1: 3.00", r$out))
r <- rs("bias_analysis.R", c("evalue", "--estimate", "0.8", "--lo", "0.6", "--hi", "1.1", "--type", "RR"))
check("E-value 1 when CI includes null", grepl("closest to 1: 1.00", r$out))
r <- rs("bias_analysis.R", c("evalue", "--estimate", "-1"))
check("negative ratio rejected", r$status != 0)
r <- rs("bias_analysis.R", c("misclass", "--a", "200", "--b", "100", "--c", "300", "--d", "400", "--se", "1", "--sp", "1",
                             "--n", "500", "--out", file.path(tmp, "mc.csv")))
mc <- read.csv(file.path(tmp, "mc.csv"))
check("perfect classification leaves OR unchanged", abs(mc$median[2] - (200 * 400) / (100 * 300)) < 1e-6)
# simulate true table, misclassify exposure non-differentially, then correct
tru <- c(a = 400, b = 600, c = 200, d = 800); Se <- 0.8; Sp <- 0.9
obs <- c(a = Se * 400 + (1 - Sp) * 600, b = (1 - Se) * 400 + Sp * 600, c = Se * 200 + (1 - Sp) * 800, d = (1 - Se) * 200 + Sp * 800)
r <- rs("bias_analysis.R", c("misclass", "--a", obs[["a"]], "--b", obs[["b"]], "--c", obs[["c"]], "--d", obs[["d"]],
                             "--se", "0.8", "--sp", "0.9", "--n", "500", "--out", file.path(tmp, "mc2.csv")))
mc2 <- read.csv(file.path(tmp, "mc2.csv"))
check("misclassification correction recovers the true OR", abs(mc2$median[2] - (400 * 800) / (600 * 200)) < 1e-6)
r <- rs("bias_analysis.R", c("misclass", "--a", "5", "--b", "100", "--c", "300", "--d", "40", "--se", "beta,2,20", "--sp", "uniform,0.1,0.3"))
check("impossible bias parameters reported", r$status != 0 || grepl("impossible", r$out))
r <- rs("bias_analysis.R", c("misclass", "--a", "5", "--b", "10", "--c", "30", "--d", "40", "--se", "gauss,1,2", "--sp", "1"))
check("unknown distribution rejected", r$status != 0 && grepl("unknown distribution", r$out))

## 8. Rubin's rules
mi <- data.frame(imputation = 1:5, estimate = c(1, 1.2, 0.8, 1.1, 0.9), se = 0.2)
r <- rs("pool_imputations.R", c("--input", wcsv(mi, "mi.csv"), "--out", file.path(tmp, "pooled.csv")))
pl <- read.csv(file.path(tmp, "pooled.csv"))
Tv <- 0.04 + 1.2 * var(mi$estimate)
check("Rubin's rules pooled variance", r$status == 0 && abs(pl$estimate - 1) < 1e-9 && abs(pl$se - sqrt(Tv)) < 1e-9)
r <- rs("pool_imputations.R", c("--input", wcsv(mi[1, ], "mi1.csv")))
check("single imputation rejected", r$status != 0 && grepl("at least 2", r$out))

cat(sprintf("\n%d passed, %d failed\n", pass, failn))
quit(status = if (failn) 1 else 0)
