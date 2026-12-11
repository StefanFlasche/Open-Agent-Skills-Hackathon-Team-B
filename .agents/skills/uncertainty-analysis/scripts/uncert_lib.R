# Shared functions for the uncertainty-analysis skill. Base R only.

fail <- function(...) {
  message("ERROR: ", ...)
  quit(save = "no", status = 1)
}

parse_args <- function(args, defaults) {
  opts <- defaults
  i <- 1
  while (i <= length(args)) {
    a <- args[i]
    if (!startsWith(a, "--")) fail("unexpected argument '", a, "'")
    key <- substring(a, 3)
    if (!key %in% names(defaults)) fail("unknown option --", key,
      ". Known: ", paste0("--", names(defaults), collapse = ", "))
    if (i == length(args)) fail("option --", key, " needs a value")
    opts[[key]] <- args[i + 1]
    i <- i + 2
  }
  opts
}

read_csv_checked <- function(path, what) {
  if (is.null(path) || is.na(path) || path == "") fail("no ", what, " file given")
  if (!file.exists(path)) fail(what, " file not found: ", path)
  d <- tryCatch(read.csv(path, stringsAsFactors = FALSE, check.names = FALSE),
                error = function(e) fail("cannot read ", path, ": ", conditionMessage(e)))
  if (nrow(d) == 0) fail(what, " file has no rows: ", path)
  d
}

need_cols <- function(d, cols, what) {
  miss <- setdiff(cols, names(d))
  if (length(miss)) fail(what, " is missing column(s): ", paste(miss, collapse = ", "),
                         ". Found: ", paste(names(d), collapse = ", "))
}

# ---------------------------------------------------------------------------
# Distribution families. p1, p2 are the natural parameters:
#   normal (mean, sd), lognormal (meanlog, sdlog), gamma (shape, rate),
#   weibull (shape, scale), beta (shape1, shape2), uniform (min, max),
#   fixed (value, NA)
# ---------------------------------------------------------------------------
FAMILIES <- c("normal", "lognormal", "gamma", "weibull", "beta", "uniform", "fixed")

qdist <- function(family, p, p1, p2) {
  switch(family,
    normal    = qnorm(p, p1, p2),
    lognormal = qlnorm(p, p1, p2),
    gamma     = qgamma(p, shape = p1, rate = p2),
    weibull   = qweibull(p, shape = p1, scale = p2),
    beta      = qbeta(p, p1, p2),
    uniform   = qunif(p, p1, p2),
    fixed     = rep(p1, length(p)),
    stop("unknown family ", family))
}

mean_dist <- function(family, p1, p2) {
  switch(family,
    normal    = p1,
    lognormal = exp(p1 + p2^2 / 2),
    gamma     = p1 / p2,
    weibull   = p2 * gamma(1 + 1 / p1),
    beta      = p1 / (p1 + p2),
    uniform   = (p1 + p2) / 2,
    fixed     = p1)
}

sd_dist <- function(family, p1, p2) {
  switch(family,
    normal    = p2,
    lognormal = sqrt((exp(p2^2) - 1) * exp(2 * p1 + p2^2)),
    gamma     = sqrt(p1) / p2,
    weibull   = p2 * sqrt(gamma(1 + 2 / p1) - gamma(1 + 1 / p1)^2),
    beta      = sqrt(p1 * p2 / ((p1 + p2)^2 * (p1 + p2 + 1))),
    uniform   = (p2 - p1) / sqrt(12),
    fixed     = 0)
}

# Parameters on an unconstrained scale for optim
to_natural <- function(family, th) {
  switch(family,
    normal    = c(th[1], exp(th[2])),
    lognormal = c(th[1], exp(th[2])),
    exp(th))
}

# Fit a distribution to a reported point estimate and interval.
# estimate_type: "median" or "mean". level: coverage of (lo, hi).
# Returns list(p1, p2, fit_lo, fit_est, fit_hi, mismatch).
dist_from_ci <- function(family, estimate, lo, hi, level = 0.95,
                         estimate_type = "median") {
  if (!family %in% FAMILIES) stop("unknown family '", family, "'")
  if (family == "fixed")
    return(list(p1 = estimate, p2 = NA_real_, fit_lo = estimate,
                fit_est = estimate, fit_hi = estimate, mismatch = 0))
  if (!is.finite(lo) || !is.finite(hi) || lo >= hi)
    stop("interval must have lo < hi (got ", lo, ", ", hi, ")")
  if (family == "uniform") {
    # (lo, hi) is the central `level` interval of the uniform
    w <- (hi - lo) / level
    mid <- (lo + hi) / 2
    p1 <- mid - w / 2; p2 <- mid + w / 2
    return(list(p1 = p1, p2 = p2, fit_lo = lo, fit_est = mid, fit_hi = hi,
                mismatch = if (is.finite(estimate)) abs(estimate - mid) / (hi - lo) else 0))
  }
  if (!is.finite(estimate) || estimate <= lo || estimate >= hi)
    stop("estimate must lie strictly inside (lo, hi)")
  if (family %in% c("lognormal", "gamma", "weibull") && lo <= 0)
    stop(family, " needs a positive interval (lo > 0)")
  if (family == "beta" && (lo <= 0 || hi >= 1))
    stop("beta needs 0 < lo < hi < 1")

  a <- (1 - level) / 2
  z <- qnorm(1 - a)
  s0 <- (hi - lo) / (2 * z)
  m0 <- estimate
  th0 <- switch(family,
    normal    = c(m0, log(s0)),
    lognormal = c(log(m0), log(max((log(hi) - log(lo)) / (2 * z), 1e-3))),
    gamma     = log(c(m0^2 / s0^2, m0 / s0^2)),
    weibull   = { k <- max(1.2 / (s0 / m0), 0.2); log(c(k, m0 / gamma(1 + 1 / k))) },
    beta      = { v <- min(s0^2, m0 * (1 - m0) * 0.9); f <- m0 * (1 - m0) / v - 1
                  log(pmax(c(m0 * f, (1 - m0) * f), 0.05)) })
  scale <- hi - lo
  obj <- function(th) {
    p <- to_natural(family, th)
    if (any(!is.finite(p))) return(1e10)
    q <- suppressWarnings(qdist(family, c(a, 1 - a), p[1], p[2]))
    e <- if (estimate_type == "mean") mean_dist(family, p[1], p[2])
         else qdist(family, 0.5, p[1], p[2])
    v <- c(q[1] - lo, e - estimate, q[2] - hi) / scale
    if (any(!is.finite(v))) return(1e10)
    sum(v^2)
  }
  best <- NULL
  for (start in list(th0, th0 + c(0.3, -0.3), th0 - c(0.3, -0.3))) {
    o <- tryCatch(optim(start, obj, control = list(maxit = 5000, reltol = 1e-12)),
                  error = function(e) NULL)
    if (!is.null(o) && (is.null(best) || o$value < best$value)) best <- o
  }
  if (is.null(best)) stop("fit failed for ", family)
  p <- to_natural(family, best$par)
  q <- qdist(family, c(a, 1 - a), p[1], p[2])
  e <- if (estimate_type == "mean") mean_dist(family, p[1], p[2]) else qdist(family, 0.5, p[1], p[2])
  list(p1 = p[1], p2 = p[2], fit_lo = q[1], fit_est = e, fit_hi = q[2],
       mismatch = max(abs(c(q[1] - lo, e - estimate, q[2] - hi))) / scale)
}

# ---------------------------------------------------------------------------
# Sampling
# ---------------------------------------------------------------------------
lhs_unif <- function(n, k) {
  sapply(seq_len(k), function(j) (sample.int(n) - runif(n)) / n)
}

# Iman-Conover: reorder columns of X so their rank correlation approximates C
iman_conover <- function(X, C) {
  n <- nrow(X); k <- ncol(X)
  S <- sapply(seq_len(k), function(j) sample(qnorm(seq_len(n) / (n + 1))))
  E <- cor(S)
  Q <- tryCatch(chol(E), error = function(e) NULL)
  P <- tryCatch(chol(C), error = function(e) stop("correlation matrix is not positive definite"))
  if (is.null(Q)) return(X)
  Tm <- S %*% solve(Q) %*% P
  for (j in seq_len(k)) X[, j] <- sort(X[, j])[rank(Tm[, j], ties.method = "first")]
  X
}

# spec: data.frame(name, family, p1, p2). corr: named k x k matrix or NULL.
# joint: data.frame of joint draws (e.g. posterior or bootstrap samples) whose
#        rows are resampled together, so their correlation is kept.
draw_params <- function(spec, n, method = "lhs", corr = NULL, joint = NULL) {
  k <- nrow(spec)
  U <- if (method == "lhs") lhs_unif(n, k) else matrix(runif(n * k), n, k)
  X <- sapply(seq_len(k), function(j) qdist(spec$family[j], U[, j], spec$p1[j], spec$p2[j]))
  X <- matrix(X, nrow = n)
  colnames(X) <- spec$name
  if (!is.null(corr)) {
    nm <- intersect(rownames(corr), spec$name)
    if (length(nm) >= 2) {
      sub <- X[, nm, drop = FALSE]
      X[, nm] <- iman_conover(sub, corr[nm, nm, drop = FALSE])
    }
  }
  out <- as.data.frame(X, check.names = FALSE)
  if (!is.null(joint)) {
    idx <- sample.int(nrow(joint), n, replace = nrow(joint) < n)
    out <- cbind(out, joint[idx, , drop = FALSE])
  }
  out
}

# ---------------------------------------------------------------------------
# Sensitivity measures
# ---------------------------------------------------------------------------
# Partial rank correlation coefficient of each column of X with y
prcc <- function(X, y) {
  X <- as.data.frame(X, check.names = FALSE)
  keep <- vapply(X, function(v) is.numeric(v) && length(unique(v)) > 1, logical(1))
  X <- X[, keep, drop = FALSE]
  if (ncol(X) == 0 || length(unique(y)) < 2)
    return(data.frame(parameter = character(), prcc = numeric(), p_value = numeric()))
  R <- apply(X, 2, rank)
  ry <- rank(y)
  n <- length(y); p <- ncol(R)
  res <- t(sapply(seq_len(p), function(j) {
    others <- R[, -j, drop = FALSE]
    ex <- if (p > 1) resid(lm(R[, j] ~ others)) else R[, j] - mean(R[, j])
    ey <- if (p > 1) resid(lm(ry ~ others)) else ry - mean(ry)
    r <- suppressWarnings(cor(ex, ey))
    df <- n - 2 - (p - 1)
    tt <- r * sqrt(df / max(1 - r^2, 1e-12))
    c(r, 2 * pt(-abs(tt), df))
  }))
  data.frame(parameter = colnames(X), prcc = res[, 1], p_value = res[, 2],
             stringsAsFactors = FALSE)
}

# First-order variance share Var(E[y|x]) / Var(y), estimated by binning x
# (a quick approximation to the first-order Sobol index from the same sample)
first_order_binned <- function(X, y, bins = NULL) {
  X <- as.data.frame(X, check.names = FALSE)
  n <- length(y)
  if (is.null(bins)) bins <- max(5, min(50, floor(sqrt(n))))
  vy <- var(y)
  sapply(X, function(x) {
    if (!is.numeric(x) || length(unique(x)) < 2 || vy == 0) return(NA_real_)
    b <- cut(rank(x, ties.method = "first"), bins, labels = FALSE)
    m <- tapply(y, b, mean); w <- tapply(y, b, length)
    # subtract the expected between-bin variance due to noise in bin means
    raw <- sum(w * (m - mean(y))^2) / (n - 1)
    noise <- vy * (bins - 1) / (n - 1)
    max(0, (raw - noise) / vy)
  })
}

summarise_vec <- function(v, threshold = NA) {
  v <- v[is.finite(v)]
  q <- quantile(v, c(0.025, 0.25, 0.5, 0.75, 0.975), names = FALSE)
  out <- c(n = length(v), mean = mean(v), sd = sd(v),
           q025 = q[1], q25 = q[2], median = q[3], q75 = q[4], q975 = q[5])
  if (is.finite(threshold)) out <- c(out, p_above = mean(v > threshold))
  out
}

# Monte Carlo standard error of a quantile (for choosing the number of draws)
mc_se_quantile <- function(v, p) {
  v <- v[is.finite(v)]; n <- length(v)
  q <- quantile(v, p, names = FALSE)
  d <- density(v, n = 512)
  f <- approx(d$x, d$y, q)$y
  sqrt(p * (1 - p) / n) / max(f, 1e-12)
}
