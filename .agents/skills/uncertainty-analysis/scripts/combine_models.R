#!/usr/bin/env Rscript
# Structural uncertainty: compare and combine draws of the same quantity from
# several model variants (different structures, distributions or assumptions).
#
# Each input CSV holds draws (one row per draw) of the output, optionally per
# group (date, area, scenario). Outputs per-model summaries, a mixture with the
# given weights, and flags where the models disagree on the conclusion.
#
# Usage:
#   Rscript combine_models.R --draws a.csv,b.csv,c.csv --labels A,B,C \
#       --col R [--by date] [--weights 1,1,1] [--threshold 1] --out-dir comb/

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "uncert_lib.R"))

opts <- parse_args(commandArgs(TRUE), list(draws = "", labels = "", col = "", by = "",
  weights = "", threshold = "", `out-dir` = "model_comparison", seed = "1"))
set.seed(as.integer(opts$seed))
files <- strsplit(opts$draws, ",")[[1]]
if (length(files) < 2) fail("give at least two draw files in --draws (comma separated)")
labels <- if (opts$labels == "") basename(files) else strsplit(opts$labels, ",")[[1]]
if (length(labels) != length(files)) fail("--labels must have one label per file")
w <- if (opts$weights == "") rep(1, length(files)) else suppressWarnings(as.numeric(strsplit(opts$weights, ",")[[1]]))
if (length(w) != length(files) || any(!is.finite(w)) || any(w < 0) || sum(w) == 0)
  fail("--weights must be non-negative numbers, one per file")
w <- w / sum(w)
if (opts$col == "") fail("--col (the output column) is required")
thr <- suppressWarnings(as.numeric(opts$threshold))
by <- opts$by

dl <- lapply(seq_along(files), function(i) {
  d <- read_csv_checked(files[i], "draws")
  need_cols(d, c(opts$col, if (by != "") by), files[i])
  data.frame(model = labels[i], group = if (by != "") as.character(d[[by]]) else "all",
             value = suppressWarnings(as.numeric(d[[opts$col]])), stringsAsFactors = FALSE)
})
all <- do.call(rbind, dl)
groups <- unique(all$group)

rows <- list()
for (g in groups) {
  per <- lapply(seq_along(labels), function(i) all$value[all$model == labels[i] & all$group == g & is.finite(all$value)])
  have <- vapply(per, length, integer(1)) > 0
  for (i in which(have)) rows[[length(rows) + 1]] <- data.frame(group = g, model = labels[i], weight = w[i],
    t(summarise_vec(per[[i]], thr)), check.names = FALSE)
  if (sum(have) >= 2) {
    ww <- w[have] / sum(w[have])
    nmix <- 4000
    k <- sample(which(have), nmix, replace = TRUE, prob = ww)
    mix <- vapply(k, function(i) per[[i]][sample.int(length(per[[i]]), 1)], numeric(1))
    rows[[length(rows) + 1]] <- data.frame(group = g, model = "MIXTURE", weight = 1,
      t(summarise_vec(mix, thr)), check.names = FALSE)
  }
}
res <- do.call(rbind, rows)

# disagreement flags
flag <- do.call(rbind, lapply(groups, function(g) {
  r <- res[res$group == g & res$model != "MIXTURE", ]
  if (nrow(r) < 2) return(NULL)
  meds <- r$median
  # intervals that do not overlap
  no_overlap <- max(r$q025) > min(r$q975)
  # spread of medians relative to the typical interval width
  rel_spread <- diff(range(meds)) / mean(r$q975 - r$q025)
  concl <- if (is.finite(thr)) {
    side <- ifelse(r$p_above > 0.9, "above", ifelse(r$p_above < 0.1, "below", "unclear"))
    length(unique(side)) > 1
  } else NA
  data.frame(group = g, models = nrow(r), median_min = min(meds), median_max = max(meds),
             spread_vs_interval = rel_spread, intervals_disjoint = no_overlap,
             conclusion_differs = concl)
}))

dir.create(opts$`out-dir`, showWarnings = FALSE, recursive = TRUE)
write.csv(res, file.path(opts$`out-dir`, "model_summaries.csv"), row.names = FALSE)
if (!is.null(flag)) write.csv(flag, file.path(opts$`out-dir`, "model_disagreement.csv"), row.names = FALSE)

show <- if (length(groups) > 6) tail(groups, 6) else groups
cat("Per-model and mixture summaries", if (length(groups) > 6) "(last 6 groups)", ":\n")
print(res[res$group %in% show, ], digits = 3, row.names = FALSE)
if (!is.null(flag)) {
  nd <- sum(flag$intervals_disjoint); nc <- sum(flag$conclusion_differs %in% TRUE)
  cat(sprintf("\nGroups where model intervals do not overlap: %d of %d\n", nd, nrow(flag)))
  if (is.finite(thr)) cat(sprintf("Groups where models reach different conclusions about %s > %g: %d\n", opts$col, thr, nc))
  if (nd > 0 || nc > 0) message("NOTE: structural uncertainty matters here. Report the models separately as well as the mixture; ",
                                "a mixture hides disagreement that a decision-maker should see.")
}
cat("Wrote model_summaries.csv and model_disagreement.csv to", opts$`out-dir`, "\n")
