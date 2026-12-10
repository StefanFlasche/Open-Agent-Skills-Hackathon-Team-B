# dq_overview.R: one look at every column of a workbook, before any check is written.
#
# Usage, from the project root:
#   Rscript .agents/skills/dq-dimensions/scripts/dq_overview.R <workbook.xlsx> [out.md]
#
# For each column: Excel cell kinds, blanks, distinct values, and either the most
# common values or, for columns where most values are unique (names, ids), only
# the shapes of the values (digits -> 9, letters -> a), so no person's name or id
# is printed. Writes markdown to out.md (default: stdout).

args <- commandArgs(trailingOnly = TRUE)
here <- dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]))
source(file.path(here, "dq_helpers.R"))
wb <- dq_read(args[1])
out <- c(paste0("# Overview of `", args[1], "`"), "")
for (sh in names(wb$text)) {
  df <- wb$text[[sh]]; ty <- wb$cell[[sh]]
  out <- c(out, paste0("## ", sh, " (", nrow(df), " rows)"), "",
           "| Column | Cell kinds | Blank | Distinct | Common values, or shapes for mostly-unique columns |",
           "|---|---|---|---|---|")
  for (cl in names(df)) {
    x <- df[[cl]]; ok <- !.blank(x); nd <- length(unique(x[ok]))
    mostly_unique <- nd > 0.5 * max(1, sum(ok)) && nd > 50
    shown <- if (mostly_unique) {
      paste("shapes:", .tab(gsub("a+", "a", gsub("9+", "9", gsub("[A-Za-z]", "a", gsub("[0-9]", "9", x[ok])))), 6))
    } else .tab(paste0("'", x[ok], "'"), 12)
    out <- c(out, sprintf("| %s | %s | %d | %d | %s |", cl, .tab(ty[[cl]], 4), sum(!ok), nd,
                          gsub("|", "/", shown, fixed = TRUE)))
  }
  out <- c(out, "")
}
if (length(args) >= 2) writeLines(out, args[2]) else cat(out, sep = "\n")
