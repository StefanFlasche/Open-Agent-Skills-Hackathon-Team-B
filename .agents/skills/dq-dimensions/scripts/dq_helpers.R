# dq_helpers.R: common data-quality checks for the dq-dimensions skill.
#
# Every check returns list(rows = <data row numbers affected>, examples = <text>)
# or, for checks on a whole sheet, list(n = <count>, examples = <text>).
# dq_finding() turns that into one row of dq_findings.csv.
# Nothing here changes the data.
#
# Needs: readxl, stringdist   (install.packages(c("readxl", "stringdist")))

suppressPackageStartupMessages({
  library(readxl)
  library(stringdist)
})

# ------------------------------------------------------------------ reading
# Reads every sheet once, keeping both the text of each cell and the kind of
# cell Excel stored (text, number, date, logical, blank), so that D01 can see
# a column that mixes date cells with text.
dq_read <- function(path) {
  out <- list(text = list(), cell = list())
  for (sh in excel_sheets(path)) {
    raw <- read_excel(path, sheet = sh, col_types = "list", trim_ws = FALSE, .name_repair = "minimal")
    txt <- as.data.frame(lapply(raw, function(col) vapply(col, .cell_text, "")),
                         stringsAsFactors = FALSE, check.names = FALSE)
    typ <- as.data.frame(lapply(raw, function(col) vapply(col, .cell_type, "")),
                         stringsAsFactors = FALSE, check.names = FALSE)
    txt[txt == ""] <- NA
    out$text[[sh]] <- txt
    out$cell[[sh]] <- typ
  }
  out
}
.cell_text <- function(v) {
  if (length(v) == 0 || is.null(v) || (length(v) == 1 && is.na(v))) return("")
  if (inherits(v, "POSIXt")) return(format(v, "%Y-%m-%d"))
  if (is.numeric(v)) return(format(v, scientific = FALSE, trim = TRUE, digits = 15))
  as.character(v)
}
.cell_type <- function(v) {
  if (length(v) == 0 || is.null(v) || (length(v) == 1 && is.na(v))) return("blank")
  if (inherits(v, "POSIXt")) return("date")
  if (is.numeric(v)) return("number")
  if (is.logical(v)) return("logical")
  "text"
}

# ------------------------------------------------------------------ small tools
.blank <- function(x) is.na(x) | trimws(x) == ""
.norm  <- function(x) gsub("[[:punct:][:space:]]+", "", tolower(trimws(x)))
.tab   <- function(x, k = 8) {               # "value (n); value (n)" for the k most common
  t <- sort(table(x), decreasing = TRUE)
  if (!length(t)) return("")
  t <- head(t, k)
  paste0(names(t), " (", as.integer(t), ")", collapse = "; ")
}
dq_as_date <- function(x) {                  # ISO text or Excel serial number -> Date
  d <- suppressWarnings(as.Date(x, format = "%Y-%m-%d"))
  ser <- is.na(d) & grepl("^[0-9]{5}(\\.0+)?$", x)
  d[ser] <- as.Date(as.numeric(x[ser]), origin = "1899-12-30")
  d
}

# ------------------------------------------------------------------ D01 structure
# Columns the dictionary lists but the sheet lacks, columns the sheet has but the
# dictionary lacks, and columns whose cells mix Excel storage kinds.
dq_structure <- function(wb, sheet, dict_cols) {
  have <- names(wb$text[[sheet]])
  miss <- setdiff(dict_cols, have); extra <- setdiff(have, dict_cols)
  types <- wb$cell[[sheet]]
  mixed <- names(types)[vapply(types, function(t) length(setdiff(unique(t), "blank")) > 1, TRUE)]
  mixdesc <- vapply(mixed, function(m) paste0(m, " [", .tab(types[[m]][types[[m]] != "blank"]), "]"), "")
  ex <- c(if (length(miss)) paste("missing:", paste(miss, collapse = ", ")),
          if (length(extra)) paste("not in dictionary:", paste(extra, collapse = ", ")),
          if (length(mixed)) paste("mixed cell kinds:", paste(mixdesc, collapse = "; ")))
  list(n = length(miss) + length(extra) + length(mixed), examples = paste(ex, collapse = " | "),
       n_checked = length(union(dict_cols, have)), value_free = TRUE)
}

# ------------------------------------------------------------------ D02 representation
# Values that mean the same once case, spaces and punctuation are ignored, or that
# `synonyms` maps to one label, but are written differently. The most common
# spelling in each group counts as the reference; every other spelling is affected.
dq_variants <- function(x, synonyms = NULL) {
  ok <- !.blank(x)
  key <- .norm(x)
  canon <- character()
  if (!is.null(synonyms)) {
    lab <- names(synonyms)
    syn <- setNames(.norm(rep(lab, lengths(synonyms))), .norm(unlist(synonyms, use.names = FALSE)))
    hit <- key %in% names(syn); key[hit] <- syn[key[hit]]
    canon <- setNames(lab, .norm(lab))
  }
  # reference spelling: the synonyms' label if it occurs as written, else the most common spelling
  ref <- tapply(x[ok], key[ok], function(v) names(sort(table(v), decreasing = TRUE))[1])
  for (g in intersect(names(ref), names(canon))) if (any(x[ok] == canon[[g]])) ref[[g]] <- canon[[g]]
  bad <- which(ok & x != ref[key])
  groups <- unique(key[bad])
  ex <- vapply(head(groups, 6), function(g) {
    v <- x[ok & key == g]; paste0("'", ref[[g]], "' also written ", .tab(paste0("'", v[v != ref[[g]]], "'"), 6))
  }, "")
  list(rows = bad, examples = paste(ex, collapse = " | "))
}

# Shape of each value (a run of digits -> 9, a run of letters -> a, leading zeros and
# spaces marked); rows not in the most common shape are affected. For ids, codes and dates.
dq_formats <- function(x) {
  ok <- !.blank(x)
  pat <- gsub("a+", "a", gsub("9+", "9", gsub("[A-Za-z]", "a", gsub("[0-9]", "9", x))))
  pat[grepl("^0[0-9]", x)] <- "0 then digits (padded)"
  pat[ok & x != trimws(x)] <- paste(pat[ok & x != trimws(x)], "(with spaces)")
  top <- names(sort(table(pat[ok]), decreasing = TRUE))[1]
  list(rows = which(ok & pat != top), examples = paste("patterns:", .tab(pat[ok])), value_free = TRUE)
}

dq_whitespace <- function(x) {
  bad <- which(!.blank(x) & x != trimws(x))
  list(rows = bad, examples = .tab(paste0("'", x[bad], "'"), 6))
}

dq_not_numeric <- function(x) {
  bad <- which(!.blank(x) & is.na(suppressWarnings(as.numeric(x))))
  pat <- gsub("[0-9]+", "N", x[bad])
  list(rows = bad, examples = paste("forms:", .tab(pat)))
}

dq_bad_date <- function(x) {
  bad <- which(!.blank(x) & is.na(dq_as_date(x)))
  list(rows = bad, examples = .tab(x[bad], 6))
}

# ------------------------------------------------------------------ D03 validity
# Values outside an allowed set. With normalise = TRUE, spelling variants of an
# allowed value are accepted, so only truly invalid values remain.
dq_not_in <- function(x, allowed, normalise = TRUE, synonyms = NULL) {
  ok <- !.blank(x)
  k <- if (normalise) .norm(x) else x
  a <- if (normalise) .norm(c(allowed, unlist(synonyms))) else c(allowed, unlist(synonyms))
  bad <- which(ok & !(k %in% a))
  ex <- ""
  if (length(bad)) {   # nearest allowed value for each invalid value, by spelling
    t <- sort(table(x[bad]), decreasing = TRUE)
    near <- vapply(names(t), function(v) {
      s <- stringsim(tolower(v), tolower(allowed), method = "osa")
      if (max(s) >= 0.6) paste0(" -> nearest '", allowed[which.max(s)], "'") else ""
    }, "")
    ex <- paste0("'", head(names(t), 8), "' (", head(as.integer(t), 8), ")", head(near, 8), collapse = "; ")
  }
  list(rows = bad, examples = ex)
}

# Pairs of values (e.g. an area and its parent region) not found together in a reference
# list of pairs written "a|b".
dq_pair_lookup <- function(x, y, ref_pairs) {
  ok <- !.blank(x) & !.blank(y)
  bad <- which(ok & !(paste(.norm(x), .norm(y), sep = "|") %in%
                       vapply(strsplit(ref_pairs, "|", fixed = TRUE), function(p) paste(.norm(p), collapse = "|"), "")))
  list(rows = bad, examples = if (length(bad)) paste("pairs:", .tab(paste(x[bad], y[bad], sep = " / "), 6)) else "")
}

dq_range <- function(x, min = -Inf, max = Inf, extract_number = FALSE) {
  v <- if (extract_number) suppressWarnings(as.numeric(sub("^\\s*(-?[0-9.]+).*$", "\\1", x)))
       else suppressWarnings(as.numeric(x))
  bad <- which(!is.na(v) & (v < min | v > max))
  list(rows = bad, examples = if (length(bad)) paste0("values: ", .tab(v[bad], 8),
       " (allowed ", min, " to ", max, ")") else "")
}

dq_date_range <- function(x, min, max) {
  d <- dq_as_date(x); lo <- as.Date(min); hi <- as.Date(max)
  bad <- which(!is.na(d) & (d < lo | d > hi))
  list(rows = bad, examples = if (length(bad)) paste0(sum(d[bad] < lo), " before ", lo, ", ",
       sum(d[bad] > hi), " after ", hi, "; range ", min(d[bad]), " to ", max(d[bad])) else "")
}

# ------------------------------------------------------------------ D04 completeness
dq_missing <- function(x, placeholders = c("na", "n/a", "unknown", "-", "?", "999", "none", "null")) {
  ph <- !.blank(x) & .norm(x) %in% .norm(placeholders)
  bad <- which(.blank(x) | ph)
  list(rows = bad, examples = paste0(sum(.blank(x)), " blank, ", sum(ph), " placeholder",
       if (any(ph)) paste0(" (", .tab(x[ph], 4), ")") else ""))
}

# ------------------------------------------------------------------ D05 / D07 pairs of fields
# Rows where `has` is filled in but `needs` is blank.
dq_requires <- function(has, needs) {
  bad <- which(!.blank(has) & .blank(needs))
  list(rows = bad, examples = if (length(bad)) paste("values of the filled field:", .tab(has[bad], 5)) else "")
}

# Rows where both dates are present and `later` is before `earlier`.
dq_date_order <- function(earlier, later) {
  a <- dq_as_date(earlier); b <- dq_as_date(later)
  bad <- which(!is.na(a) & !is.na(b) & b < a)
  gap <- as.integer(b[bad] - a[bad])
  list(rows = bad, examples = if (length(bad)) paste0("days out of order: median ", median(gap),
       ", range ", min(gap), " to ", max(gap)) else "", value_free = TRUE)
}

# ------------------------------------------------------------------ D06 uniqueness
# Every copy after the first of a row repeated in all columns.
dq_dup_exact <- function(df) {
  bad <- which(duplicated(df))
  list(rows = bad, examples = paste(length(bad), "repeated rows"), value_free = TRUE)
}

# Rows sharing a key (e.g. an id) with another row; reports how many of those
# groups disagree in other columns (likely different people under one id).
dq_dup_key <- function(df, key, normalise = TRUE) {
  k <- df[[key]]; if (normalise) k <- sub("^0+", "", sub("\\.0+$", "", gsub("^[A-Za-z]+-", "", trimws(k))))
  ok <- !.blank(k)
  bad <- which(ok & (duplicated(k) | duplicated(k, fromLast = TRUE)))
  grp <- split(bad, k[bad])
  other <- setdiff(names(df), key)
  differ <- sum(vapply(grp, function(g) {
    sub <- df[g, other, drop = FALSE]
    any(vapply(sub, function(col) length(unique(col[!.blank(col)])) > 1, TRUE))
  }, TRUE))
  list(rows = bad, examples = paste0(length(grp), " keys used more than once; ", differ,
       " of them with conflicting values in other columns"), value_free = TRUE)
}

# Candidate near-duplicates: rows in the same block (e.g. same region and event
# date) whose names are similar (>= threshold, edit-distance similarity that
# counts swapped letters as one edit) and that agree on every other column
# where both have a value. Flags pairs only; decides nothing.
dq_near_dup <- function(df, name, block, threshold = 0.8, ignore = character()) {
  keep <- complete.cases(df[block]) & !.blank(df[[name]])
  idx <- which(keep)
  b <- do.call(paste, c(df[idx, block, drop = FALSE], sep = "\r"))
  cmp <- setdiff(names(df), c(name, ignore))
  pairs <- list(); sims <- numeric()
  for (g in split(idx, b)) {
    if (length(g) < 2 || length(g) > 500) next
    nm <- tolower(df[[name]][g])
    s <- stringsimmatrix(nm, nm, method = "osa")
    hit <- which(s >= threshold & upper.tri(s), arr.ind = TRUE)
    for (h in seq_len(nrow(hit))) {
      i <- g[hit[h, 1]]; j <- g[hit[h, 2]]
      a <- unlist(df[i, cmp]); c2 <- unlist(df[j, cmp])
      if (all(.blank(a) | .blank(c2) | a == c2)) {
        pairs[[length(pairs) + 1]] <- c(i, j); sims <- c(sims, s[hit[h, 1], hit[h, 2]])
      }
    }
  }
  rows <- sort(unique(unlist(pairs)))
  exact_name <- sum(sims == 1)
  list(rows = rows, pairs = pairs,
       examples = paste0(length(pairs), " candidate pairs (", exact_name, " with identical names, ",
                         length(pairs) - exact_name, " with similar names); similarity ",
                         if (length(sims)) paste(round(range(sims), 2), collapse = " to ") else "-"),
       value_free = TRUE)
}

# ------------------------------------------------------------------ D08 / D11 against references
# Values not found in a reference vector (another sheet's column, a map file's list).
dq_lookup <- function(x, ref, normalise = FALSE) {
  k <- if (normalise) .norm(x) else x
  r <- if (normalise) .norm(ref) else ref
  bad <- which(!.blank(x) & !(k %in% r))
  list(rows = bad, examples = paste0(length(unique(x[bad])), " distinct values not found"), value_free = TRUE)
}

# A figure from the data against the figure it should equal.
dq_total <- function(observed, expected, label = "") {
  d <- observed - expected
  list(n = abs(d), examples = paste0(label, if (nzchar(label)) ": " else "", "data ", observed,
       ", expected ", expected, ", difference ", sprintf("%+d", as.integer(round(d)))),
       n_checked = expected, value_free = TRUE)
}

# ------------------------------------------------------------------ D09 / D10 summaries
# Values beyond k interquartile ranges from the quartiles.
dq_outlier <- function(x, k = 3) {
  v <- suppressWarnings(as.numeric(x)); q <- quantile(v, c(.25, .75), na.rm = TRUE); r <- diff(q)
  lo <- q[1] - k * r; hi <- q[2] + k * r
  bad <- which(!is.na(v) & (v < lo | v > hi))
  list(rows = bad, examples = paste0("outside ", round(lo, 2), " to ", round(hi, 2), ": ", .tab(v[bad], 6)))
}

# Delay in days between two dates: rows over `max_days` are affected; the
# examples give the distribution.
dq_delay <- function(from, to, max_days = 30) {
  d <- as.integer(dq_as_date(to) - dq_as_date(from))
  bad <- which(!is.na(d) & d > max_days)
  q <- quantile(d, c(.5, .9, .99), na.rm = TRUE)
  list(rows = bad, examples = paste0("delay median ", q[1], ", 90th pct ", q[2], ", 99th pct ", q[3],
       " days; ", length(bad), " over ", max_days), value_free = TRUE)
}

# ------------------------------------------------------------------ D12 personal data
dq_identifying <- function(x) list(rows = which(!.blank(x)), examples = "values not shown: identifies people",
                                   value_free = TRUE)

# ------------------------------------------------------------------ findings
# One row of dq_findings.csv. `n_total` is the number of rows the check looked
# at. Row numbers are Excel row numbers (data row + 1 for the header).
dq_finding <- function(check, res, n_total, identifying = character()) {
  n <- if (!is.null(res$n)) as.integer(res$n) else length(res$rows)
  if (!is.null(res$n_checked)) n_total <- res$n_checked
  ex <- gsub("[\r\n]+", " ", res$examples %||% "")
  # never show values from a column that identifies people
  if (any(unlist(check$columns) %in% identifying) && !isTRUE(res$value_free))
    ex <- "values not shown: the column identifies people"
  data.frame(
    check_id = check$id, dimension = check$dimension, sheet = check$sheet,
    columns = paste(unlist(check$columns), collapse = ";"),
    status = if (n > 0) "present" else "absent",
    n_affected = n, n_checked = as.integer(n_total),
    pct = if (n_total > 0) round(100 * n / n_total, 2) else NA_real_,
    examples = ex,
    excel_rows = if (!is.null(res$rows) && length(res$rows)) paste(head(res$rows + 1, 15), collapse = ";") else "",
    stringsAsFactors = FALSE)
}
`%||%` <- function(a, b) if (is.null(a) || length(a) == 0) b else a

dq_write_findings <- function(findings, path) {
  out <- do.call(rbind, findings)
  write.csv(out, path, row.names = FALSE, na = "")
  invisible(out)
}
