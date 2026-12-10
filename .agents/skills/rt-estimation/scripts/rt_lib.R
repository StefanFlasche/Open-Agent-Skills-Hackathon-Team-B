# rt_lib.R: reference R implementation for the rt-estimation skill.
# Base R + stats only (MASS used if present). Every function mirrors a formula
# in references/; keep them in sync if you change either.

# ---------------------------------------------------------------------------
# Input checks: stop with a clear message instead of an R internal error
# ---------------------------------------------------------------------------
fail <- function(...) {
  message("ERROR: ", sprintf(...))
  quit(save = "no", status = 1)
}
need_col <- function(df, col, what = "input") {
  if (is.null(col) || !col %in% names(df))
    fail("column '%s' not found in %s (columns: %s)", col, what, paste(names(df), collapse = ", "))
}
#' Parse a date column: YYYY-MM-DD, optionally followed by a time.
parse_date_col <- function(x, col) {
  s <- trimws(as.character(x))
  s[s %in% c("", "NA")] <- NA
  d <- suppressWarnings(as.Date(substr(s, 1, 10), format = "%Y-%m-%d"))
  bad <- !is.na(s) & is.na(d)
  if (any(bad)) fail("could not read dates in column '%s' (for example '%s'): use YYYY-MM-DD", col, s[bad][1])
  d
}
read_input_csv <- function(path, what) {
  if (is.null(path) || !file.exists(path)) fail("%s file not found: %s", what, path)
  tryCatch(read.csv(path, stringsAsFactors = FALSE),
           error = function(e) fail("could not read %s file %s: %s", what, path, conditionMessage(e)))
}

# ---------------------------------------------------------------------------
# Parametric delay distributions, parameters on an unconstrained scale
# ---------------------------------------------------------------------------
DISTS <- list(
  lognormal = list(
    cdf  = function(x, p) plnorm(x, p[1], exp(p[2])),
    from_moments = function(m, s) c(log(m^2 / sqrt(s^2 + m^2)), log(sqrt(log(1 + s^2 / m^2)))),
    mean = function(p) exp(p[1] + exp(p[2])^2 / 2),
    sd   = function(p) { s <- exp(p[2]); sqrt((exp(s^2) - 1) * exp(2 * p[1] + s^2)) },
    natural = function(p) c(meanlog = p[1], sdlog = exp(p[2]))),
  gamma = list(
    cdf  = function(x, p) pgamma(x, exp(p[1]), exp(p[2])),
    from_moments = function(m, s) log(c(m^2 / s^2, m / s^2)),
    mean = function(p) exp(p[1] - p[2]),
    sd   = function(p) sqrt(exp(p[1])) / exp(p[2]),
    natural = function(p) c(shape = exp(p[1]), rate = exp(p[2]))),
  weibull = list(
    cdf  = function(x, p) pweibull(x, exp(p[1]), exp(p[2])),
    from_moments = function(m, s) {
      k <- uniroot(function(k) sqrt(gamma(1 + 2 / k) / gamma(1 + 1 / k)^2 - 1) - s / m,
                   c(0.1, 50))$root
      c(log(k), log(m / gamma(1 + 1 / k))) },
    mean = function(p) exp(p[2]) * gamma(1 + 1 / exp(p[1])),
    sd   = function(p) { k <- exp(p[1]); exp(p[2]) * sqrt(gamma(1 + 2 / k) - gamma(1 + 1 / k)^2) },
    natural = function(p) c(shape = exp(p[1]), scale = exp(p[2]))),
  # normal: only for delays that can be negative (serial intervals with
  # pre-symptomatic transmission). Not usable directly as a generation interval.
  normal = list(
    cdf  = function(x, p) pnorm(x, p[1], exp(p[2])),
    from_moments = function(m, s) c(m, log(s)),
    mean = function(p) p[1],
    sd   = function(p) exp(p[2]),
    natural = function(p) c(mean = p[1], sd = exp(p[2])))
)
POSITIVE_DISTS <- c("lognormal", "gamma", "weibull")

# Primary event uniform within its day; secondary event recorded to the day.
UG <- (seq_len(20) - 0.5) / 20
pc_pmf <- function(d, cdf, p)
  rowMeans(outer(d, UG, function(d, u) cdf(d + 1 - u, p) - cdf(d - u, p)))
pc_cdf <- function(dmax, cdf, p)
  rowMeans(outer(dmax, UG, function(d, u) cdf(d + 1 - u, p)))

.safe <- function(x) if (length(x) == 1 && is.finite(x)) x else 1e10
.vcov <- function(H) tryCatch({ V <- solve(H); if (any(diag(V) <= 0)) stop(); V },
                              error = function(e) diag(1e-4, 2))

mvn <- function(n, mu, V) {
  if (requireNamespace("MASS", quietly = TRUE)) return(MASS::mvrnorm(n, mu, V))
  L <- chol(V + diag(1e-12, length(mu)))
  sweep(matrix(rnorm(n * length(mu)), n) %*% L, 2, mu, "+")
}

quant <- function(q, dist, p) {
  lo <- if (dist == "normal") -1000 else 1e-10; hi <- 1000
  f <- function(x) DISTS[[dist]]$cdf(x, p) - q
  if (!is.finite(f(lo)) || !is.finite(f(hi))) return(NA_real_)
  if (f(lo) >= 0) return(lo)
  if (f(hi) <= 0) return(hi)
  uniroot(f, c(lo, hi))$root
}

#' Fit a delay with daily censoring and optional right truncation.
#' d: observed delays in whole days; dmax: largest delay that could have been
#' observed for that record (extract date - primary date), Inf if none.
#' lower/upper/sec (alternative): exposure window [lower, upper] in day numbers
#' and secondary-event day sec; infection uniform within the window.
fit_delay <- function(d = NULL, dmax = Inf, lower = NULL, upper = NULL, sec = NULL,
                      tmax = Inf, dists = POSITIVE_DISTS) {
  if (!is.null(d)) {
    dat <- aggregate(n ~ d + dmax, data.frame(d = d, dmax = pmin(dmax, 1e6), n = 1), sum)
    nll <- function(cdf, p) -sum(dat$n * (log(pmax(pc_pmf(dat$d, cdf, p), 1e-300)) -
                                          ifelse(dat$dmax >= 1e6, 0, log(pc_cdf(dat$dmax, cdf, p)))))
    m0 <- mean(d) + 0.5; s0 <- max(sd(d), 0.5); n <- length(d)
    if (m0 <= 0 && any(dists != "normal")) m0 <- 0.5
  } else {
    K <- 40
    E <- lower + outer(upper + 1 - lower, (seq_len(K) - 0.5) / K)
    S <- matrix(sec, nrow(E), K); TT <- matrix(pmin(tmax, 1e6), nrow(E), K)
    nll <- function(cdf, p) {
      num <- rowMeans(cdf(S + 1 - E, p) - cdf(S - E, p))
      den <- if (is.finite(tmax)) rowMeans(cdf(TT + 1 - E, p)) else 1
      -sum(log(pmax(num, 1e-300)) - log(den))
    }
    m0 <- max(mean(sec - (lower + upper) / 2), 1); s0 <- max(sd(sec - lower), 1)
    n <- length(sec)
  }
  do.call(rbind, lapply(dists, function(nm) {
    D <- DISTS[[nm]]
    st <- tryCatch(D$from_moments(m0, s0), error = function(e) c(0, 0))
    o  <- suppressWarnings(optim(st, function(p) .safe(nll(D$cdf, p)),
                                 method = "BFGS", hessian = TRUE))
    V  <- .vcov(o$hessian)
    dr <- mvn(2000, o$par, V)
    mm <- suppressWarnings(apply(dr, 1, D$mean)); ss <- suppressWarnings(apply(dr, 1, D$sd))
    qd <- function(q) suppressWarnings(apply(dr[1:500, , drop = FALSE], 1, function(p)
      tryCatch(quant(q, nm, p), error = function(e) NA_real_)))
    md <- qd(.5); q9 <- qd(.95)
    ci <- function(x, p) unname(quantile(x, p, na.rm = TRUE))
    data.frame(dist = nm, n = n, AIC = 2 * o$value + 4, converged = o$convergence == 0,
               mean = D$mean(o$par), mean_lo = ci(mm, .025), mean_hi = ci(mm, .975),
               sd = D$sd(o$par), sd_lo = ci(ss, .025), sd_hi = ci(ss, .975),
               median = quant(.5, nm, o$par), median_lo = ci(md, .025), median_hi = ci(md, .975),
               q95 = quant(.95, nm, o$par), q95_lo = ci(q9, .025), q95_hi = ci(q9, .975),
               p1 = o$par[1], p2 = o$par[2], v11 = V[1, 1], v12 = V[1, 2], v22 = V[2, 2],
               row.names = NULL)
  })) -> res
  res$dAIC <- res$AIC - min(res$AIC)
  res$best <- res$dAIC == 0
  res
}

#' Parameter draws (unconstrained scale) from a fitted row of fit_delay()
draw_delay <- function(row, n) {
  V <- matrix(c(row$v11, row$v12, row$v12, row$v22), 2)
  if (n == 1) return(matrix(c(row$p1, row$p2), 1))
  mvn(n, c(row$p1, row$p2), V)
}

#' A delay given only as mean and SD (e.g. from literature), with optional
#' standard errors of the mean and SD. Returns a row compatible with draw_delay().
delay_from_moments <- function(dist, mean, sd, mean_se = 0, sd_se = 0) {
  p <- DISTS[[dist]]$from_moments(mean, sd)
  if (mean_se == 0 && sd_se == 0) V <- diag(1e-12, 2) else {
    # delta method via simulation
    sims <- t(sapply(seq_len(4000), function(i) {
      m <- rnorm(1, mean, mean_se); s <- rnorm(1, sd, sd_se)
      if (m <= 0 || s <= 0) return(c(NA, NA))
      tryCatch(DISTS[[dist]]$from_moments(m, s), error = function(e) c(NA, NA)) }))
    V <- cov(sims, use = "complete.obs")
  }
  data.frame(dist = dist, mean = mean, sd = sd, p1 = p[1], p2 = p[2],
             v11 = V[1, 1], v12 = V[1, 2], v22 = V[2, 2], best = TRUE)
}

#' Discretised generation/serial interval w_1..w_kmax (w_0 forced to 0)
disc_gi <- function(dist, p, kmax = 30) {
  if (!dist %in% POSITIVE_DISTS)
    stop("A '", dist, "' interval can be negative and cannot be used directly ",
         "as a generation interval: derive the GI with --gi-from-si")
  w <- pc_pmf(1:kmax, DISTS[[dist]]$cdf, p); w / sum(w)
}

#' Generation interval from a serial interval and the incubation period
#' (independence assumption): mean_GI = mean_SI,
#' var_GI = var_SI - 2 var_inc. Returns gamma parameters (unconstrained) and
#' whether the variance had to be floored.
gi_from_si <- function(si_dist, si_p, inc_dist, inc_p, floor_cv = 0.15) {
  m <- DISTS[[si_dist]]$mean(si_p)
  v <- DISTS[[si_dist]]$sd(si_p)^2 - 2 * DISTS[[inc_dist]]$sd(inc_p)^2
  floored <- v < (floor_cv * m)^2
  v <- max(v, (floor_cv * m)^2)
  list(p = DISTS$gamma$from_moments(m, sqrt(v)), floored = floored, mean = m, sd = sqrt(v))
}

#' Total infectiousness Lambda_t = sum_{s>=1} I_{t-s} w_s
lambda_of <- function(I, w) {
  k <- length(w)
  vapply(seq_along(I), function(t) {
    s <- seq_len(min(t - 1, k)); if (!length(s)) 0 else sum(I[t - s] * w[s]) }, 0)
}

#' Nowcast: N_t = obs_t + NegBin(size = obs_t, prob = F_t)
nowcast_draw <- function(obs, F) {
  F <- pmax(F, 1e-6)
  obs + ifelse(obs > 0, rnbinom(length(obs), size = pmax(obs, 1e-9), prob = F), 0)
}

#' Overdispersion of daily cases around the renewal-equation expectation.
#' phi_t = mean Pearson residual^2 over the `span` days ending at t, where the
#' expectation uses the window estimate R_t * Lambda_t. Floored at 1 (Poisson).
overdispersion_phi <- function(I, Lam, window = 7, span = 3 * window) {
  n <- length(I); mu <- rep(NA_real_, n)
  for (t in window:n) {
    idx <- (t - window + 1):t
    if (sum(Lam[idx]) > 0) mu[t] <- sum(I[idx]) / sum(Lam[idx]) * Lam[t]
  }
  pr <- ifelse(!is.na(mu) & mu >= 1, (I - mu)^2 / mu, NA)
  vapply(seq_len(n), function(t) {
    x <- pr[max(1, t - span + 1):t]; x <- x[!is.na(x)]
    if (length(x) < window) 1 else max(1, mean(x) * length(x) / (length(x) - 1))
  }, 0)
}

# ---------------------------------------------------------------------------
# Rt methods: each returns ONE posterior/sampling draw per day for one
# realisation of incidence and GI. Wrap in a loop over draws for uncertainty.
# ---------------------------------------------------------------------------

#' Cori et al. 2013: instantaneous Rt, Gamma posterior over a sliding window.
#' I_local: locally acquired cases; I_total: all cases (local + imported).
#' phi: overdispersion per day (1 = Poisson, the original method). Counts and
#' infectiousness are divided by phi (quasi-likelihood), widening the posterior.
rt_cori <- function(I_local, w, window = 7, I_total = I_local,
                    prior_shape = 1, prior_scale = 5, phi = 1) {
  Lam <- lambda_of(I_total, w)
  phi <- rep_len(phi, length(I_local))
  R <- rep(NA_real_, length(I_local))
  for (t in window:length(I_local)) {
    idx <- (t - window + 1):t
    R[t] <- rgamma(1, prior_shape + sum(I_local[idx]) / phi[t],
                   scale = 1 / (1 / prior_scale + sum(Lam[idx]) / phi[t]))
  }
  R
}

#' Wallinga & Teunis 2004: case (cohort) reproduction number, by date of
#' infector onset. Infectors are allocated by multinomial sampling. Corrected
#' for right censoring by dividing by P(GI <= T - t) (Cauchemez et al. 2006).
#' Offspring noise: R ~ Gamma(mean R_alloc, var phi * R_alloc / n_infectors).
rt_wallinga_teunis <- function(I_local, w, window = 7, I_total = I_local, phi = 1) {
  n <- length(I_local); k <- length(w)
  phi <- rep_len(phi, n)
  assigned <- numeric(n)
  for (u in seq_len(n)) {
    if (I_local[u] == 0) next
    s <- seq_len(min(u - 1, k)); if (!length(s)) next
    pr <- I_total[u - s] * w[s]
    if (sum(pr) == 0) next
    assigned[u - s] <- assigned[u - s] + rmultinom(1, I_local[u], pr)
  }
  # share of a day-t case's offspring expected to have onset by T
  rem   <- n - seq_len(n)
  cum_w <- ifelse(rem <= 0, 0, cumsum(w)[pmin(pmax(rem, 1), k)])
  R <- rep(NA_real_, n)
  for (t in window:n) {
    idx <- (t - window + 1):t
    denom <- sum(I_total[idx] * cum_w[idx])
    if (denom > 0) {
      Ra <- sum(assigned[idx]) / denom
      R[t] <- if (Ra > 0) rgamma(1, shape = Ra * denom / phi[t], rate = denom / phi[t]) else 0
    }
  }
  list(R = R, completeness = cum_w)
}

.growth_design <- function(window, wday = NULL) {
  X <- cbind(1, seq_len(window) - 1)
  if (!is.null(wday) && window >= 14) {
    f <- factor(wday, levels = 0:6)
    X <- cbind(X, model.matrix(~ f)[, -1, drop = FALSE])
  }
  X
}

#' Exponential growth rate -> R (Wallinga & Lipsitch 2007).
#' Quasi-Poisson log-linear fit over a sliding window, optionally with
#' day-of-week effects (wday = 0..6 per day, windows >= 14 days);
#' r drawn from its sampling distribution; R = 1 / sum_s w_s exp(-r s).
rt_growth <- function(I, w, window = 14, wday = NULL) {
  n <- length(I)
  out <- data.frame(r = rep(NA_real_, n), R = NA_real_, dispersion = NA_real_)
  for (t in window:n) {
    idx <- (t - window + 1):t
    y <- round(I[idx])
    if (sum(y) < 12 || sum(y > 0) < window / 2) next
    X <- .growth_design(window, if (is.null(wday)) NULL else wday[idx])
    X <- X[, colSums(abs(X)) > 0, drop = FALSE]
    f <- tryCatch(suppressWarnings(glm.fit(X, y, family = quasipoisson())), error = function(e) NULL)
    if (is.null(f) || !f$converged) next
    phi <- max(1, sum(f$residuals^2 * f$weights) / f$df.residual)
    se  <- sqrt(phi * solve(crossprod(X * sqrt(f$weights)))[2, 2])
    r   <- rnorm(1, f$coefficients[2], se)
    out$r[t] <- r; out$dispersion[t] <- phi
    out$R[t] <- 1 / sum(w * exp(-r * seq_along(w)))
  }
  out
}

#' Log-linearity check for the growth method: p-value of a quadratic term
#' (F test, quasi-Poisson) in each window. Small p = curvature: R not constant
#' within the window, so the growth-rate estimate is not valid there.
growth_curvature_p <- function(I, window = 14) {
  n <- length(I); p <- rep(NA_real_, n); x <- seq_len(window) - 1
  for (t in window:n) {
    y <- round(I[(t - window + 1):t])
    if (sum(y) < 12 || sum(y > 0) < window / 2) next
    f1 <- suppressWarnings(glm(y ~ x, family = quasipoisson()))
    f2 <- suppressWarnings(glm(y ~ x + I(x^2), family = quasipoisson()))
    p[t] <- tryCatch(anova(f1, f2, test = "F")[2, "Pr(>F)"], error = function(e) NA)
  }
  p
}

#' Back-calculate infections from onsets by Richardson-Lucy deconvolution
#' with the incubation pmf p (days 0..K), allowing for infections whose onset
#' is after the last day (q_j < 1). Returns infections on days 1-K..n and q.
deconvolve_rl <- function(o, p, max_iter = 50) {
  n <- length(o); K <- length(p) - 1; m <- n + K
  # P[t, j]: probability that an infection on day j - K has onset on day t
  P <- matrix(0, n, m)
  for (d in 0:K) { j <- seq_len(n) + K - d; P[cbind(seq_len(n), j)] <- p[d + 1] }
  q <- colSums(P)
  shift <- round(sum((0:K) * p))
  x <- rep(0.1, m); x[seq_len(n) + K - shift] <- o + 0.1
  for (it in seq_len(max_iter)) {
    E <- as.vector(P %*% x)
    ratio <- ifelse(E > 0, o / E, 0)
    x <- ifelse(q > 1e-8, x * as.vector(crossprod(P, ratio)) / q, 0)
    if (mean((E - o)^2 / pmax(E, 1)) < 1) break
  }
  list(x = x, q = q)
}

#' Quantile summary of a draws matrix (rows = draws, cols = days)
summarise_draws <- function(M, dates, method) {
  q <- function(p) apply(M, 2, quantile, p, na.rm = TRUE, names = FALSE)
  ok <- colSums(!is.na(M)) > 0.5 * nrow(M)
  d <- data.frame(date = dates, method = method,
                  median = q(.5), lo50 = q(.25), hi50 = q(.75),
                  lo95 = q(.025), hi95 = q(.975),
                  p_above_1 = colMeans(M > 1, na.rm = TRUE))
  d[!ok, -(1:2)] <- NA
  d
}
