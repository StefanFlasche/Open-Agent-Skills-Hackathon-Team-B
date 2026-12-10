# Check whether changes in testing or case finding could explain changes in
# case counts (and therefore Rt) rather than changes in transmission.
#
#   Rscript check_ascertainment.R --tests tested.csv --date-col date_onset \
#     --result-col result --positive-value positive \
#     [--alerts alerts.csv --alerts-date-col date] [--pending pending.csv \
#      --pending-date-col date_reporting] --out-dir out/
#
# --tests    one row per tested person (positive or negative)
# --alerts   optional; rows with a date and counts columns alerts,
#            investigated, validated (any subset; summed per date)
# --pending  optional; one row per suspected case not tested yet
# --exclude-last N   days at the end treated as incomplete (default 7)
# --weeks N          weeks compared for trends (default 4)

args <- commandArgs(trailingOnly = TRUE)
opt <- function(k, default = NULL) {
  i <- match(paste0("--", k), args); if (is.na(i)) default else args[i + 1] }
here <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))))
source(file.path(here, "rt_lib.R"))
out_dir <- opt("out-dir", "ascertainment"); dir.create(out_dir, FALSE, TRUE)
EXCL <- as.integer(opt("exclude-last", 7)); NW <- as.integer(opt("weeks", 4))
lines_out <- character()
say <- function(...) { s <- sprintf(...); lines_out <<- c(lines_out, s); cat(s, "\n") }
flags <- character()
flag <- function(...) { s <- sprintf(...); flags <<- c(flags, s) }
wk_of <- function(d) as.Date(cut(d, "week"))           # Monday of the week

te <- read_input_csv(opt("tests"), "tests")
dcol <- opt("date-col", "date_onset"); rcol <- opt("result-col", "result")
need_col(te, dcol, "tests"); need_col(te, rcol, "tests")
td <- parse_date_col(te[[dcol]], dcol)
pos <- tolower(as.character(te[[rcol]])) == tolower(opt("positive-value", "positive"))
ok <- !is.na(td)
if (sum(ok) == 0) fail("no tests with a date in column '%s'", dcol)
if (!any(pos)) message("Note: no test result equals '", opt("positive-value", "positive"), "' (check --positive-value)")
T_end <- if (!is.null(opt("end-date"))) as.Date(opt("end-date")) else max(td[ok])
cutoff <- T_end - EXCL
wk <- data.frame(week = wk_of(td[ok]), pos = pos[ok])
weekly <- aggregate(cbind(tested = 1, positive = pos) ~ week, wk, sum)
weekly$positivity <- weekly$positive / weekly$tested

if (!is.null(opt("alerts"))) {
  al <- read_input_csv(opt("alerts"), "alerts")
  acol <- opt("alerts-date-col", "date"); need_col(al, acol, "alerts")
  al$week <- wk_of(parse_date_col(al[[acol]], acol))
  cols <- intersect(c("alerts", "investigated", "validated"), names(al))
  aw <- aggregate(al[cols], list(week = al$week), sum, na.rm = TRUE)
  weekly <- merge(weekly, aw, all = TRUE)
  if (all(c("alerts", "investigated") %in% cols)) weekly$share_investigated <- weekly$investigated / weekly$alerts
  if (all(c("alerts", "validated") %in% cols)) weekly$share_validated <- weekly$validated / weekly$alerts
}
if (!is.null(opt("pending"))) {
  pe <- read_input_csv(opt("pending"), "pending")
  pcol <- opt("pending-date-col", "date_reporting"); need_col(pe, pcol, "pending")
  pw <- as.data.frame(table(week = wk_of(parse_date_col(pe[[pcol]], pcol))))
  pw$week <- as.Date(as.character(pw$week)); names(pw)[2] <- "pending"
  weekly <- merge(weekly, pw, all.x = TRUE); weekly$pending[is.na(weekly$pending)] <- 0
}
weekly$complete <- weekly$week + 6 <= cutoff
weekly <- weekly[order(weekly$week), ]
num <- sapply(weekly, is.numeric); wo <- weekly; wo[num] <- lapply(wo[num], round, 3)
write.csv(wo, file.path(out_dir, "ascertainment_weekly.csv"), row.names = FALSE)
say("Weekly testing and case finding (week starting; incomplete weeks marked FALSE):")
print(wo, row.names = FALSE)

cw <- tail(weekly[weekly$complete, ], NW)
if (nrow(cw) >= 2) {
  rel <- function(x) tail(x, 1) / mean(head(x, -1))
  say("")
  say("Last %d complete weeks (%s to %s):", nrow(cw), min(cw$week), max(cw$week))
  r_t <- rel(cw$tested); r_p <- rel(cw$positive)
  say("  tested: last week %.0f vs %.0f average before (x%.2f)", tail(cw$tested, 1), mean(head(cw$tested, -1)), r_t)
  say("  positive: x%.2f; positivity %.1f%% -> %.1f%%", r_p, 100 * cw$positivity[1], 100 * tail(cw$positivity, 1))
  if (r_t < 0.67 || r_t > 1.5)
    flag("Testing volume changed (x%.2f in the last complete week): case counts can change without a change in transmission.", r_t)
  jumps <- weekly$week[-1][abs(log(weekly$tested[-1] / weekly$tested[-nrow(weekly)])) > log(1.5) & weekly$complete[-1]]
  if (length(jumps)) flag("Week-on-week change in tests > 50%% in weeks starting %s: check for changes in case definition or testing policy.",
                          paste(jumps, collapse = ", "))
  if (tail(cw$positivity, 1) > 0.2)
    flag("Positivity %.0f%% (> 20%%): testing is likely missing cases; if the number tested cannot grow, case counts understate growth and Rt is biased towards 1.",
         100 * tail(cw$positivity, 1))
  if (r_t <= 1.1 && r_p > 1.5)
    say("  Positives grow while tests are flat. This fits real growth against a stable background of other illness, but also a testing ceiling: check whether alerts go untested or wait longer.")
  for (v in intersect(c("share_investigated", "share_validated"), names(cw))) {
    ch <- tail(cw[[v]], 1) - cw[[v]][1]
    say("  %s: %.0f%% -> %.0f%%", v, 100 * cw[[v]][1], 100 * tail(cw[[v]], 1))
    if (abs(ch) > 0.10) flag("%s changed by %+.0f percentage points over %d weeks: case finding changed.", v, 100 * ch, nrow(cw))
  }
}
if ("pending" %in% names(weekly)) {
  lw <- tail(weekly, 2)
  share <- sum(lw$pending) / sum(lw$pending + lw$tested)
  say("  Untested suspected cases in the last 2 weeks: %d (%.0f%% of tested + pending)", sum(lw$pending), 100 * share)
  if (share > 0.2) flag("%.0f%% of recent suspected cases are untested: recent counts depend on the positivity assumed for them.", 100 * share)
}
say("")
if (length(flags)) { say("FLAGS (a person should review these before Rt is used):"); for (f in flags) say("  - %s", f) } else
  say("No flags: no sign that testing or case finding changed in the period checked.")
writeLines(lines_out, file.path(out_dir, "ascertainment_summary.txt"))

png(file.path(out_dir, "ascertainment.png"), width = 1600, height = 1200, res = 150)
par(mfrow = c(3, 1), mar = c(2.5, 4.5, 2, 1))
cc <- ifelse(weekly$complete, "grey40", "grey80")
barplot(rbind(weekly$positive, weekly$tested - weekly$positive), names.arg = format(weekly$week, "%d %b"),
        col = c("firebrick", "grey80"), border = NA, main = "Tested per week: positive (red) and negative (grey)")
plot(weekly$week, 100 * weekly$positivity, type = "b", pch = 19, col = cc, ylab = "%", xlab = "",
     main = "Test positivity (light points: incomplete weeks)")
if ("share_investigated" %in% names(weekly)) {
  yl <- range(100 * c(weekly$share_investigated, weekly$share_validated), na.rm = TRUE)
  plot(weekly$week, 100 * weekly$share_investigated, type = "b", pch = 19, ylim = yl, ylab = "%", xlab = "",
       main = "Share of alerts investigated (black) and validated (blue)")
  if ("share_validated" %in% names(weekly)) lines(weekly$week, 100 * weekly$share_validated, type = "b", pch = 19, col = "#2166AC")
} else plot.new()
invisible(dev.off())
cat("Outputs in", normalizePath(out_dir), "\n")
