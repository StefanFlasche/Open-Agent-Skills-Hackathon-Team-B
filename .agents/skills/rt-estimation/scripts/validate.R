# Validate the skill's scripts on simulated outbreaks with a known Rt.
#
#   Rscript validate.R [--scenarios all|baseline,delay_change,...] [--reps 3]
#                      [--nsim 200] [--python yes] [--out-dir validation]
#                      [--overdispersion auto|none] [--seed 1]
#
# Each replicate simulates infections with an overdispersed renewal process,
# tracks who infected whom, gives each infection an incubation period, a
# detection probability and a reporting delay, cuts the data at an extract
# date, and writes the files an agent would prepare: cases, contact-tracing
# pairs (found forwards from index cases), exposure windows and test results.
# It then runs fit_delay.R, estimate_rt.R and check_ascertainment.R exactly as
# an agent would, and compares with the truth:
#   - delays: true mean inside the fitted 95% interval
#   - Rt: 95% coverage, bias and MAE over the estimates flagged reliable
#   - warnings: does each scenario trigger the warning it should?
#
# Scenarios
#   baseline           R 1.8 -> 0.8 -> 1.25, GI 5, incubation 4, delay 4
#   delay_change       as baseline, reporting delay rises from 4 to 9 days at
#                      day 75 (overloaded system): stability warning expected
#   ascertainment_drop detection and testing halve from day 55: estimates are
#                      expected to dip; the testing-volume flag must fire
#   imports            R 0.9 with 25 imported infections per day (recorded):
#                      local R must be recovered below 1
#   small              about 300 cases, sparse pairs: must not crash, few
#                      reliable estimates with wide intervals
#   long_incubation    GI 6, incubation 9 (many negative serial intervals)
# Truths: infection-date R (cori_infection); onset-date R = R convolved with
# the incubation period (cori; growth methods over 14 days); case R by
# infector onset (wt). Onset-date truths are approximations.

args <- commandArgs(trailingOnly = TRUE)
opt <- function(k, default = NULL) {
  i <- match(paste0("--", k), args); if (is.na(i)) default else args[i + 1] }
here <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))))
source(file.path(here, "rt_lib.R"))
REPS <- as.integer(opt("reps", 3)); NSIM <- as.integer(opt("nsim", 200))
out_root <- opt("out-dir", "validation"); dir.create(out_root, FALSE, TRUE)
OD <- opt("overdispersion", "auto")
PY <- tolower(opt("python", "no")) %in% c("yes", "true", "1")
set.seed(as.integer(opt("seed", 1)))

base_sc <- list(
  days = 115, T = 90, seeds = 20, size = 20,
  R = function(t) ifelse(t < 35, 1.8, ifelse(t < 50, 1.8 - (t - 35) / 15, ifelse(t < 65, 0.8, 1.25))),
  GI = c(5, 2), INC = c(4, 1.8),
  rep_mean = function(day) rep(4, length(day)), rep_cv = 0.625,
  detect = function(day) rep(1, length(day)),
  imports = function(day) 0, background_tests = 400,
  n_pairs = 400, n_exposure = 500, expect = character(0), use_imported = TRUE)
SCENARIOS <- list(
  baseline = base_sc,
  delay_change = modifyList(base_sc, list(
    rep_mean = function(day) ifelse(day < 75, 4, 9),
    expect = c(estimate = "reporting delay changed"))),
  ascertainment_drop = modifyList(base_sc, list(
    detect = function(day) ifelse(day < 55, 1, 0.5),
    expect = c(ascertainment = "Testing volume changed|Week-on-week change in tests"))),
  imports = modifyList(base_sc, list(
    R = function(t) rep(0.9, length(t)), seeds = 25,
    imports = function(day) 25)),
  small = modifyList(base_sc, list(
    days = 90, T = 65, seeds = 3, size = 5,
    R = function(t) ifelse(t < 30, 1.4, 0.8), n_pairs = 40, n_exposure = 40)),
  long_incubation = modifyList(base_sc, list(GI = c(6, 2), INC = c(9, 3.5)))
)
sel <- opt("scenarios", "all")
if (sel != "all") SCENARIOS <- SCENARIOS[strsplit(sel, ",")[[1]]]

simulate <- function(sc, dir) {
  g_par <- DISTS$gamma$from_moments(sc$GI[1], sc$GI[2])
  w <- disc_gi("gamma", g_par, 30)
  inc_par <- DISTS$lognormal$from_moments(sc$INC[1], sc$INC[2])
  D <- sc$days
  I <- numeric(D); M <- numeric(D)            # local, imported infections
  I[1:3] <- sc$seeds
  for (t in seq_len(D)) {
    M[t] <- if (t > 3) rpois(1, sc$imports(t)) else 0
    if (t > 3) {
      s <- seq_len(min(t - 1, 30)); lam <- sum((I + M)[t - s] * w[s])
      I[t] <- rnbinom(1, mu = sc$R(t) * lam, size = sc$size)
    }
  }
  tot <- I + M
  n <- sum(tot)
  inf_day <- rep(seq_len(D), tot)
  imported <- unlist(lapply(seq_len(D), function(t) c(rep(t <= 3, I[t]), rep(TRUE, M[t]))))
  inf_t <- inf_day - runif(n)
  cs <- c(0, cumsum(tot)); infector <- rep(NA_integer_, n)
  for (t in 4:D) if (I[t] > 0) {
    s <- seq_len(min(t - 1, 30)); pr <- tot[t - s] * w[s]
    if (sum(pr) == 0) next
    d <- t - s[sample.int(length(s), I[t], TRUE, pr)]
    infector[cs[t] + seq_len(I[t])] <- cs[d] + ceiling(runif(I[t]) * tot[d])
  }
  onset_t <- inf_t + rlnorm(n, inc_par[1], exp(inc_par[2]))
  rm_ <- sc$rep_mean(floor(onset_t)); sh <- 1 / sc$rep_cv^2
  rep_t <- onset_t + rgamma(n, sh, sh / rm_)
  detected <- runif(n) < sc$detect(floor(onset_t))
  base <- as.Date("2026-01-01"); dday <- function(x) base + floor(x) - 1
  seen <- detected & floor(rep_t) <= sc$T
  cases <- data.frame(date_onset = dday(onset_t), date_reporting = dday(rep_t),
                      imported = as.integer(imported))[seen, ]
  cases$date_onset[runif(nrow(cases)) < 0.03] <- NA
  write.csv(cases, file.path(dir, "cases.csv"), row.names = FALSE)
  # tests: detected cases with onset by T are positive; background negatives
  # scale with testing capacity (= detection probability)
  pos <- data.frame(date_onset = dday(onset_t[detected & floor(onset_t) <= sc$T]), result = "positive")
  nd <- seq_len(sc$T)
  negn <- rpois(length(nd), sc$background_tests * sc$detect(nd))
  neg <- data.frame(date_onset = base + rep(nd, negn) - 1, result = rep("negative", sum(negn)))
  write.csv(rbind(pos, neg), file.path(dir, "tests.csv"), row.names = FALSE)
  # contact tracing pairs, forwards from detected index cases
  idx <- sample(which(seen))
  by_inf <- split(seq_len(n), factor(infector, levels = seq_len(n)))
  pf <- pt <- integer(0)
  for (j in idx) {
    kids <- by_inf[[j]]; kids <- kids[detected[kids] & floor(onset_t[kids]) <= sc$T]
    if (length(kids)) { pf <- c(pf, rep(j, length(kids))); pt <- c(pt, kids) }
    if (length(pt) >= sc$n_pairs) break
  }
  write.csv(data.frame(onset_infector = dday(onset_t[pf]), onset_infectee = dday(onset_t[pt])),
            file.path(dir, "pairs.csv"), row.names = FALSE)
  k <- sample(which(seen), min(sc$n_exposure, sum(seen)))
  write.csv(data.frame(exposure_start = dday(inf_t[k] - runif(length(k), 0, 3)),
                       exposure_end = dday(inf_t[k] + runif(length(k), 0, 3)),
                       date_onset = dday(onset_t[k])), file.path(dir, "incubation.csv"), row.names = FALSE)
  # truths
  p_inc <- pc_pmf(0:40, DISTS$lognormal$cdf, inc_par); p_inc <- p_inc / sum(p_inc)
  Lam <- lambda_of(tot, w); Rt <- sc$R(seq_len(D))
  # window ratio; undefined where the window holds < 12 expected cases
  win <- function(num, den, k) {
    d <- as.numeric(stats::filter(den, rep(1, k), sides = 1))
    ifelse(!is.na(d) & d >= 12, as.numeric(stats::filter(num, rep(1, k), sides = 1)) / d, NA)
  }
  conv <- function(x) vapply(seq_len(D), function(t) { d <- 0:min(40, t - 1); sum(p_inc[d + 1] * x[t - d]) }, 0)
  RL_on <- conv(Rt * Lam); L_on <- conv(Lam)
  Rc_inf <- vapply(seq_len(D), function(u) sum(w * sc$R(u + seq_along(w))), 0)
  # realised: what actually happened in this simulated epidemic
  kids_n <- tabulate(infector[!is.na(infector)], n)          # offspring per person
  kids_day <- vapply(seq_len(D), function(t) sum(kids_n[inf_day == t]), 0)
  list(truth = data.frame(date = base + seq_len(D) - 1,
                          infection = win(Rt * Lam, Lam, 7), onset = win(RL_on, L_on, 7),
                          onset14 = win(RL_on, L_on, 14), case = win(conv(Rc_inf * tot), conv(tot), 7),
                          infection_real = win(I, Lam, 7), onset_real = win(conv(I), L_on, 7),
                          onset14_real = win(conv(I), L_on, 14), case_real = win(conv(kids_day), conv(tot), 7)),
       T_end = as.character(base + sc$T - 1), n_pairs = length(pt), n_neg_si = sum(onset_t[pt] < onset_t[pf]))
}

run <- function(cmd_args, cmd = "Rscript") {
  out <- suppressWarnings(system2(cmd, cmd_args, stdout = TRUE, stderr = TRUE))
  st <- attr(out, "status")
  list(ok = is.null(st) || st == 0, out = out)
}
truth_for <- function(m, sfx = "") {
  g <- function(v) m[[paste0(v, sfx)]]
  ifelse(m$method == "cori_infection", g("infection"), ifelse(m$method == "wt", g("case"),
         ifelse(m$method %in% c("growth", "growth_report"), g("onset14"), g("onset"))))
}

all_rt <- list(); delays <- list(); warns <- list(); fails <- character()
for (scn in names(SCENARIOS)) for (r in seq_len(REPS)) {
  sc <- SCENARIOS[[scn]]
  dir <- file.path(out_root, scn, sprintf("rep%02d", r)); dir.create(dir, FALSE, TRUE)
  sim <- simulate(sc, dir)
  neg <- sim$n_neg_si > 0
  f1 <- run(c(file.path(here, "fit_delay.R"), "--input", file.path(dir, "pairs.csv"), "--primary", "onset_infector",
              "--secondary", "onset_infectee", "--truncation-date", sim$T_end,
              if (neg) c("--allow-negative", "yes"), "--out", file.path(dir, "si_fit.csv")))
  f2 <- run(c(file.path(here, "fit_delay.R"), "--input", file.path(dir, "incubation.csv"), "--primary-lower", "exposure_start",
              "--primary-upper", "exposure_end", "--secondary", "date_onset", "--truncation-date", sim$T_end,
              "--out", file.path(dir, "inc_fit.csv")))
  if (!f1$ok || !f2$ok) { fails <- c(fails, sprintf("%s rep %d: fit_delay failed", scn, r)); next }
  e <- run(c(file.path(here, "estimate_rt.R"), "--input", file.path(dir, "cases.csv"), "--report-col", "date_reporting",
             if (sc$use_imported) c("--imported-col", "imported"), "--gi-fit", file.path(dir, "si_fit.csv"),
             if (neg) c("--gi-from-si", "yes"), "--incubation-fit", file.path(dir, "inc_fit.csv"),
             "--nsim", NSIM, "--overdispersion", OD, "--end-date", sim$T_end, "--seed", r,
             "--out-dir", file.path(dir, "rt")))
  a <- run(c(file.path(here, "check_ascertainment.R"), "--tests", file.path(dir, "tests.csv"), "--date-col", "date_onset",
             "--result-col", "result", "--end-date", sim$T_end, "--out-dir", file.path(dir, "ascertainment")))
  if (!e$ok) { fails <- c(fails, sprintf("%s rep %d: estimate_rt failed: %s", scn, r, paste(tail(e$out, 3), collapse = " | "))); next }
  if (!a$ok) fails <- c(fails, sprintf("%s rep %d: check_ascertainment failed", scn, r))
  txt <- c(estimate = paste(e$out, collapse = "\n"), ascertainment = paste(a$out, collapse = "\n"))
  for (k in names(sc$expect))
    warns[[length(warns) + 1]] <- data.frame(scenario = scn, rep = r, expected = sc$expect[[k]],
                                             found = grepl(sc$expect[[k]], txt[[k]], ignore.case = TRUE))
  si <- read.csv(file.path(dir, "si_fit.csv")); si <- si[si$best, ]
  inc <- read.csv(file.path(dir, "inc_fit.csv")); inc <- inc[inc$best, ]
  delays[[length(delays) + 1]] <- data.frame(scenario = scn, rep = r,
    delay = c("serial interval", "incubation"), truth = c(sc$GI[1], sc$INC[1]),
    estimate = c(si$mean, inc$mean), covered = c(si$mean_lo <= sc$GI[1] & sc$GI[1] <= si$mean_hi,
                                                  inc$mean_lo <= sc$INC[1] & sc$INC[1] <= inc$mean_hi))
  est <- read.csv(file.path(dir, "rt", "rt_estimates.csv")); est$date <- as.Date(est$date)
  m <- merge(est, sim$truth, by = "date"); m$truth <- truth_for(m, "_real"); m$truth_input <- truth_for(m)
  m$scenario <- scn; m$rep <- r
  m$impl <- "R"
  keep_cols <- c("scenario", "rep", "impl", "date", "method", "median", "lo95", "hi95", "reliable", "truth", "truth_input")
  all_rt[[length(all_rt) + 1]] <- m[, keep_cols]
  if (PY && scn == "baseline") {
    gi_line <- grep("generation interval \\(gamma\\) mean|^Generation interval:", e$out, value = TRUE)[1]
    nums <- as.numeric(regmatches(gi_line, gregexpr("[0-9]+\\.[0-9]+", gi_line))[[1]])
    gi_ms <- tail(nums, 2)
    p <- run(c("-I", file.path(here, "python", "rt_estimate.py"), "estimate", "--input", file.path(dir, "cases.csv"),
               "--report-col", "date_reporting", "--imported-col", "imported",
               "--gi", sprintf("gamma:%.3f:%.3f:0.1:0.1", gi_ms[1], gi_ms[2]), "--nsim", min(NSIM, 100),
               "--end-date", sim$T_end, "--seed", r, "--out-dir", file.path(dir, "py")), cmd = "python3")
    if (!p$ok) fails <- c(fails, sprintf("python rep %d failed: %s", r, paste(tail(p$out, 2), collapse = " | "))) else {
      pe <- read.csv(file.path(dir, "py", "rt_estimates.csv")); pe$date <- as.Date(pe$date)
      pm <- merge(pe, sim$truth, by = "date"); pm$truth <- truth_for(pm, "_real"); pm$truth_input <- truth_for(pm)
      pm$scenario <- scn; pm$rep <- r
      pm$impl <- "Python"; pm$reliable <- pm$reliable %in% c(TRUE, "TRUE")
      all_rt[[length(all_rt) + 1]] <- pm[, keep_cols]
    }
  }
  cat(sprintf("%-18s rep %d: %d cases, %d pairs (%d negative SI)\n", scn, r,
              nrow(read.csv(file.path(dir, "cases.csv"))), sim$n_pairs, sim$n_neg_si))
}

rt <- do.call(rbind, all_rt)
rel <- rt[rt$reliable %in% TRUE & !is.na(rt$median) & !is.na(rt$truth), ]
rel$covered <- rel$truth >= rel$lo95 & rel$truth <= rel$hi95
rel$covered_input <- rel$truth_input >= rel$lo95 & rel$truth_input <= rel$hi95
summ <- do.call(rbind, lapply(split(rel, list(rel$scenario, rel$impl, rel$method), drop = TRUE), function(d) data.frame(
  scenario = d$scenario[1], impl = d$impl[1], method = d$method[1], n = nrow(d),
  coverage95 = round(mean(d$covered), 2), bias = round(mean(d$median - d$truth), 3),
  mae = round(mean(abs(d$median - d$truth)), 3), width95 = round(mean(d$hi95 - d$lo95), 3),
  coverage95_input = round(mean(d$covered_input), 2), bias_input = round(mean(d$median - d$truth_input), 3))))
summ <- summ[order(summ$scenario, summ$impl, summ$method), ]
write.csv(rt, file.path(out_root, "validation_rt_all.csv"), row.names = FALSE)
write.csv(summ, file.path(out_root, "validation_summary.csv"), row.names = FALSE)
dl <- do.call(rbind, delays); write.csv(dl, file.path(out_root, "validation_delays.csv"), row.names = FALSE)

cat(sprintf("\n=== Rt recovery over reliable estimates (%d replicates, overdispersion = %s) ===\n", REPS, OD))
cat("coverage95/bias: against the realised Rt of the simulated epidemic (what data can show);\n",
    "*_input: against the Rt used to generate it (includes process noise no method can see)\n", sep = "")
print(summ, row.names = FALSE)
cat("\n=== Delay means: share of replicates with the truth inside the 95% interval ===\n")
print(aggregate(cbind(estimate, covered) ~ scenario + delay + truth, dl, mean), row.names = FALSE)
if (length(warns)) {
  w <- do.call(rbind, warns)
  cat("\n=== Expected warnings ===\n")
  print(aggregate(found ~ scenario + expected, w, mean), row.names = FALSE)
  write.csv(w, file.path(out_root, "validation_warnings.csv"), row.names = FALSE)
}
if (length(fails)) { cat("\n=== FAILURES ===\n"); cat(fails, sep = "\n") } else cat("\nNo script failures.\n")
cat("Outputs in", normalizePath(out_root), "\n")
