# Language notes

The specification is language-neutral. This page lists library choices and the traps that make one language's output differ from another's. It covers R and Python. For another language, apply the same checks: library defaults are what cause differences.

## Checking the runtime

| Language | Runtime check | Libraries needed |
|---|---|---|
| R | `Rscript --version` | `readxl` (cells), `jsonlite` (run record), `openssl` or `digest` (SHA-256). Check with `Rscript -e 'requireNamespace("readxl")'` |
| Python | `python3 --version` (on Windows, `python` or `py`), 3.9 or later | Nothing beyond the standard library. `openpyxl` if installed |

Install nothing without the user's agreement.

## R

- **Read cells with** `readxl::read_excel(path, sheet, col_names = FALSE, col_types = "list", trim_ws = FALSE, .name_repair = "minimal")`. `col_types = "list"` gives each cell its own type (character, numeric, logical, POSIXct, or NA), which the column profile needs.
- **`trim_ws` defaults to `TRUE`.** Leave it on and padding is silently removed from text, which breaks "values as stored".
- **readxl turns error cells into NA**, and does not report formulas without a value, hidden sheets or merged ranges. Read those from the package parts: `unz(path, "xl/workbook.xml")` with `readLines`, or `xml2`. Worksheet parts can be tens of megabytes: test for `<f` and `t="e"` with a fixed-string search before running a heavier regular expression.
- **Dates come back as POSIXct in UTC.** A date with no time part is midnight. A time-only value comes back on 1899-12-31. readxl applies the 1900 leap-year rule of spec section 7 and returns NA for serial 60.
- **Rounding:** `round()` rounds halves to even. For dates, use `floor(x + 0.5)` on the number of seconds.
- **Sorting:** `sort()` uses the locale's collation. Use `sort(x, method = "radix")` for code-point order.
- **Do not write CSVs with `write.csv`**, which quotes every text field, **or `readr::write_csv`**, which prints numbers with up to 17 digits. Format each value with `sprintf("%.15g", x)` and the spec's quoting rule, then write the lines with `writeLines(enc2utf8(lines), con, sep = "\n", useBytes = TRUE)` on a binary connection.
- **Regular expressions:** use `perl = TRUE`, and spell the padding class out as `[ \t\r\n ]`.
- **SHA-256:** `as.character(openssl::sha256(file(path)))`, or `digest::digest(file = path, algo = "sha256")`.
- **JSON:** `jsonlite::write_json(x, path, auto_unbox = TRUE, pretty = 2, null = "null", na = "null", digits = NA)`. Wrap one-element vectors that must stay arrays (such as `header`) in `I()`.

## Python

- **With openpyxl:** `load_workbook(path, read_only=True, data_only=True)`. `cell.is_date` identifies dates. Error cells come back as strings such as `#N/A`: treat them as empty and count them. Formulas with no cached value come back as `None`. Visibility is `ws.sheet_state`.
- **Without openpyxl** (the standard library is enough for `.xlsx`):
  - read the parts with `zipfile`, and stream large sheets with `xml.etree.ElementTree.iterparse`, clearing elements as you go;
  - map relationship ids through `xl/_rels/workbook.xml.rels`;
  - resolve text from `xl/sharedStrings.xml` (join the `<t>` of the rich-text `<r>` runs, skipping phonetic `<rPh>` runs, and decode `_xHHHH_` escapes), `t="inlineStr"` (`<is><t>`) and `t="str"` (formula string);
  - booleans are `t="b"`, errors `t="e"`;
  - a number is a date when its style's `numFmtId` (from `cellXfs` in `xl/styles.xml`) matches the rule in spec section 6 (built-in ids, or a custom code in `<numFmts>`, all `;` sections). openpyxl's `is_date` is close but not identical: check it against the spec's list;
  - convert serials as spec section 7 says, including Excel's 1900 leap-year rule (serials below 60 count from 1899-12-31, serial 60 is empty), or from 1904-01-01 when `date1904` is set;
  - count merged ranges as elements named exactly `mergeCell`: a plain text search for `<mergeCell` also counts the `<mergeCells>` wrapper;
  - cell references (`AB12`) can skip columns and rows, so place each value by its reference, not by its order.
- **CSV:** do not use `csv.writer`. It writes a row of one empty field as `""`, which breaks spec section 8 for one-column tables, and its default line ending is CRLF. Write each field with a small quoting function (quote only on comma, double quote, CR or LF), join with commas, and end each line with `\n`. Open the file with `newline=""` and `encoding="utf-8"`. Reading back with `csv.reader` returns `[]` for an empty line: treat it as one empty field.
- **Numbers:** `'%.15g' % x`, which gives the same text as R's `sprintf`. `repr` and `str` give up to 17 significant digits (`0.30000000000000004` instead of `0.3`). Both languages print negative zero as `-0`: convert it to `0`.
- **Regular expressions:** `\d` and `\s` match Unicode digits and spaces in Python 3 `str` patterns. Use `[0-9]` and the explicit padding class.
- **Rounding:** `round()` rounds halves to even. For dates, use `math.floor(x + 0.5)` on the number of seconds.
- **Sorting:** `sorted()` on file names is already code-point order.
- **SHA-256:** `hashlib.sha256`, reading the file in chunks. **JSON:** `json.dump(obj, f, indent=2, ensure_ascii=False)`.
