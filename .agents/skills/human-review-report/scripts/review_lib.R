# Shared helpers for the human-review-report skill. Base R only.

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

parse_dates <- function(x, what) {
  x <- substr(trimws(as.character(x)), 1, 10)
  d <- as.Date(x, format = "%Y-%m-%d")
  bad <- sum(is.na(d) & !is.na(x) & x != "")
  if (bad > 0 && bad == sum(!is.na(x) & x != "")) fail(what, ": no dates in YYYY-MM-DD format")
  if (bad > 0) message("NOTE: ", bad, " unparseable ", what, " values dropped")
  d
}

# ---------------------------------------------------------------------------
# MCMC diagnostics (Vehtari et al. 2021, simplified, rank-normalised split R-hat
# and bulk ESS via Geyer's initial positive sequence)
# ---------------------------------------------------------------------------
split_chains <- function(x, chain) {
  out <- list()
  for (ch in unique(chain)) {
    v <- x[chain == ch]; n <- length(v); h <- floor(n / 2)
    if (h < 2) next
    out[[length(out) + 1]] <- v[1:h]
    out[[length(out) + 1]] <- v[(n - h + 1):n]
  }
  m <- min(vapply(out, length, integer(1)))
  sapply(out, function(v) v[seq_len(m)])
}

rhat_basic <- function(M) {
  n <- nrow(M)
  B <- n * var(colMeans(M)); W <- mean(apply(M, 2, var))
  if (W == 0) return(NA_real_)
  sqrt(((n - 1) / n * W + B / n) / W)
}

rank_normalise <- function(M) {
  r <- rank(M, ties.method = "average")
  matrix(qnorm((r - 3 / 8) / (length(M) + 1 / 4)), nrow(M))
}

rhat <- function(x, chain) {
  M <- split_chains(x, chain)
  if (is.null(dim(M)) || ncol(M) < 2) return(NA_real_)
  bulk <- rhat_basic(rank_normalise(M))
  fold <- rhat_basic(rank_normalise(abs(M - median(M))))
  max(bulk, fold)
}

ess <- function(x, chain) {
  M <- split_chains(x, chain)
  if (is.null(dim(M))) return(NA_real_)
  M <- rank_normalise(M)
  n <- nrow(M); m <- ncol(M)
  if (n < 4) return(NA_real_)
  # biased autocovariance of each chain, lags 0..n-1, via FFT
  acov <- sapply(seq_len(m), function(j) {
    v <- c(M[, j] - mean(M[, j]), rep(0, n))
    Re(fft(Mod(fft(v))^2, inverse = TRUE))[1:n] / (2 * n) / n
  })
  acov <- matrix(acov, nrow = n)
  W <- mean(apply(M, 2, var))
  varp <- (n - 1) / n * W + if (m > 1) var(colMeans(M)) else 0
  if (!is.finite(varp) || varp == 0) return(NA_real_)
  rho <- 1 - (W - rowMeans(acov)) / varp
  rho[1] <- 1
  # Geyer initial positive sequence over pairs of lags
  s <- 0; t <- 1
  while (t + 1 <= n) {
    pr <- rho[t] + rho[t + 1]
    if (pr < 0) break
    s <- s + pr; t <- t + 2
  }
  tau <- -1 + 2 * s
  m * n / max(tau, 1 / log10(m * n))
}

# Pairwise correlation flags
corr_flags <- function(C, thr = 0.8) {
  out <- list()
  nm <- colnames(C)
  for (i in seq_len(ncol(C) - 1)) for (j in (i + 1):ncol(C)) {
    if (is.finite(C[i, j]) && abs(C[i, j]) >= thr)
      out[[length(out) + 1]] <- data.frame(param1 = nm[i], param2 = nm[j], correlation = C[i, j])
  }
  if (length(out)) do.call(rbind, out) else
    data.frame(param1 = character(), param2 = character(), correlation = numeric())
}
