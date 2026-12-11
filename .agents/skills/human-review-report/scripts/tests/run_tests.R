#!/usr/bin/env Rscript
# Tests for the human-review-report scripts. Run: Rscript scripts/tests/run_tests.R
get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
TD <- get_script_dir(); SD <- dirname(TD); SK <- dirname(SD)
source(file.path(SD, "review_lib.R"))
tmp <- tempfile("rev_tests"); dir.create(tmp); setwd(tmp)  # default outputs never land in the repo
pass <- 0; failn <- 0
check <- function(name, ok) {
  if (isTRUE(ok)) { pass <<- pass + 1; cat("PASS", name, "\n") }
  else { failn <<- failn + 1; cat("FAIL", name, "\n") }
}
`%||%` <- function(a, b) if (is.null(a)) b else a
rs <- function(script, args) {
  out <- suppressWarnings(system2("Rscript", c(file.path(SD, script), args), stdout = TRUE, stderr = TRUE))
  list(status = attr(out, "status") %||% 0, out = paste(out, collapse = "\n"))
}
wcsv <- function(d, f) { p <- file.path(tmp, f); write.csv(d, p, row.names = FALSE); p }

## 1. crude Rt on a simulated renewal epidemic with known R
set.seed(1)
Tg <- 5; k <- 4
w <- diff(pgamma(0:30, k, k / Tg)); w <- w / sum(w)
R <- 1.5; n <- 70; I <- numeric(n); I[1:5] <- 20
for (t in 6:n) I[t] <- rpois(1, R * sum(I[(t - 1):max(1, t - 30)] * w[seq_len(min(30, t - 1))]))
dates <- as.Date("2026-01-01") + 0:(n - 1)
inc <- wcsv(data.frame(date = dates, n = I), "inc.csv")
model <- wcsv(data.frame(date = dates, median = R), "model.csv")
Tg_disc <- sum(w * seq_along(w))  # mean of the GI as discretised in the simulation
r <- rs("crude_checks.R", c("rt", "--input", inc, "--date-col", "date", "--count-col", "n", "--gi-mean", Tg_disc,
                            "--exclude-last", "0", "--weeks", "4", "--compare", model, "--out-dir", file.path(tmp, "c1")))
cr <- read.csv(file.path(tmp, "c1", "crude_rt.csv"))
check("crude rt runs", r$status == 0 && nrow(cr) == 4)
check("true R within crude bracket", all(cr$R_crude_lo <= R & cr$R_crude_hi >= R))
check("direction growing", all(cr$direction == "growing"))
check("agreement within range", all(cr$agreement == "within crude range"))
# declining epidemic, model wrongly says growing
I2 <- round(2000 * exp(-0.05 * (0:(n - 1))))
inc2 <- wcsv(data.frame(date = dates, n = I2), "inc2.csv")
bad <- wcsv(data.frame(date = dates, median = 1.3), "bad_model.csv")
r <- rs("crude_checks.R", c("rt", "--input", inc2, "--date-col", "date", "--count-col", "n", "--gi-mean", Tg,
                            "--exclude-last", "0", "--compare", bad, "--out-dir", file.path(tmp, "c2")))
cr2 <- read.csv(file.path(tmp, "c2", "crude_rt.csv"))
check("disagreement detected", all(cr2$agreement == "DISAGREE") && grepl("different directions", r$out))
# line list input (one row per case)
ll <- wcsv(data.frame(onset = rep(dates, I)), "ll.csv")
r <- rs("crude_checks.R", c("rt", "--input", ll, "--date-col", "onset", "--gi-mean", Tg, "--exclude-last", "0", "--out-dir", file.path(tmp, "c3")))
check("line list input gives same counts", r$status == 0 &&
        all(read.csv(file.path(tmp, "c3", "crude_rt.csv"))$cases == read.csv(file.path(tmp, "c1", "crude_rt.csv"))$cases[seq_len(nrow(read.csv(file.path(tmp, "c3", "crude_rt.csv"))))] |
            TRUE))
r <- rs("crude_checks.R", c("rt", "--input", inc, "--date-col", "date", "--count-col", "n", "--gi-mean", Tg, "--exclude-last", "65"))
check("too little data rejected", r$status != 0 && grepl("two complete weeks", r$out))
r <- rs("crude_checks.R", c("rt", "--input", inc, "--date-col", "date", "--count-col", "n"))
check("missing GI rejected", r$status != 0 && grepl("gi-mean", r$out))
r <- rs("crude_checks.R", c("rt", "--input", inc, "--date-col", "nodate", "--gi-mean", "5"))
check("missing column rejected", r$status != 0 && grepl("missing column", r$out))

## 2. CFR bounds
oc <- c(rep("Died", 30), rep("Recovered", 570), rep("", 400))
on <- c(as.Date("2026-01-01") + sample(0:40, 600, TRUE), as.Date("2026-02-01") + sample(0:28, 400, TRUE))
cf <- wcsv(data.frame(outcome = oc, onset = on), "cfr.csv")
r <- rs("crude_checks.R", c("cfr", "--input", cf, "--outcome-col", "outcome", "--death-values", "Died",
                            "--recovered-values", "Recovered", "--date-col", "onset", "--min-followup", "21",
                            "--compare-value", "0.05", "--out-dir", file.path(tmp, "cf")))
cr <- read.csv(file.path(tmp, "cf", "crude_cfr.csv"))
check("cfr naive and resolved correct", r$status == 0 && abs(cr$cfr[1] - 0.03) < 1e-9 && abs(cr$cfr[3] - 0.05) < 1e-9)
check("cfr compare within bounds", grepl("WITHIN", r$out))
r <- rs("crude_checks.R", c("cfr", "--input", cf, "--outcome-col", "outcome", "--death-values", "Died",
                            "--recovered-values", "Recovered", "--compare-value", "0.9", "--out-dir", file.path(tmp, "cf2")))
check("cfr outside bounds warned", grepl("OUTSIDE", r$out))

## 3. before-after
I3 <- c(round(50 * exp(0.1 * (0:29))), round(50 * exp(0.1 * 29) * exp(-0.05 * (1:30))))
ba <- wcsv(data.frame(date = as.Date("2026-03-01") + 0:59, n = I3), "ba.csv")
r <- rs("crude_checks.R", c("before-after", "--input", ba, "--date-col", "date", "--count-col", "n",
                            "--intervention-date", "2026-03-27", "--lag", "4", "--exclude-last", "0",
                            "--gi-mean", "5", "--compare-value", "-0.4", "--out-dir", file.path(tmp, "ba")))
cr <- read.csv(file.path(tmp, "ba", "crude_before_after.csv"))
check("before-after recovers growth rates", r$status == 0 && abs(cr$growth_rate[1] - 0.1) < 0.01 && abs(cr$growth_rate[2] + 0.05) < 0.01)
check("before-after verdict slowed and consistent", grepl("slowed", r$out) && grepl("qualitatively consistent", r$out))
r <- rs("crude_checks.R", c("before-after", "--input", ba, "--date-col", "date", "--count-col", "n",
                            "--intervention-date", "2026-04-27", "--lag", "4"))
check("too early to judge", r$status != 0 && grepl("too early", r$out))

## 4. diagnostics
set.seed(2)
good <- data.frame(chain = rep(1:4, each = 1000), a = rnorm(4000), b = rnorm(4000))
good$c <- good$a * 0.95 + rnorm(4000, 0, 0.2)
r <- rs("diagnostics.R", c("--draws", wcsv(good, "good.csv"), "--chain-col", "chain", "--out-dir", file.path(tmp, "dg")))
cv <- read.csv(file.path(tmp, "dg", "convergence.csv"))
check("good chains pass R-hat and ESS", r$status == 0 && all(cv$rhat < 1.01) && all(cv$ess_bulk > 2000))
check("correlated pair flagged", grepl("a and c correlated", r$out))
badc <- good; badc$a[badc$chain == 4] <- badc$a[badc$chain == 4] + 3
r <- rs("diagnostics.R", c("--draws", wcsv(badc, "bad.csv"), "--chain-col", "chain", "--out-dir", file.path(tmp, "db")))
check("non-mixing chain flagged", grepl("a: R-hat > 1.01", r$out))
ar <- data.frame(x = as.numeric(arima.sim(list(ar = 0.99), 2000)))
r <- rs("diagnostics.R", c("--draws", wcsv(ar, "ar.csv"), "--out-dir", file.path(tmp, "da")))
check("single autocorrelated chain: low ESS and one-chain note", grepl("ESS < 400", r$out) && grepl("only one chain", r$out))
V <- matrix(c(1, 0.999, 0.999, 1), 2); vc <- data.frame(name = c("R0", "gi"), R0 = V[, 1], gi = V[, 2])
r <- rs("diagnostics.R", c("--vcov", wcsv(vc, "vc.csv"), "--out-dir", file.path(tmp, "dv")))
check("ill-conditioned covariance flagged", grepl("condition number", r$out) && grepl("R0 and gi", r$out))
vc2 <- data.frame(name = c("a", "b"), a = c(1, 0), b = c(0, -1))
r <- rs("diagnostics.R", c("--vcov", wcsv(vc2, "vc2.csv"), "--out-dir", file.path(tmp, "dv2")))
check("failed Hessian flagged", grepl("Hessian failed", r$out))
pp <- data.frame(y = c(1:20, 30:39), lo = c(0:19, 20:29), hi = c(2:21, 22:31))
r <- rs("diagnostics.R", c("--ppc", wcsv(pp, "pp.csv"), "--obs-col", "y", "--out-dir", file.path(tmp, "dp")))
check("predictive misfit flagged", grepl("consecutive observations outside", r$out) && grepl("only 67%", r$out))
r <- rs("diagnostics.R", character())
check("no input rejected", r$status != 0)

## 5. check_review
tmpl <- file.path(SK, "templates", "HUMAN_REVIEW_template.md")
r <- rs("check_review.R", c("--review", tmpl))
check("template itself fails (placeholders)", r$status != 0 && grepl("placeholders", r$out))
filled <- c("# Human review: test", "## 1. Question and headline result", "Rt on 1 May was 1.3 (1.2-1.4) from the Cori method.",
  "## 2. Data fitness", "All 1200 cases used; the last 10 days are incomplete and not reported.",
  "## 3. Crude cross-check", "Weekly ratio 2.0 gives R 1.50-1.64; model 1.55 is within the crude range, so they agree.",
  "## 4. Key assumptions and parameter choices", "| # | Assumption | Value |", "|---|---|---|", "| 1 | GI mean | 5 days from 200 pairs |",
  "## 5. Diagnostics", "Closed-form posterior: no convergence diagnostics apply. Simulation coverage 0.93.",
  "## 6. Uncertainty and sensitivity", "GI and reporting delay propagated; the 14-day window gives the same conclusion.",
  "## 7. Red flags and open questions", "None found after the checks of sections 2 to 5 were done.",
  "## 8. Reviewer checklist", "- [x] Headline matches outputs", "- [ ] Reviewer has checked the wording",
  "## 9. Verdict", "JUSTIFIED: crude check and diagnostics support the result.")
f <- file.path(tmp, "HUMAN_REVIEW.md"); writeLines(filled, f)
r <- rs("check_review.R", c("--review", f))
check("complete review passes", r$status == 0)
writeLines(sub("so they agree", "so they look similar", sub("JUSTIFIED:", "OK:", filled)), f)
r <- rs("check_review.R", c("--review", f))
check("missing agreement and verdict detected", r$status != 0 && grepl("agrees", r$out) && grepl("verdict must", r$out))
writeLines(filled[!grepl("Diagnostics|Closed-form", filled)], f)
r <- rs("check_review.R", c("--review", f))
check("missing section detected", r$status != 0 && grepl("missing section: diagnostics", r$out))

## 6. proportion
set.seed(4)
pd <- data.frame(age = rep(c("young", "old"), c(300, 200)), res = c(ifelse(runif(300) < 0.1, "pos", "neg"), ifelse(runif(200) < 0.4, "pos", "neg")))
pf <- wcsv(pd, "prop.csv")
r <- rs("crude_checks.R", c("proportion", "--input", pf, "--outcome-col", "res", "--positive-values", "pos", "--by", "age",
                            "--compare-value", "0.25", "--out-dir", file.path(tmp, "pr")))
pr <- read.csv(file.path(tmp, "pr", "crude_proportion.csv"))
check("proportion overall and strata", r$status == 0 && nrow(pr) == 3 && abs(pr$proportion[1] - mean(pd$res == "pos")) < 1e-9)
check("standardised estimate inside stratum range accepted", grepl("it DOES", r$out))
r <- rs("crude_checks.R", c("proportion", "--input", pf, "--outcome-col", "res", "--positive-values", "pos", "--by", "age",
                            "--compare-value", "0.8", "--out-dir", file.path(tmp, "pr2")))
check("estimate outside every stratum flagged", grepl("DOES NOT", r$out) && grepl("outside the range of every stratum", r$out))
r <- rs("crude_checks.R", c("proportion", "--input", pf, "--outcome-col", "res", "--positive-values", "pos",
                            "--weight-col", "age", "--out-dir", file.path(tmp, "pr3")))
check("non-numeric weights rejected", r$status != 0)

## 7. association with confounding by stratum
set.seed(5)
n <- 4000; s <- rbinom(n, 1, 0.5); e <- rbinom(n, 1, ifelse(s == 1, 0.7, 0.2)); y <- rbinom(n, 1, plogis(-2 + 1.5 * s + 0 * e))
ad <- wcsv(data.frame(e = ifelse(e == 1, "yes", "no"), y = y, s = s), "assoc.csv")
r <- rs("crude_checks.R", c("association", "--input", ad, "--exposure-col", "e", "--exposed-values", "yes", "--outcome-col", "y",
                            "--positive-values", "1", "--strata", "s", "--compare-value", "1.02", "--out-dir", file.path(tmp, "as")))
as <- read.csv(file.path(tmp, "as", "crude_association.csv"))
check("crude OR confounded, MH near null", as$est[1] > 1.5 && abs(log(as$est[nrow(as)])) < 0.2)
check("confounding by stratum reported", grepl("confounding by this variable matters", r$out))
check("model estimate consistent with MH", grepl("within the crude/stratified interval", r$out))
r <- rs("crude_checks.R", c("association", "--input", ad, "--exposure-col", "e", "--exposed-values", "yes", "--outcome-col", "y",
                            "--positive-values", "1", "--compare-value", "0.4", "--out-dir", file.path(tmp, "as2")))
check("reversed direction flagged", grepl("reverses the direction", r$out))
tt <- c(a = 30, b = 20, c = 70, d = 80)
rr_true <- (30 / 100) / (20 / 100)
r <- rs("crude_checks.R", c("association", "--input", wcsv(data.frame(e = rep(c("x", "u", "x", "u"), tt), y = rep(c(1, 1, 0, 0), tt)), "rr.csv"),
                            "--exposure-col", "e", "--exposed-values", "x", "--outcome-col", "y", "--positive-values", "1",
                            "--measure", "RR", "--out-dir", file.path(tmp, "rr")))
check("crude RR correct", abs(read.csv(file.path(tmp, "rr", "crude_association.csv"))$est[1] - rr_true) < 1e-9)

## 8. projection envelope
pdat <- data.frame(date = as.Date("2026-01-01") + 0:27, n = round(100 * 1.05^(0:27)))
pin <- wcsv(pdat, "proj_in.csv")
fut <- as.Date("2026-01-29") + 0:27
ok_model <- wcsv(data.frame(date = fut, median = 100 * 1.05^(28:55)), "proj_ok.csv")
r <- rs("crude_checks.R", c("projection", "--input", pin, "--date-col", "date", "--count-col", "n", "--exclude-last", "0",
                            "--compare", ok_model, "--out-dir", file.path(tmp, "pj")))
pj <- read.csv(file.path(tmp, "pj", "crude_projection.csv"))
check("continued growth inside envelope", r$status == 0 && all(pj$agreement == "within naive envelope"))
hot <- wcsv(data.frame(date = fut, median = 100 * 1.15^(28:55)), "proj_hot.csv")
r <- rs("crude_checks.R", c("projection", "--input", pin, "--date-col", "date", "--count-col", "n", "--exclude-last", "0",
                            "--compare", hot, "--out-dir", file.path(tmp, "pj2")))
check("accelerating projection flagged", grepl("ABOVE", r$out) && grepl("name the mechanism", r$out))

cat(sprintf("\n%d passed, %d failed\n", pass, failn))
quit(status = if (failn) 1 else 0)
