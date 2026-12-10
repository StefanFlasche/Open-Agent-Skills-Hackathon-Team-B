# Edge-case tests for the rt-estimation scripts (R and Python).
#
#   Rscript scripts/tests/run_tests.R
#
# Each test writes a small input, runs a script as an agent would, and checks
# that it either works or stops with a clear message (never a cryptic R error
# or silent nonsense). Exit status 1 if any test fails.

here <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))))
sdir <- normalizePath(file.path(here, ".."))
tmp <- tempfile("rt_tests_"); dir.create(tmp)
set.seed(1)

run <- function(script, args, cmd = "Rscript") {
  exe <- if (cmd == "Rscript") c(file.path(sdir, script), args) else c("-I", file.path(sdir, script), args)
  out <- suppressWarnings(system2(cmd, exe, stdout = TRUE, stderr = TRUE))
  st <- attr(out, "status"); list(status = if (is.null(st)) 0L else st, out = paste(out, collapse = "\n"))
}
wcsv <- function(df, name) { p <- file.path(tmp, name); write.csv(df, p, row.names = FALSE); p }
d0 <- as.Date("2026-03-01")
epi <- function(n, days = 50, start = d0) {
  on <- start + sort(sample(0:(days - 1), n, TRUE, prob = exp(0.08 * (0:(days - 1)))))
  data.frame(date_onset = on, date_reporting = on + rpois(n, 3))
}
results <- list()
check <- function(name, res, expect_ok, pattern = NULL) {
  ok <- if (expect_ok) res$status == 0 else res$status != 0
  if (!is.null(pattern)) ok <- ok && grepl(pattern, res$out, ignore.case = TRUE)
  # never allow raw R internals to leak as the only message
  if (!expect_ok && grepl("^Error in [a-z_.]+\\(", res$out) && !grepl("ERROR:", res$out)) ok <- FALSE
  results[[length(results) + 1]] <<- data.frame(test = name, pass = ok)
  if (!ok) cat(sprintf("FAIL %s (exit %d)\n%s\n\n", name, res$status, substr(res$out, max(1, nchar(res$out) - 600), nchar(res$out))))
}
gi <- c("--gi", "gamma:5:2")
est <- "estimate_rt.R"; fit <- "fit_delay.R"; asc <- "check_ascertainment.R"
outd <- function(n) c("--out-dir", file.path(tmp, n), "--nsim", "50")

# ---- estimate_rt.R ----------------------------------------------------------
x <- epi(400); p <- wcsv(x, "normal.csv")
check("normal input works", run(est, c("--input", p, "--report-col", "date_reporting", gi, outd("n"))), TRUE, "Latest reliable")
p <- wcsv(epi(1), "one.csv")
check("single case: clear stop", run(est, c("--input", p, "--report-col", "date_reporting", gi, outd("o"))), FALSE, "too few")
p <- wcsv(epi(25, 60), "sparse.csv")
check("sparse cases: runs, nothing reliable", run(est, c("--input", p, "--report-col", "date_reporting", gi, outd("s"))), TRUE, "none")
y <- data.frame(date_onset = rep(d0, 50), date_reporting = d0 + rpois(50, 3))
p <- wcsv(y, "sameday.csv")
check("all cases on one day: clear stop", run(est, c("--input", p, "--report-col", "date_reporting", gi, outd("sd"))), FALSE, "too few|one day")
p <- wcsv(x, "normal2.csv")
check("missing column: clear stop", run(est, c("--input", p, "--date-col", "onset", gi, outd("mc"))), FALSE, "column 'onset' not found")
z <- x; z$date_onset <- format(z$date_onset, "%d/%m/%Y"); p <- wcsv(z, "dmy.csv")
check("non-ISO dates: clear stop", run(est, c("--input", p, "--report-col", "date_reporting", gi, outd("dmy"))), FALSE, "YYYY-MM-DD")
z <- x; z$date_onset <- paste(z$date_onset, "00:00:00"); z$date_reporting <- paste(z$date_reporting, "00:00:00")
p <- wcsv(z, "posix.csv")
check("date-times accepted", run(est, c("--input", p, "--report-col", "date_reporting", gi, outd("px"))), TRUE)
p <- wcsv(x[0, ], "empty.csv")
check("empty file: clear stop", run(est, c("--input", p, gi, outd("e"))), FALSE, "no rows|too few")
z <- x; z$w <- 1.5; p <- wcsv(z, "w.csv")
check("weights > 1: clear stop", run(est, c("--input", p, "--weight-col", "w", gi, outd("w"))), FALSE, "weight")
check("malformed --gi: clear stop", run(est, c("--input", wcsv(x, "g.csv"), "--gi", "gamma:abc", outd("g"))), FALSE, "--gi")
check("no GI given: clear stop", run(est, c("--input", wcsv(x, "g2.csv"), outd("g2"))), FALSE, "generation interval")
check("--gi-from-si without incubation: clear stop",
      run(est, c("--input", wcsv(x, "g3.csv"), "--gi", "gamma:5:2", "--gi-from-si", "yes", outd("g3"))), FALSE, "incubation-fit")
check("normal GI without --gi-from-si: clear stop",
      run(est, c("--input", wcsv(x, "g4.csv"), "--gi", "normal:5:2", outd("g4"))), FALSE, "gi-from-si")
z <- x; z$imported <- 1; p <- wcsv(z, "imp.csv")
check("all cases imported: clear stop", run(est, c("--input", p, "--imported-col", "imported", gi, outd("imp"))), FALSE, "locally acquired")
inc <- as.data.frame(table(date = x$date_onset)); names(inc)[2] <- "cases"
check("incidence input works", run(est, c("--incidence", wcsv(inc, "inc.csv"), gi, outd("inc"))), TRUE, "Latest reliable")
check("unknown method: clear stop", run(est, c("--input", wcsv(x, "m.csv"), gi, "--methods", "cori,foo", outd("m"))), FALSE, "unknown method")
check("filter with no match: clear stop", run(est, c("--input", wcsv(transform(x, zone = "A"), "f.csv"), gi,
                                                     "--filter", "zone=B", outd("f"))), FALSE, "no rows")

# ---- fit_delay.R ------------------------------------------------------------
pr <- data.frame(a = d0 + 0:2, b = d0 + 0:2 + c(3, 4, 5))
check("fit_delay with 3 records: clear stop", run(fit, c("--input", wcsv(pr, "p3.csv"), "--primary", "a", "--secondary", "b")), FALSE, "too few")
pr <- data.frame(a = d0 + 0:59, b = d0 + 0:59 + rpois(60, 4) - 1)
check("fit_delay drops negatives with a message", run(fit, c("--input", wcsv(pr, "pn.csv"), "--primary", "a", "--secondary", "b",
                                                              "--truncation-date", "none")), TRUE, "negative")
check("fit_delay --allow-negative", run(fit, c("--input", wcsv(pr, "pn2.csv"), "--primary", "a", "--secondary", "b",
                                               "--allow-negative", "yes", "--truncation-date", "none")), TRUE, "normal")
check("fit_delay missing column: clear stop", run(fit, c("--input", wcsv(pr, "pm.csv"), "--primary", "zz", "--secondary", "b")), FALSE, "column 'zz' not found")
pr0 <- data.frame(a = d0 + 0:59, b = d0 + 0:59)
check("fit_delay all zero delays works", run(fit, c("--input", wcsv(pr0, "p0.csv"), "--primary", "a", "--secondary", "b",
                                                    "--truncation-date", "none")), TRUE)

# ---- check_ascertainment.R --------------------------------------------------
te <- data.frame(date_onset = d0 + sample(0:20, 300, TRUE), result = sample(c("positive", "negative"), 300, TRUE))
check("ascertainment with 3 weeks works", run(asc, c("--tests", wcsv(te, "t.csv"), "--out-dir", file.path(tmp, "a"))), TRUE)
check("ascertainment missing result column: clear stop",
      run(asc, c("--tests", wcsv(te, "t2.csv"), "--result-col", "res", "--out-dir", file.path(tmp, "a2"))), FALSE, "column 'res' not found")

# ---- Python port ------------------------------------------------------------
py <- "python/rt_estimate.py"
check("python normal input works", run(py, c("estimate", "--input", wcsv(x, "py.csv"), "--report-col", "date_reporting",
                                             gi, outd("py")), "python3"), TRUE, "Latest reliable")
check("python missing column: clear stop", run(py, c("estimate", "--input", wcsv(x, "py2.csv"), "--date-col", "onset",
                                                     gi, outd("py2")), "python3"), FALSE, "column 'onset' not found")
check("python single case: clear stop", run(py, c("estimate", "--input", wcsv(epi(1), "py3.csv"), "--report-col", "date_reporting",
                                                  gi, outd("py3")), "python3"), FALSE, "too few")
check("python sparse: runs", run(py, c("estimate", "--input", wcsv(epi(25, 60), "py4.csv"), "--report-col", "date_reporting",
                                       gi, outd("py4")), "python3"), TRUE)
check("python non-ISO dates: clear stop", run(py, c("estimate", "--input", wcsv(transform(x, date_onset = format(date_onset, "%d/%m/%Y")), "py5.csv"),
                                                    gi, outd("py5")), "python3"), FALSE, "YYYY-MM-DD")
check("python fit-delay too few: clear stop", run(py, c("fit-delay", "--input", wcsv(data.frame(a = d0 + 0:2, b = d0 + 3:5), "py6.csv"),
                                                        "--primary", "a", "--secondary", "b"), "python3"), FALSE, "too few")

res <- do.call(rbind, results)
cat(sprintf("\n%d of %d tests passed\n", sum(res$pass), nrow(res)))
print(res[!res$pass, , drop = FALSE], row.names = FALSE)
unlink(tmp, recursive = TRUE)
quit(status = if (all(res$pass)) 0 else 1)
