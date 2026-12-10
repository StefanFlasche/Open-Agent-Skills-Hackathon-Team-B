#!/usr/bin/env Rscript
# Crude, transparent cross-checks of a rigorous model result. Each uses only
# counts and arithmetic a reviewer can redo by hand, gives a range (not a
# point), and says whether the rigorous result is qualitatively consistent.
#
#   rt            week-on-week ratio of cases -> growth rate -> R bracket
#   cfr           naive, resolved-case and mature-cohort CFR, with bounds
#   before-after  growth rate before vs after an intervention (with lag)
#
# Usage:
#   Rscript crude_checks.R rt --input cases.csv --date-col date_onset \
#       [--count-col n] --gi-mean 2.8 [--exclude-last 7] [--weeks 8] \
#       [--end-date YYYY-MM-DD] [--compare rt_estimates.csv \
#        --compare-col median [--compare-date-col date] [--compare-filter method=cori]] \
#       --out-dir review/crude
#   Rscript crude_checks.R cfr --input cases.csv --outcome-col outcome \
#       --death-values Died --recovered-values Recovered \
#       [--date-col date_onset --min-followup 21 --end-date YYYY-MM-DD] \
#       [--compare-value 0.031] --out-dir review/crude
#   Rscript crude_checks.R before-after --input cases.csv --date-col date_onset \
#       --intervention-date YYYY-MM-DD --lag 3 [--window 14] [--gi-mean 2.8] \
#       [--exclude-last 7] [--compare-value -0.4] --out-dir review/crude

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "review_lib.R"))

args <- commandArgs(TRUE)
cmds <- c("rt", "cfr", "before-after")
if (!length(args) || !args[1] %in% cmds) fail("first argument must be one of: ", paste(cmds, collapse = ", "))
cmd <- args[1]
opts <- parse_args(args[-1], list(input = "", `date-col` = "", `count-col` = "",
  `gi-mean` = "", `exclude-last` = "7", weeks = "8", `end-date` = "", compare = "",
  `compare-col` = "median", `compare-date-col` = "date", `compare-filter` = "",
  `compare-value` = "", `outcome-col` = "", `death-values` = "", `recovered-values` = "",
  `min-followup` = "", `intervention-date` = "", lag = "0", window = "14",
  `out-dir` = "crude_checks"))
num <- function(x, what, lo = -Inf) {
  v <- suppressWarnings(as.numeric(x))
  if (!is.finite(v) || v < lo) fail("--", what, " must be a number", if (lo > -Inf) paste0(" >= ", lo))
  v
}
dir.create(opts$`out-dir`, showWarnings = FALSE, recursive = TRUE)
d <- read_csv_checked(opts$input, "input")

daily_counts <- function(d) {
  if (opts$`date-col` == "") fail("--date-col is required")
  need_cols(d, opts$`date-col`, "input")
  dt <- parse_dates(d[[opts$`date-col`]], opts$`date-col`)
  w <- if (opts$`count-col` != "") {
    need_cols(d, opts$`count-col`, "input")
    v <- suppressWarnings(as.numeric(d[[opts$`count-col`]]))
    if (any(!is.finite(v) | v < 0)) fail("--count-col must hold non-negative numbers")
    v
  } else rep(1, nrow(d))
  ok <- !is.na(dt)
  if (!any(ok)) fail("no usable dates")
  agg <- tapply(w[ok], dt[ok], sum)
  days <- seq(min(dt[ok]), max(dt[ok]), by = "day")
  out <- setNames(rep(0, length(days)), as.character(days))
  out[names(agg)] <- agg
  out
}

ratio_ci <- function(a, b) {
  # a = cases this period, b = previous period; conditional binomial
  if (a + b == 0) return(c(NA, NA, NA))
  bt <- binom.test(round(a), round(a + b))$conf.int
  c(if (b > 0) a / b else Inf, bt[1] / (1 - bt[1]), if (bt[2] < 1) bt[2] / (1 - bt[2]) else Inf)
}
r_bracket <- function(r, Tg) {
  # For a gamma GI with shape >= 1 and mean Tg: 1 + r*Tg <= R <= exp(r*Tg)
  c(max(0, 1 + r * Tg), exp(r * Tg))
}
direction <- function(lo, hi) ifelse(is.na(lo), "unclear", ifelse(lo > 1, "growing", ifelse(hi < 1, "declining", "unclear")))

if (cmd == "rt") {
  Tg <- num(opts$`gi-mean`, "gi-mean", 0.1)
  excl <- num(opts$`exclude-last`, "exclude-last", 0)
  nweeks <- num(opts$weeks, "weeks", 2)
  x <- daily_counts(d)
  days <- as.Date(names(x))
  last <- if (opts$`end-date` != "") as.Date(opts$`end-date`) else max(days)
  if (is.na(last)) fail("--end-date must be YYYY-MM-DD")
  last <- last - excl
  starts <- rev(seq(last - 6, by = "-7 days", length.out = nweeks + 1))
  starts <- starts[starts >= min(days)]
  if (length(starts) < 2) fail("fewer than two complete weeks after excluding the last ", excl, " days")
  wk <- data.frame(week_start = starts, week_end = starts + 6,
    cases = vapply(starts, function(s) sum(x[days >= s & days <= s + 6]), numeric(1)))
  rows <- lapply(2:nrow(wk), function(i) {
    rc <- ratio_ci(wk$cases[i], wk$cases[i - 1])
    r <- log(rc) / 7
    br <- r_bracket(r[1], Tg); lo <- r_bracket(r[2], Tg)[1]; hi <- r_bracket(r[3], Tg)[2]
    data.frame(week_start = wk$week_start[i], week_end = wk$week_end[i],
      cases = wk$cases[i], cases_prev_week = wk$cases[i - 1],
      ratio = rc[1], ratio_lo = rc[2], ratio_hi = rc[3],
      growth_rate = r[1], doubling_days = ifelse(r[1] > 0, log(2) / r[1], NA),
      R_crude_lo = lo, R_crude_point_lo = br[1], R_crude_point_hi = br[2], R_crude_hi = hi,
      direction = direction(lo, hi))
  })
  res <- do.call(rbind, rows)
  small <- res$cases + res$cases_prev_week < 20
  if (any(small)) message("NOTE: fewer than 20 cases in ", sum(small), " week pair(s); crude ranges are wide there")
  if (opts$compare != "") {
    cmp <- read_csv_checked(opts$compare, "comparison")
    need_cols(cmp, c(opts$`compare-date-col`, opts$`compare-col`), "comparison file")
    if (opts$`compare-filter` != "") {
      kv <- strsplit(opts$`compare-filter`, "=")[[1]]
      if (length(kv) != 2) fail("--compare-filter must look like column=value")
      need_cols(cmp, kv[1], "comparison file")
      cmp <- cmp[as.character(cmp[[kv[1]]]) == kv[2], ]
      if (!nrow(cmp)) fail("--compare-filter matches no rows")
    }
    if ("reliable" %in% names(cmp)) cmp <- cmp[cmp$reliable %in% c(TRUE, "TRUE", 1), ]
    cd <- parse_dates(cmp[[opts$`compare-date-col`]], opts$`compare-date-col`)
    cv <- suppressWarnings(as.numeric(cmp[[opts$`compare-col`]]))
    # the week-on-week ratio reflects transmission over both weeks
    res$model_mean <- vapply(seq_len(nrow(res)), function(i) {
      s <- res$week_start[i] - 7; e <- res$week_end[i]
      v <- cv[!is.na(cd) & cd >= s & cd <= e & is.finite(cv)]
      if (length(v) >= 7) mean(v) else NA_real_
    }, numeric(1))
    res$model_direction <- ifelse(is.na(res$model_mean), NA, ifelse(res$model_mean > 1, "growing", "declining"))
    res$agreement <- ifelse(is.na(res$model_mean), "no model estimate",
      ifelse(res$model_mean >= res$R_crude_lo & res$model_mean <= res$R_crude_hi, "within crude range",
      ifelse(res$direction == "unclear" | res$direction == res$model_direction, "same direction, outside range",
             "DISAGREE")))
  }
  write.csv(res, file.path(opts$`out-dir`, "crude_rt.csv"), row.names = FALSE)
  cat(sprintf("Crude R from week-on-week case ratios (GI mean %.2f days; last %d days excluded as incomplete)\n", Tg, excl))
  cat("R bracket: 1 + r*Tg (exponential GI) to exp(r*Tg) (fixed GI); any gamma GI with shape >= 1 lies between.\n\n")
  show <- c("week_start", "cases", "cases_prev_week", "ratio", "growth_rate", "R_crude_lo", "R_crude_hi", "direction",
            intersect(c("model_mean", "agreement"), names(res)))
  print(res[, show], digits = 3, row.names = FALSE)
  if ("agreement" %in% names(res) && any(res$agreement == "DISAGREE"))
    message("WARNING: crude and model results point in different directions in some weeks; explain before reporting")
}

if (cmd == "cfr") {
  if (opts$`outcome-col` == "" || opts$`death-values` == "") fail("--outcome-col and --death-values are required")
  need_cols(d, opts$`outcome-col`, "input")
  oc <- trimws(as.character(d[[opts$`outcome-col`]]))
  dv <- trimws(strsplit(opts$`death-values`, ",")[[1]])
  rv <- if (opts$`recovered-values` != "") trimws(strsplit(opts$`recovered-values`, ",")[[1]]) else character()
  if (!any(oc %in% dv)) message("NOTE: no records match --death-values (", opts$`death-values`, "). Values seen: ",
                                paste(head(unique(oc), 10), collapse = ", "))
  ci <- function(k, n) if (n > 0) binom.test(k, n)$conf.int else c(NA, NA)
  row <- function(label, k, n, note) { c0 <- ci(k, n)
    data.frame(measure = label, deaths = k, denominator = n, cfr = if (n) k / n else NA,
               lo = c0[1], hi = c0[2], note = note) }
  if (!length(rv)) message("NOTE: no --recovered-values given: every non-death counts as unresolved, so the upper bound is uninformative")
  n <- length(oc); D <- sum(oc %in% dv); Rv <- sum(oc %in% rv); U <- n - D - Rv
  out <- list(
    row("naive (deaths / all cases)", D, n, "biased low while outcomes are pending"),
    row("upper bound ((deaths + unresolved) / all)", D + U, n, "every unresolved case dies"))
  if (length(rv)) out[[length(out) + 1]] <- row("resolved (deaths / (deaths + recovered))", D, D + Rv,
                                               "biased high if deaths resolve faster than recoveries")
  if (opts$`min-followup` != "") {
    fu <- num(opts$`min-followup`, "min-followup", 0)
    if (opts$`date-col` == "") fail("--min-followup needs --date-col")
    need_cols(d, opts$`date-col`, "input")
    dt <- parse_dates(d[[opts$`date-col`]], opts$`date-col`)
    end <- if (opts$`end-date` != "") as.Date(opts$`end-date`) else max(dt, na.rm = TRUE)
    mat <- !is.na(dt) & dt <= end - fu
    out[[length(out) + 1]] <- row(sprintf("mature cohort (onset >= %g days before end)", fu),
                                  sum(oc[mat] %in% dv), sum(mat), "least biased if follow-up is long enough")
  }
  res <- do.call(rbind, out)
  res$unresolved_share <- U / n
  lo_b <- res$lo[1]; hi_b <- res$hi[2]
  write.csv(res, file.path(opts$`out-dir`, "crude_cfr.csv"), row.names = FALSE)
  print(res[, c("measure", "deaths", "denominator", "cfr", "lo", "hi")], digits = 3, row.names = FALSE)
  cat(sprintf("\nUnresolved outcomes: %.0f%% of cases. Any CFR must lie in [%.3f, %.3f] (naive lower 95%% to upper-bound upper 95%%).\n",
              100 * U / n, lo_b, hi_b))
  if (opts$`compare-value` != "") {
    v <- num(opts$`compare-value`, "compare-value")
    cat(sprintf("Model CFR %.3f is %s these bounds.\n", v, if (v >= lo_b && v <= hi_b) "WITHIN" else "OUTSIDE"))
    if (v < lo_b || v > hi_b) message("WARNING: model CFR outside the crude bounds; explain before reporting")
  }
}

if (cmd == "before-after") {
  if (opts$`intervention-date` == "") fail("--intervention-date is required")
  t0 <- as.Date(opts$`intervention-date`); if (is.na(t0)) fail("--intervention-date must be YYYY-MM-DD")
  lag <- num(opts$lag, "lag", 0); win <- num(opts$window, "window", 5)
  excl <- num(opts$`exclude-last`, "exclude-last", 0)
  x <- daily_counts(d); days <- as.Date(names(x))
  last <- (if (opts$`end-date` != "") as.Date(opts$`end-date`) else max(days)) - excl
  cut <- t0 + lag
  pre <- days >= cut - win & days < cut
  post <- days >= cut & days < cut + win & days <= last
  if (sum(pre) < 5) fail("fewer than 5 days of data before the intervention (plus lag)")
  if (sum(post) < 5) fail("fewer than 5 complete days after the intervention plus lag of ", lag,
                          " days; too early to judge (last complete day ", last, ")")
  fit <- function(sel) {
    y <- x[sel]; t <- as.numeric(days[sel] - cut)
    if (sum(y) < 10) message("NOTE: fewer than 10 cases in a window; growth rate very uncertain")
    m <- glm(y ~ t, family = quasipoisson)
    se <- sqrt(diag(vcov(m)))[2]
    c(r = unname(coef(m)[2]), se = unname(se), cases = sum(y), days = length(y))
  }
  a <- fit(pre); b <- fit(post)
  diff <- b["r"] - a["r"]; sed <- sqrt(a["se"]^2 + b["se"]^2)
  res <- data.frame(period = c("before", "after", "after - before"),
    from = c(as.character(min(days[pre])), as.character(min(days[post])), ""),
    to = c(as.character(max(days[pre])), as.character(max(days[post])), ""),
    cases = c(a["cases"], b["cases"], NA),
    growth_rate = c(a["r"], b["r"], diff),
    lo = c(a["r"], b["r"], diff) - 1.96 * c(a["se"], b["se"], sed),
    hi = c(a["r"], b["r"], diff) + 1.96 * c(a["se"], b["se"], sed))
  if (opts$`gi-mean` != "") {
    Tg <- num(opts$`gi-mean`, "gi-mean", 0.1)
    res$R_bracket <- c(sprintf("%.2f-%.2f", r_bracket(a["r"], Tg)[1], r_bracket(a["r"], Tg)[2]),
                       sprintf("%.2f-%.2f", r_bracket(b["r"], Tg)[1], r_bracket(b["r"], Tg)[2]), "")
  }
  write.csv(res, file.path(opts$`out-dir`, "crude_before_after.csv"), row.names = FALSE)
  cat(sprintf("Growth rate per day, %g-day windows either side of %s + %g days lag\n", win, t0, lag))
  print(res, digits = 3, row.names = FALSE)
  verdict <- if (res$hi[3] < 0) "slowed after the intervention" else if (res$lo[3] > 0) "accelerated after the intervention" else "no clear change"
  cat("Crude reading: growth", verdict, "\n")
  cat("Caveats: a before-after change is not proof of effect (other changes, testing, depletion, regression to the mean);",
      "compare with an area without the intervention if one exists.\n")
  if (opts$`compare-value` != "") {
    v <- num(opts$`compare-value`, "compare-value")
    same <- (v < 0 && res$hi[3] < 0) || (v > 0 && res$lo[3] > 0) || (res$lo[3] <= 0 && res$hi[3] >= 0)
    cat(sprintf("Model effect %g: %s with the crude change in growth rate.\n", v,
                if (same) "qualitatively consistent" else "NOT consistent"))
    if (!same) message("WARNING: model effect and crude before-after change disagree in direction")
  }
}
