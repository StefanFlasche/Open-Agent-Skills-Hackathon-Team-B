# Fit a delay distribution (incubation period, serial interval, reporting
# delay, ...) with daily censoring and right truncation.
#
# Single primary date:
#   Rscript fit_delay.R --input pairs.csv --primary onset_infector \
#     --secondary onset_infectee --truncation-date 2026-04-28 --out si_fit.csv
# Exposure window (incubation period):
#   Rscript fit_delay.R --input inc.csv --primary-lower exposure_start \
#     --primary-upper exposure_end --secondary onset --truncation-date auto \
#     --out incubation_fit.csv
# Options:
#   --since YYYY-MM-DD   only primary dates on/after this (recent delays)
#   --dists lognormal,gamma,weibull
#   --allow-negative yes   keep negative delays (serial intervals with
#                          pre-symptomatic transmission) and fit a normal
#                          distribution; use with estimate_rt.R --gi-from-si
#   --truncation-date none|auto|YYYY-MM-DD   (auto = latest secondary date)

args <- commandArgs(trailingOnly = TRUE)
opt <- function(k, default = NULL) {
  i <- match(paste0("--", k), args); if (is.na(i)) default else args[i + 1] }
here <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))))
source(file.path(here, "rt_lib.R"))
set.seed(as.integer(opt("seed", 1)))

dat <- read_input_csv(opt("input"), "input")
dd  <- function(col) { need_col(dat, col); parse_date_col(dat[[col]], col) }
if (is.null(opt("secondary"))) fail("give --secondary (the column of the later event)")
if (is.null(opt("primary")) && is.null(opt("primary-lower"))) fail("give --primary, or --primary-lower and --primary-upper")
sec <- dd(opt("secondary"))
MIN_N <- 10
ALLOW_NEG <- tolower(opt("allow-negative", "no")) %in% c("yes", "true", "1")
dists <- strsplit(opt("dists", if (ALLOW_NEG) "normal" else "lognormal,gamma,weibull"), ",")[[1]]
if (ALLOW_NEG && any(dists != "normal")) stop("--allow-negative supports only --dists normal")
tr <- opt("truncation-date", "auto")
T_end <- if (tr == "none") NA else if (tr == "auto") max(sec, na.rm = TRUE) else as.Date(tr)

if (!is.null(opt("primary"))) {
  pri <- dd(opt("primary"))
  keep <- !is.na(pri) & !is.na(sec)
  if (!is.null(opt("since"))) keep <- keep & pri >= as.Date(opt("since"))
  d <- as.numeric(sec - pri)[keep]
  dmax <- if (is.na(T_end)) rep(Inf, length(d)) else as.numeric(T_end - pri[keep])
  pos <- if (ALLOW_NEG) rep(TRUE, length(d)) else d >= 0
  if (any(!pos)) message(sum(!pos), " of ", length(d), " negative delays dropped. For serial intervals ",
                          "this biases the mean up: refit with --allow-negative yes if they are plausible")
  pri_kept <- pri[keep][pos]
  dmax <- dmax[pos]; d <- d[pos]
  if (length(d) < MIN_N) fail("too few records (%d) to fit a delay: need at least %d", length(d), MIN_N)
  res <- fit_delay(d = d, dmax = dmax, dists = dists)
  # Trend check: truncation-adjusted fit of the best family per week of the
  # primary event (weeks with >= 30 records)
  best_dist <- res$dist[res$best]
  wk <- format(pri_kept, "%G-W%V")
  tr_tab <- do.call(rbind, lapply(sort(unique(wk)), function(w) {
    k <- wk == w
    if (sum(k) < 30) return(NULL)
    f <- tryCatch(fit_delay(d = d[k], dmax = dmax[k], dists = best_dist), error = function(e) NULL)
    if (is.null(f)) return(NULL)
    data.frame(week = w, n = sum(k), mean = round(f$mean, 2), lo95 = round(f$mean_lo, 2),
               hi95 = round(f$mean_hi, 2), min_follow_up = min(dmax[k]))
  }))
  if (!is.null(tr_tab)) {
    cat("\nMean delay by week of primary event (", best_dist, ", truncation-adjusted; weeks with",
        " short follow-up are uncertain):\n", sep = "")
    print(tr_tab, row.names = FALSE)
    cat("\n")
    if (!is.null(opt("out"))) write.csv(tr_tab, sub("\\.csv$", "_by_week.csv", opt("out")), row.names = FALSE)
  }
} else {
  lo <- dd(opt("primary-lower")); up <- dd(opt("primary-upper"))
  up[is.na(up)] <- sec[is.na(up)]
  up <- pmin(up, sec)             # infection cannot follow the secondary event
  n_bad <- sum(!is.na(lo) & !is.na(sec) & lo > sec)
  if (n_bad) message(n_bad, " records dropped: exposure window starts after the secondary event")
  n_na <- sum(is.na(lo) | is.na(sec))
  if (n_na) message(n_na, " records dropped: missing window start or secondary date")
  keep <- !is.na(lo) & !is.na(sec) & lo <= sec
  if (!is.null(opt("since"))) keep <- keep & lo >= as.Date(opt("since"))
  if (sum(keep) < MIN_N) fail("too few records (%d) to fit a delay: need at least %d", sum(keep), MIN_N)
  o <- min(lo[keep])
  res <- fit_delay(lower = as.numeric(lo[keep] - o), upper = as.numeric(up[keep] - o),
                   sec = as.numeric(sec[keep] - o),
                   tmax = if (is.na(T_end)) Inf else as.numeric(T_end - o), dists = dists)
}

num <- sapply(res, is.numeric)
show <- res; show[num] <- lapply(show[num], signif, 4)
print(show[, c("dist", "n", "dAIC", "mean", "mean_lo", "mean_hi", "sd", "sd_lo", "sd_hi",
               "median", "median_lo", "median_hi", "q95", "q95_lo", "q95_hi", "best")],
      row.names = FALSE)
if (!is.null(opt("out"))) { write.csv(res, opt("out"), row.names = FALSE); cat("Saved", opt("out"), "\n") }
