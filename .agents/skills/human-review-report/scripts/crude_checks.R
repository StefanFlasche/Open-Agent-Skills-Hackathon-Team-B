#!/usr/bin/env Rscript
# Crude, transparent cross-checks of a rigorous model result. Each uses only
# counts and arithmetic a reviewer can redo by hand, gives a range (not a
# point), and says whether the rigorous result is qualitatively consistent.
#
#   rt            week-on-week ratio of cases -> growth rate -> R bracket
#   cfr           naive, resolved-case and mature-cohort CFR, with bounds
#   before-after  growth rate before vs after an intervention (with lag)
#   proportion    raw proportion (overall, by stratum) vs a model or weighted
#                 estimate: a standardised or adjusted proportion is a weighted
#                 average of stratum proportions, so it must lie in their range
#   association   crude 2x2 and Mantel-Haenszel OR/RR vs an adjusted model
#                 estimate: direction and size, and how much the strata move it
#   projection    naive envelope for a projection: flat at the last complete
#                 week vs continued growth at the last weekly ratio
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
#   Rscript crude_checks.R proportion --input data.csv --outcome-col result \
#       --positive-values positive [--by age_group] [--weight-col w] \
#       [--compare-value 0.12] --out-dir review/crude
#   Rscript crude_checks.R association --input data.csv --exposure-col vacc \
#       --exposed-values vaccinated --outcome-col case --positive-values TRUE \
#       [--strata age_group] [--measure OR|RR] [--compare-value 0.45 \
#        --compare-lo 0.3 --compare-hi 0.7] --out-dir review/crude
#   Rscript crude_checks.R projection --input cases.csv --date-col date_onset \
#       [--count-col n] [--exclude-last 7] [--horizon-weeks 4] \
#       [--compare projection.csv --compare-col median --compare-date-col date] \
#       --out-dir review/crude
#   Rscript crude_checks.R before-after --input cases.csv --date-col date_onset \
#       --intervention-date YYYY-MM-DD --lag 3 [--window 14] [--gi-mean 2.8] \
#       [--exclude-last 7] [--compare-value -0.4] --out-dir review/crude

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "review_lib.R"))

args <- commandArgs(TRUE)
cmds <- c("rt", "cfr", "before-after", "proportion", "association", "projection")
if (!length(args) || !args[1] %in% cmds) fail("first argument must be one of: ", paste(cmds, collapse = ", "))
cmd <- args[1]
opts <- parse_args(args[-1], list(input = "", `date-col` = "", `count-col` = "",
  `gi-mean` = "", `exclude-last` = "7", weeks = "8", `end-date` = "", compare = "",
  `compare-col` = "median", `compare-date-col` = "date", `compare-filter` = "",
  `compare-value` = "", `outcome-col` = "", `death-values` = "", `recovered-values` = "",
  `min-followup` = "", `intervention-date` = "", lag = "0", window = "14",
  `positive-values` = "", by = "", `weight-col` = "", `exposure-col` = "", `exposed-values` = "",
  strata = "", measure = "OR", `compare-lo` = "", `compare-hi` = "", `horizon-weeks` = "4",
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

values_of <- function(x) trimws(strsplit(x, ",")[[1]])
wilson <- function(k, n) {
  if (n <= 0) return(c(NA, NA))
  z <- 1.96; p <- k / n; den <- 1 + z^2 / n
  ctr <- (p + z^2 / (2 * n)) / den; h <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2)) / den
  c(max(0, ctr - h), min(1, ctr + h))
}

if (cmd == "proportion") {
  if (opts$`outcome-col` == "" || opts$`positive-values` == "") fail("--outcome-col and --positive-values are required")
  need_cols(d, opts$`outcome-col`, "input")
  y <- trimws(as.character(d[[opts$`outcome-col`]]))
  keep <- !is.na(y) & y != "" & y != "NA"
  if (sum(!keep)) message("NOTE: ", sum(!keep), " rows with missing outcome excluded from the denominator")
  pos <- y %in% values_of(opts$`positive-values`)
  if (!any(pos[keep])) message("NOTE: no rows match --positive-values; values seen: ", paste(head(unique(y), 10), collapse = ", "))
  w <- if (opts$`weight-col` != "") { need_cols(d, opts$`weight-col`, "input"); as.numeric(d[[opts$`weight-col`]]) } else rep(1, nrow(d))
  if (any(!is.finite(w[keep]) | w[keep] < 0)) fail("--weight-col must be non-negative numbers")
  grp <- if (opts$by != "") { need_cols(d, opts$by, "input"); as.character(d[[opts$by]]) } else rep("all", nrow(d))
  one <- function(sel, label) {
    k <- sum(pos[sel]); n <- sum(sel)
    ww <- w[sel]; pw <- if (sum(ww) > 0) sum(ww * pos[sel]) / sum(ww) else NA
    neff <- if (sum(ww^2) > 0) sum(ww)^2 / sum(ww^2) else 0
    ci <- wilson(pw * neff, neff)
    data.frame(stratum = label, n = n, positive = k, proportion = pw, lo = ci[1], hi = ci[2],
               effective_n = neff)
  }
  rows <- list(one(keep, "ALL"))
  if (opts$by != "") for (g in sort(unique(grp[keep]))) rows[[length(rows) + 1]] <- one(keep & grp == g, g)
  res <- do.call(rbind, rows)
  write.csv(res, file.path(opts$`out-dir`, "crude_proportion.csv"), row.names = FALSE)
  cat(if (opts$`weight-col` != "") "Weighted" else "Raw", "proportion with 95% Wilson interval",
      if (opts$`weight-col` != "") "(Kish effective n)", "\n")
  print(res, digits = 3, row.names = FALSE)
  if (opts$`compare-value` != "") {
    v <- num(opts$`compare-value`, "compare-value")
    inall <- v >= res$lo[1] && v <= res$hi[1]
    cat(sprintf("Model estimate %.3g is %s the crude overall interval.\n", v, if (inall) "WITHIN" else "OUTSIDE"))
    if (opts$by != "") {
      st <- res[-1, ]; st <- st[st$n >= 10, ]
      if (nrow(st)) {
        inr <- v >= min(st$lo) && v <= max(st$hi)
        cat(sprintf("Stratum proportions (n >= 10) range %.3g-%.3g (lowest lower limit %.3g, highest upper limit %.3g): an adjusted or standardised estimate must lie in this range; it %s.\n",
                    min(st$proportion), max(st$proportion), min(st$lo), max(st$hi), if (inr) "DOES" else "DOES NOT"))
        if (!inr) message("WARNING: model estimate outside the range of every stratum; check weights, model or extrapolation")
      }
    }
    if (!inall) message("NOTE: outside the crude interval; this is expected if the model adjusts or reweights, but the review must say why")
  }
}

if (cmd == "association") {
  for (k in c("exposure-col", "exposed-values", "outcome-col", "positive-values"))
    if (opts[[k]] == "") fail("--", k, " is required")
  need_cols(d, c(opts$`exposure-col`, opts$`outcome-col`), "input")
  ex <- trimws(as.character(d[[opts$`exposure-col`]])); oc <- trimws(as.character(d[[opts$`outcome-col`]]))
  ok <- !is.na(ex) & ex != "" & ex != "NA" & !is.na(oc) & oc != "" & oc != "NA"
  if (sum(!ok)) message("NOTE: ", sum(!ok), " rows with missing exposure or outcome excluded")
  E <- ex %in% values_of(opts$`exposed-values`); Y <- oc %in% values_of(opts$`positive-values`)
  st <- if (opts$strata != "") { need_cols(d, opts$strata, "input"); as.character(d[[opts$strata]]) } else rep("all", nrow(d))
  ok <- ok & !is.na(st)
  measure <- toupper(opts$measure); if (!measure %in% c("OR", "RR")) fail("--measure must be OR or RR")
  tab <- function(sel) c(a = sum(E & Y & sel), b = sum(!E & Y & sel), c = sum(E & !Y & sel), d = sum(!E & !Y & sel))
  t0 <- tab(ok)
  if (any(c(t0["a"] + t0["c"], t0["b"] + t0["d"]) == 0)) fail("everyone is exposed or everyone is unexposed")
  crude_est <- function(t) {
    t <- t + if (any(t == 0)) 0.5 else 0
    if (measure == "OR") { e <- t[["a"]] * t[["d"]] / (t[["b"]] * t[["c"]]); se <- sqrt(sum(1 / t)) }
    else { e <- (t[["a"]] / (t[["a"]] + t[["c"]])) / (t[["b"]] / (t[["b"]] + t[["d"]]))
           se <- sqrt(1 / t[["a"]] - 1 / (t[["a"]] + t[["c"]]) + 1 / t[["b"]] - 1 / (t[["b"]] + t[["d"]])) }
    c(e, exp(log(e) - 1.96 * se), exp(log(e) + 1.96 * se))
  }
  rows <- list(data.frame(stratum = "CRUDE", t(t0), t(setNames(crude_est(t0), c("est", "lo", "hi")))))
  strata <- sort(unique(st[ok]))
  if (opts$strata != "") for (g in strata) { tg <- tab(ok & st == g)
    rows[[length(rows) + 1]] <- data.frame(stratum = g, t(tg), t(setNames(crude_est(tg), c("est", "lo", "hi")))) }
  # Mantel-Haenszel
  TT <- sapply(strata, function(g) tab(ok & st == g)); TT <- matrix(TT, nrow = 4, dimnames = list(c("a", "b", "c", "d"), strata))
  n <- colSums(TT); TT <- TT[, n > 1, drop = FALSE]; n <- n[n > 1]
  a <- TT["a", ]; b <- TT["b", ]; c1 <- TT["c", ]; dd <- TT["d", ]
  if (measure == "OR") {
    R <- a * dd / n; S <- b * c1 / n; P <- (a + dd) / n; Q <- (b + c1) / n
    mh <- sum(R) / sum(S)
    v <- sum(P * R) / (2 * sum(R)^2) + sum(P * S + Q * R) / (2 * sum(R) * sum(S)) + sum(Q * S) / (2 * sum(S)^2)
  } else {
    N1 <- a + c1; N0 <- b + dd
    mh <- sum(a * N0 / n) / sum(b * N1 / n)
    v <- sum((N1 * N0 * (a + b) - a * b * n) / n^2) / (sum(a * N0 / n) * sum(b * N1 / n))
  }
  if (opts$strata != "") rows[[length(rows) + 1]] <- data.frame(stratum = "MANTEL-HAENSZEL", a = NA, b = NA, c = NA, d = NA,
    est = mh, lo = exp(log(mh) - 1.96 * sqrt(v)), hi = exp(log(mh) + 1.96 * sqrt(v)))
  res <- do.call(rbind, rows); rownames(res) <- NULL
  write.csv(res, file.path(opts$`out-dir`, "crude_association.csv"), row.names = FALSE)
  cat(sprintf("%s for exposure %s on outcome %s (a = exposed with outcome, b = unexposed with outcome, c/d = without)\n",
              measure, opts$`exposure-col`, opts$`outcome-col`))
  print(res, digits = 3, row.names = FALSE)
  ref <- res[nrow(res), ]
  if (opts$strata != "") {
    shift <- abs(log(mh) - log(res$est[1]))
    cat(sprintf("Stratifying by %s moves the %s from %.3g to %.3g (%.0f%%)%s\n", opts$strata, measure, res$est[1], mh,
                100 * (exp(shift) - 1), if (shift > log(1.1)) ": confounding by this variable matters" else ""))
  }
  if (opts$`compare-value` != "") {
    v0 <- num(opts$`compare-value`, "compare-value")
    if (v0 <= 0) fail("--compare-value must be a ratio > 0")
    same_dir <- sign(log(v0)) == sign(log(ref$est)) || abs(log(ref$est)) < 0.05
    within <- v0 >= ref$lo && v0 <= ref$hi
    overlap <- if (opts$`compare-lo` != "" && opts$`compare-hi` != "")
      num(opts$`compare-lo`, "compare-lo") <= ref$hi && num(opts$`compare-hi`, "compare-hi") >= ref$lo else NA
    verdict <- if (within) "within the crude/stratified interval" else if (same_dir) "same direction, different size" else "OPPOSITE direction"
    cat(sprintf("Model estimate %.3g vs %s %.3g (%.3g-%.3g): %s%s\n", v0, ref$stratum, ref$est, ref$lo, ref$hi, verdict,
                if (isTRUE(overlap)) "; intervals overlap" else if (identical(overlap, FALSE)) "; intervals do NOT overlap" else ""))
    if (!same_dir) message("WARNING: the adjusted model reverses the direction of the crude association; explain (strong confounding, effect modification, error) before reporting")
    else if (!within) message("NOTE: adjustment changes the size of the association beyond the crude interval; the review must name the covariates responsible")
  }
}

if (cmd == "projection") {
  excl <- num(opts$`exclude-last`, "exclude-last", 0); H <- num(opts$`horizon-weeks`, "horizon-weeks", 1)
  x <- daily_counts(d); days <- as.Date(names(x))
  last <- (if (opts$`end-date` != "") as.Date(opts$`end-date`) else max(days)) - excl
  w2 <- sum(x[days > last - 7 & days <= last]); w1 <- sum(x[days > last - 14 & days <= last - 7])
  if (w1 + w2 == 0) fail("no cases in the last two complete weeks")
  ratio <- ratio_ci(w2, w1)
  wk_end <- last + 7 * seq_len(H)
  env <- data.frame(week_ending = wk_end, flat = w2, growth = w2 * ratio[1]^seq_len(H),
                    growth_lo = w2 * ratio[2]^seq_len(H), growth_hi = w2 * ratio[3]^seq_len(H))
  cat(sprintf("Last complete week (to %s): %g cases; week before: %g; ratio %.2f (%.2f-%.2f)\n", last, w2, w1, ratio[1], ratio[2], ratio[3]))
  cat("Naive envelope: flat at the last week, or growth continuing at the last weekly ratio.\n")
  if (opts$compare != "") {
    cmp <- read_csv_checked(opts$compare, "comparison")
    need_cols(cmp, c(opts$`compare-date-col`, opts$`compare-col`), "comparison file")
    cd <- parse_dates(cmp[[opts$`compare-date-col`]], opts$`compare-date-col`)
    cv <- suppressWarnings(as.numeric(cmp[[opts$`compare-col`]]))
    env$model <- vapply(wk_end, function(e) { s <- cd > e - 7 & cd <= e & is.finite(cv); if (sum(s) == 7) sum(cv[s]) else NA_real_ }, numeric(1))
    lo <- pmin(env$flat, env$growth_lo); hi <- pmax(env$flat, env$growth_hi)
    env$agreement <- ifelse(is.na(env$model), "no complete model week",
      ifelse(env$model >= lo & env$model <= hi, "within naive envelope",
      ifelse(env$model > hi, "ABOVE: model projects acceleration", "BELOW: model projects slowing beyond flat")))
  }
  write.csv(env, file.path(opts$`out-dir`, "crude_projection.csv"), row.names = FALSE)
  print(env, digits = 4, row.names = FALSE)
  if ("agreement" %in% names(env) && any(grepl("ABOVE|BELOW", env$agreement)))
    message("NOTE: the model leaves the naive envelope; the review must name the mechanism (change in R, depletion of susceptibles, intervention, seasonality) and show it is supported by data")
  cat("Caveat: the envelope assumes nothing changes; it checks the model does not do something unexplained, not that it is right.\n")
}
