#!/usr/bin/env Rscript
# Probabilistic uncertainty propagation and sensitivity analysis.
#
# Three subcommands. `design` and `analyse` exchange plain CSV files, so the
# model can be written in any language; `run` does both for an R model.
#
#   design   draw parameter sets: Latin hypercube or Monte Carlo draws from
#            the fitted distributions (params_from_ci.R output), optional rank
#            correlations, optional joint draws (posterior / bootstrap samples,
#            resampled row-wise so their correlation is kept), plus one-way
#            rows (each parameter at its 2.5% and 97.5% quantile, the others at
#            their median) for a tornado plot.
#   analyse  read the design and the model outputs (one row per run, matched on
#            `run`) and write: output summaries with intervals, partial rank
#            correlations, first-order variance shares, tornado table and plots.
#   run      design + evaluate an R function `model(p)` from --model + analyse.
#
# Usage:
#   Rscript sensitivity.R design --params params_fitted.csv --n 1000 \
#       [--method lhs|mc] [--corr corr.csv] [--joint draws.csv] \
#       [--oneway yes|no] [--seed 1] --out design.csv
#   (evaluate the model on every row of design.csv; write outputs.csv with a
#    `run` column and one numeric column per output)
#   Rscript sensitivity.R analyse --design design.csv --outputs outputs.csv \
#       [--threshold 1] --out-dir sens/
#   Rscript sensitivity.R run --params params_fitted.csv --model model.R \
#       --n 1000 [--threshold 1] --out-dir sens/
#
# corr.csv: square matrix, first column = parameter names, header = names.

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "uncert_lib.R"))

args <- commandArgs(TRUE)
if (!length(args) || !args[1] %in% c("design", "analyse", "run"))
  fail("first argument must be design, analyse or run")
cmd <- args[1]
defaults <- list(params = "", n = "1000", method = "lhs", corr = "", joint = "",
                 oneway = "yes", seed = "1", out = "design.csv", design = "",
                 outputs = "", threshold = "", `out-dir` = "sensitivity",
                 model = "")
opts <- parse_args(args[-1], defaults)
set.seed(as.integer(opts$seed))

make_design <- function(opts) {
  spec <- read_csv_checked(opts$params, "parameter")
  need_cols(spec, c("name", "family"), "parameter file")
  if (!all(c("p1", "p2") %in% names(spec)))
    fail("parameter file has no p1/p2 columns. Run params_from_ci.R first to turn ",
         "estimates and intervals into distributions.")
  bad <- setdiff(unique(spec$family), FAMILIES)
  if (length(bad)) fail("unknown family: ", paste(bad, collapse = ", "))
  ok <- is.finite(spec$p1) & (is.finite(spec$p2) | spec$family == "fixed")
  if (!all(ok)) fail("parameters without p1/p2: ", paste(spec$name[!ok], collapse = ", "),
                     ". Run params_from_ci.R first.")
  n <- suppressWarnings(as.integer(opts$n))
  if (!is.finite(n) || n < 10) fail("--n must be an integer >= 10")
  if (!opts$method %in% c("lhs", "mc")) fail("--method must be lhs or mc")
  corr <- NULL
  if (opts$corr != "") {
    cm <- read_csv_checked(opts$corr, "correlation")
    rn <- cm[[1]]; cm <- as.matrix(cm[, -1, drop = FALSE]); rownames(cm) <- rn
    if (!identical(sort(rn), sort(colnames(cm)))) fail("correlation matrix row and column names differ")
    cm <- cm[rn, rn, drop = FALSE]
    if (any(abs(cm - t(cm)) > 1e-8) || any(abs(diag(cm) - 1) > 1e-8) || any(abs(cm) > 1))
      fail("correlation matrix must be symmetric with 1 on the diagonal")
    if (length(setdiff(rn, spec$name))) fail("correlation names not in parameters: ",
                                             paste(setdiff(rn, spec$name), collapse = ", "))
    if (min(eigen(cm, symmetric = TRUE, only.values = TRUE)$values) <= 0)
      fail("correlation matrix is not positive definite")
    corr <- cm
  }
  joint <- NULL
  if (opts$joint != "") {
    joint <- read_csv_checked(opts$joint, "joint draws")
    clash <- intersect(names(joint), spec$name)
    if (length(clash)) fail("parameters given both in --params and --joint: ",
                            paste(clash, collapse = ", "))
    if (nrow(joint) < 100) message("WARNING: only ", nrow(joint), " joint draws; tails will be poorly represented")
  }
  X <- draw_params(spec, n, opts$method, corr, joint)
  design <- data.frame(run = seq_len(n), type = "sample", varied = "", X,
                       check.names = FALSE, stringsAsFactors = FALSE)
  if (opts$oneway == "yes") {
    base <- X[1, , drop = FALSE]
    for (j in seq_len(nrow(spec))) base[[spec$name[j]]] <- qdist(spec$family[j], 0.5, spec$p1[j], spec$p2[j])
    if (!is.null(joint)) for (cl in names(joint)) base[[cl]] <- if (is.numeric(joint[[cl]])) median(joint[[cl]]) else joint[[cl]][1]
    rows <- list(data.frame(type = "base", varied = "", base, check.names = FALSE))
    vary <- spec[spec$family != "fixed", ]
    for (j in seq_len(nrow(vary))) for (lv in c("low", "high")) {
      r <- base
      r[[vary$name[j]]] <- qdist(vary$family[j], if (lv == "low") 0.025 else 0.975, vary$p1[j], vary$p2[j])
      rows[[length(rows) + 1]] <- data.frame(type = lv, varied = vary$name[j], r, check.names = FALSE)
    }
    if (!is.null(joint)) for (cl in names(joint)) if (is.numeric(joint[[cl]])) for (lv in c("low", "high")) {
      r <- base
      r[[cl]] <- quantile(joint[[cl]], if (lv == "low") 0.025 else 0.975, names = FALSE)
      rows[[length(rows) + 1]] <- data.frame(type = lv, varied = cl, r, check.names = FALSE)
    }
    ow <- do.call(rbind, rows)
    ow <- cbind(run = n + seq_len(nrow(ow)), ow)
    design <- rbind(design, ow[, names(design)])
  }
  design
}

analyse <- function(design, outputs, threshold, out_dir) {
  need_cols(design, c("run", "type"), "design")
  need_cols(outputs, "run", "outputs")
  outs <- setdiff(names(outputs), "run")
  outs <- outs[vapply(outputs[outs], is.numeric, logical(1))]
  if (!length(outs)) fail("outputs file has no numeric output columns besides `run`")
  m <- merge(design, outputs[, c("run", outs)], by = "run")
  if (nrow(m) < nrow(design)) message("WARNING: ", nrow(design) - nrow(m), " design rows have no output")
  dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
  pars <- setdiff(names(design), c("run", "type", "varied"))
  pars <- pars[vapply(design[pars], is.numeric, logical(1))]
  smp <- m[m$type == "sample", ]
  if (nrow(smp) < 10) fail("fewer than 10 sampled runs with outputs")
  thr <- suppressWarnings(as.numeric(threshold))

  summ <- do.call(rbind, lapply(outs, function(o) {
    v <- smp[[o]]; nbad <- sum(!is.finite(v))
    s <- summarise_vec(v, thr)
    se <- if (sum(is.finite(v)) > 50) mc_se_quantile(v, 0.975) else NA
    data.frame(output = o, t(s), mc_se_q975 = se, non_finite = nbad, check.names = FALSE)
  }))
  write.csv(summ, file.path(out_dir, "output_summary.csv"), row.names = FALSE)

  sens <- do.call(rbind, lapply(outs, function(o) {
    ok <- is.finite(smp[[o]])
    X <- smp[ok, pars, drop = FALSE]; y <- smp[[o]][ok]
    pr <- prcc(X, y)
    if (!nrow(pr)) return(NULL)
    fo <- first_order_binned(X[, pr$parameter, drop = FALSE], y)
    data.frame(output = o, pr, first_order_share = fo[pr$parameter], stringsAsFactors = FALSE)
  }))
  if (!is.null(sens)) {
    sens <- sens[order(sens$output, -abs(sens$prcc)), ]
    write.csv(sens, file.path(out_dir, "sensitivity_indices.csv"), row.names = FALSE)
  }

  tor <- NULL
  if (any(m$type == "base")) {
    b <- m[m$type == "base", ][1, ]
    tor <- do.call(rbind, lapply(outs, function(o) {
      lo <- m[m$type == "low", c("varied", o)]; hi <- m[m$type == "high", c("varied", o)]
      t2 <- merge(lo, hi, by = "varied", suffixes = c("_low", "_high"))
      if (!nrow(t2)) return(NULL)
      data.frame(output = o, parameter = t2$varied, base = b[[o]],
                 at_low = t2[[paste0(o, "_low")]], at_high = t2[[paste0(o, "_high")]],
                 swing = abs(t2[[paste0(o, "_high")]] - t2[[paste0(o, "_low")]]),
                 crosses_threshold = if (is.finite(thr))
                   (pmin(t2[[paste0(o, "_low")]], t2[[paste0(o, "_high")]]) < thr) !=
                   (pmax(t2[[paste0(o, "_low")]], t2[[paste0(o, "_high")]]) < thr) else NA)
    }))
    if (!is.null(tor)) {
      tor <- tor[order(tor$output, -tor$swing), ]
      write.csv(tor, file.path(out_dir, "tornado.csv"), row.names = FALSE)
    }
  }

  # plots
  for (o in outs) {
    png(file.path(out_dir, paste0("sensitivity_", make.names(o), ".png")), 1400, 700, res = 120)
    op <- par(mfrow = c(1, 2), mar = c(4, 9, 3, 1))
    if (!is.null(tor) && any(tor$output == o)) {
      t1 <- tor[tor$output == o, ]; t1 <- t1[order(t1$swing), ]
      rng <- range(c(t1$at_low, t1$at_high, t1$base), finite = TRUE)
      plot(NA, xlim = rng, ylim = c(0.5, nrow(t1) + 0.5), yaxt = "n", ylab = "",
           xlab = o, main = "One-way (2.5% to 97.5%)")
      axis(2, seq_len(nrow(t1)), t1$parameter, las = 1, cex.axis = 0.8)
      for (i in seq_len(nrow(t1))) {
        rect(min(t1$base[i], t1$at_low[i]), i - 0.35, max(t1$base[i], t1$at_low[i]), i + 0.35, col = "#7aa6c2", border = NA)
        rect(min(t1$base[i], t1$at_high[i]), i - 0.35, max(t1$base[i], t1$at_high[i]), i + 0.35, col = "#d08c60", border = NA)
      }
      abline(v = t1$base[1], lty = 2)
      if (is.finite(thr)) abline(v = thr, col = "red")
      legend("bottomright", c("parameter low", "parameter high"), fill = c("#7aa6c2", "#d08c60"), bty = "n", cex = 0.8)
    } else plot.new()
    if (!is.null(sens) && any(sens$output == o)) {
      s1 <- sens[sens$output == o, ]; s1 <- s1[order(abs(s1$prcc)), ]
      barplot(s1$prcc, names.arg = s1$parameter, horiz = TRUE, las = 1, xlim = c(-1, 1),
              col = ifelse(s1$p_value < 0.05, "#555555", "#cccccc"), cex.names = 0.8,
              main = "Partial rank correlation (global)", xlab = "PRCC")
      abline(v = 0)
    } else plot.new()
    par(op); dev.off()
  }
  cat("Output summary (sampled runs):\n")
  print(summ, digits = 3, row.names = FALSE)
  if (!is.null(sens)) { cat("\nGlobal sensitivity (largest |PRCC| first):\n"); print(sens, digits = 3, row.names = FALSE) }
  if (!is.null(tor)) {
    cat("\nOne-way swings:\n"); print(tor, digits = 3, row.names = FALSE)
    if (is.finite(thr) && any(tor$crosses_threshold, na.rm = TRUE))
      message("NOTE: the conclusion relative to threshold ", thr, " changes within the plausible range of: ",
              paste(unique(tor$parameter[tor$crosses_threshold %in% TRUE]), collapse = ", "))
  }
  if (any(summ$non_finite > 0)) message("WARNING: some runs gave non-finite outputs; check the model at extreme parameter values")
  cat("\nWrote output_summary.csv, sensitivity_indices.csv, tornado.csv and plots to", out_dir, "\n")
}

if (cmd == "design") {
  d <- make_design(opts)
  dir.create(dirname(opts$out), showWarnings = FALSE, recursive = TRUE)
  write.csv(d, opts$out, row.names = FALSE)
  cat("Wrote", nrow(d), "parameter sets (", sum(d$type == "sample"), "sampled,",
      sum(d$type != "sample"), "one-way ) to", opts$out, "\n")
} else if (cmd == "analyse") {
  analyse(read_csv_checked(opts$design, "design"), read_csv_checked(opts$outputs, "outputs"),
          opts$threshold, opts$`out-dir`)
} else {
  if (opts$model == "" || !file.exists(opts$model)) fail("--model must name an R file defining model(p)")
  env <- new.env()
  sys.source(opts$model, envir = env)
  if (!exists("model", envir = env, inherits = FALSE) || !is.function(env$model))
    fail(opts$model, " must define a function model(p) returning a named numeric vector")
  d <- make_design(opts)
  res <- lapply(seq_len(nrow(d)), function(i) {
    p <- as.list(d[i, setdiff(names(d), c("run", "type", "varied")), drop = FALSE])
    v <- tryCatch(env$model(p), error = function(e) {
      message("WARNING: model failed at run ", d$run[i], ": ", conditionMessage(e)); NULL })
    v
  })
  nms <- unique(unlist(lapply(res, names)))
  if (!length(nms)) fail("model(p) must return a named numeric vector")
  outputs <- data.frame(run = d$run, t(vapply(res, function(v)
    if (is.null(v)) rep(NA_real_, length(nms)) else as.numeric(v[nms]), numeric(length(nms)))),
    check.names = FALSE)
  names(outputs) <- c("run", nms)
  dir.create(opts$`out-dir`, showWarnings = FALSE, recursive = TRUE)
  write.csv(d, file.path(opts$`out-dir`, "design.csv"), row.names = FALSE)
  write.csv(outputs, file.path(opts$`out-dir`, "outputs.csv"), row.names = FALSE)
  analyse(d, outputs, opts$threshold, opts$`out-dir`)
}
