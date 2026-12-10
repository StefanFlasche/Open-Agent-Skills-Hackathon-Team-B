#!/usr/bin/env Rscript
# Turn reported parameter values (estimate and interval, e.g. from the
# literature or a fit) into sampling distributions, and check the fit.
#
# Input CSV columns:
#   name, family            required
#   estimate, lo, hi        reported point estimate and interval
#   level                   coverage of (lo, hi), default 0.95
#   estimate_type           median (default) or mean
#   p1, p2                  give these instead to set the parameters directly
#   source                  optional, carried through (citation or "fit")
#
# Usage:
#   Rscript params_from_ci.R --input params.csv --out params_fitted.csv

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "uncert_lib.R"))

opts <- parse_args(commandArgs(TRUE), list(input = "", out = "params_fitted.csv",
                                           `max-mismatch` = "0.05"))
d <- read_csv_checked(opts$input, "parameter")
need_cols(d, c("name", "family"), "parameter file")
if (anyDuplicated(d$name)) fail("duplicate parameter names: ",
                                paste(unique(d$name[duplicated(d$name)]), collapse = ", "))
bad <- setdiff(unique(d$family), FAMILIES)
if (length(bad)) fail("unknown family: ", paste(bad, collapse = ", "),
                      ". Use one of: ", paste(FAMILIES, collapse = ", "))
for (cl in c("estimate", "lo", "hi", "level", "p1", "p2"))
  d[[cl]] <- if (cl %in% names(d)) suppressWarnings(as.numeric(d[[cl]])) else NA_real_
if (!"estimate_type" %in% names(d)) d$estimate_type <- "median"
d$estimate_type[is.na(d$estimate_type) | d$estimate_type == ""] <- "median"
if (!all(d$estimate_type %in% c("median", "mean"))) fail("estimate_type must be median or mean")
d$level[is.na(d$level)] <- 0.95
if (any(d$level <= 0 | d$level > 1)) fail("level must be in (0, 1]")
if (!"source" %in% names(d)) d$source <- ""
maxmis <- as.numeric(opts$`max-mismatch`)

res <- vector("list", nrow(d))
warn <- character()
for (i in seq_len(nrow(d))) {
  r <- d[i, ]
  if (is.finite(r$p1) && (is.finite(r$p2) || r$family == "fixed")) {
    p1 <- r$p1; p2 <- r$p2; mis <- NA_real_
  } else {
    if (r$family == "fixed") {
      if (!is.finite(r$estimate)) fail("parameter '", r$name, "': fixed needs estimate or p1")
      f <- dist_from_ci("fixed", r$estimate, NA, NA)
    } else {
      if (!all(is.finite(c(r$lo, r$hi))))
        fail("parameter '", r$name, "': give lo and hi (or p1 and p2)")
      f <- tryCatch(dist_from_ci(r$family, r$estimate, r$lo, r$hi, r$level, r$estimate_type),
                    error = function(e) fail("parameter '", r$name, "': ", conditionMessage(e)))
    }
    p1 <- f$p1; p2 <- f$p2; mis <- f$mismatch
    if (is.finite(mis) && mis > maxmis)
      warn <- c(warn, sprintf(paste0("'%s': %s cannot reproduce the reported values ",
        "(largest error %.0f%% of the interval width). The interval may be ",
        "asymmetric in a way this family cannot match; try another family."),
        r$name, r$family, 100 * mis))
  }
  q <- qdist(r$family, c(0.025, 0.5, 0.975), p1, p2)
  res[[i]] <- data.frame(name = r$name, family = r$family, p1 = p1, p2 = p2,
    mean = mean_dist(r$family, p1, p2), sd = sd_dist(r$family, p1, p2),
    q025 = q[1], median = q[2], q975 = q[3],
    reported_estimate = r$estimate, reported_lo = r$lo, reported_hi = r$hi,
    level = r$level, estimate_type = r$estimate_type, mismatch = mis,
    source = r$source, stringsAsFactors = FALSE)
}
out <- do.call(rbind, res)
dir.create(dirname(opts$out), showWarnings = FALSE, recursive = TRUE)
write.csv(out, opts$out, row.names = FALSE)
print(out[, c("name", "family", "p1", "p2", "mean", "q025", "median", "q975", "mismatch")],
      digits = 4, row.names = FALSE)
for (w in warn) message("WARNING: ", w)
missing_src <- out$name[out$source == "" | is.na(out$source)]
if (length(missing_src)) message("NOTE: no source given for: ", paste(missing_src, collapse = ", "))
cat("Wrote", opts$out, "\n")
