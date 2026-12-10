#!/usr/bin/env Rscript
# Checks that a HUMAN_REVIEW.md is complete before it is handed over:
# all sections present, no unfilled placeholders, a crude cross-check with a
# stated agreement, an assumptions table, and a verdict.
#
# Usage: Rscript check_review.R --review HUMAN_REVIEW.md

get_script_dir <- function() {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(normalizePath(sub("^--file=", "", a[1]))) else "."
}
source(file.path(get_script_dir(), "review_lib.R"))
opts <- parse_args(commandArgs(TRUE), list(review = ""))
if (opts$review == "" || !file.exists(opts$review)) fail("--review must name an existing file")
txt <- readLines(opts$review, warn = FALSE)
all <- paste(txt, collapse = "\n")
heads <- tolower(txt[grepl("^##\\s", txt)])

required <- list(
  "question and headline result" = "question|headline",
  "data fitness" = "data",
  "crude cross-check" = "crude|back-of|sanity",
  "assumptions and parameter choices" = "assumption",
  "diagnostics" = "diagnostic|convergence",
  "uncertainty and sensitivity" = "uncertainty|sensitivity",
  "red flags and open questions" = "red flag|open question|concern",
  "reviewer checklist" = "checklist",
  "verdict" = "verdict")
problems <- character()
section_text <- function(pattern) {
  i <- grep(pattern, tolower(txt))
  i <- i[grepl("^##\\s", txt[i])]
  if (!length(i)) return("")
  nxt <- which(grepl("^##\\s", txt) & seq_along(txt) > i[1])
  paste(txt[(i[1] + 1):(if (length(nxt)) nxt[1] - 1 else length(txt))], collapse = "\n")
}
for (nm in names(required)) {
  if (!any(grepl(required[[nm]], heads))) problems <- c(problems, paste0("missing section: ", nm))
  else if (nchar(gsub("\\s", "", section_text(required[[nm]]))) < 20)
    problems <- c(problems, paste0("section is empty: ", nm))
}
ph <- regmatches(all, gregexpr("<[a-z][a-z _/-]*>|TODO|TBD|\\?\\?\\?|XXX", all))[[1]]
ph <- setdiff(unique(ph), c("<br>", "<details>", "<summary>"))
if (length(ph)) problems <- c(problems, paste0("unfilled placeholders: ", paste(head(ph, 8), collapse = ", ")))

crude <- tolower(section_text(required[["crude cross-check"]]))
if (nchar(crude) && !grepl("agree|consistent|disagree|inconsistent", crude))
  problems <- c(problems, "crude cross-check does not state whether it agrees with the model")
if (nchar(crude) && !grepl("[0-9]", crude))
  problems <- c(problems, "crude cross-check contains no numbers")
ass <- section_text(required[["assumptions and parameter choices"]])
if (nchar(ass) && !grepl("\\|.*\\|", ass)) problems <- c(problems, "assumptions section has no table")
ver <- section_text(required[["verdict"]])
if (nchar(ver) && !grepl("NOT JUSTIFIED|PARTLY JUSTIFIED|JUSTIFIED", ver))
  problems <- c(problems, "verdict must state JUSTIFIED, PARTLY JUSTIFIED or NOT JUSTIFIED")
chk <- section_text(required[["reviewer checklist"]])
if (nchar(chk) && !grepl("- \\[[ xX]\\]", chk)) problems <- c(problems, "reviewer checklist has no check boxes")

if (length(problems)) {
  cat("Review INCOMPLETE:\n", paste("-", problems, collapse = "\n"), "\n", sep = "")
  quit(status = 1)
}
cat("Review complete: all sections present, crude check stated, verdict given.\n")
