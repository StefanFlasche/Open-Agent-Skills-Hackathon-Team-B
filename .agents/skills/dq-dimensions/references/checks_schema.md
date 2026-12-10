# dq_checks.json

The one file that says what is checked. `dq_run.R` runs it, `check_dq.py`
proves it complete and consistent.

```json
{
  "context": {
    "workbook": "path of the data file, from the project root",
    "briefing": "path of the briefing",
    "study_start": "YYYY-MM-DD   earliest date the briefing gives for the event",
    "data_end": "YYYY-MM-DD      last day the data covers"
  },
  "columns": [
    {"sheet": "linelist", "column": "age", "kind": "number"},
    {"sheet": "linelist", "column": "case_name", "kind": "name"}
  ],
  "checks": [
    {
      "id": "C001",
      "dimension": "D02",
      "sheet": "linelist",
      "columns": ["sex"],
      "rule": "One spelling per label",
      "severity": "high",
      "helper": "dq_variants",
      "args": {"x": {"col": "sex"}, "synonyms": {"female": ["f", "woman"], "male": ["m", "man"]}},
      "question": "optional: what a person must decide if the problem is present"
    },
    {
      "id": "C002", "dimension": "D04", "sheet": "linelist", "columns": [],
      "rule": "Cell is blank or a placeholder", "severity": "medium",
      "helper": "dq_missing", "args": {"x": {"col": "$column"}},
      "for_each": "all"
    },
    {
      "id": "C003", "dimension": "D11", "sheet": "linelist", "columns": ["date_onset"],
      "rule": "Earliest confirmed onset is the briefing's date", "severity": "medium",
      "helper": "custom", "function": "earliest_confirmed_onset"
    }
  ],
  "not_applicable": [
    {"dimension": "D09", "sheet": "facilities", "column": "longitude", "reason": "why"},
    {"dimension": "D06", "sheet": "population", "column": null, "reason": "why (sheet level)"}
  ]
}
```

## Fields

- `columns`: every column of the data dictionary, once, with its kind
  (`references/dimensions.md`). Add `"identifying": true` to any other column
  that identifies a person.
- `checks[].for_each`: a list of columns, or `"all"` for every dictionary
  column of the sheet. The check runs once per column, `{"col": "$column"}`
  standing for it; findings are named `C002:age`, `C002:sex`, ...
- `checks[].args`: arguments of the helper. References to data are written
  as described at the top of `scripts/dq_run.R` (`col`, `cols`, `sheet_df`,
  `ref`, `geojson`, `dictionary_columns`, `wb`, `count_rows`, `count_where`,
  `count_distinct`, `sum`). Anything else is passed as written.
- `helper: "custom"`: for a check no helper covers. Define
  `function_name <- function(wb, sheet)` in `dq_custom.R`, returning
  `list(rows = <data row numbers>, examples = "...")` or `list(n = , examples = )`.
  Use the helpers' small tools (`.norm`, `.blank`, `dq_as_date`). Never put
  names or ids in `examples`.
- `not_applicable`: column-level gaps name a column; sheet-level gaps have
  `"column": null`; a workbook without anything to compare with the briefing
  uses `{"dimension": "D11", "sheet": "*", "column": null}`.

## Helpers (scripts/dq_helpers.R)

| Helper | Dimension | Arguments |
|---|---|---|
| `dq_structure` | D01 | `wb`, `sheet`, `dict_cols` |
| `dq_variants` | D02 | `x`, `synonyms` (label -> list of other ways it is written) |
| `dq_formats` | D02 | `x` (ids, codes) |
| `dq_whitespace` | D02 | `x` |
| `dq_not_numeric` | D02 | `x` |
| `dq_bad_date` | D02 | `x` |
| `dq_not_in` | D03 | `x`, `allowed`, `normalise` (default true), `synonyms` |
| `dq_range` | D03, D09 | `x`, `min`, `max`, `extract_number` |
| `dq_date_range` | D03, D10 | `x`, `min`, `max` (ISO dates) |
| `dq_missing` | D04 | `x`, `placeholders` |
| `dq_requires` | D05, D07 | `has`, `needs` |
| `dq_dup_exact` | D06 | `df` |
| `dq_dup_key` | D06 | `df`, `key` |
| `dq_near_dup` | D06 | `df`, `name`, `block`, `threshold` (0.8), `ignore` |
| `dq_date_order` | D07 | `earlier`, `later` |
| `dq_pair_lookup` | D07, D08 | `x`, `y`, `ref_pairs` (a geojson reference with two properties) |
| `dq_lookup` | D08 | `x`, `ref` |
| `dq_total` | D08, D11 | `observed`, `expected`, `label` |
| `dq_outlier` | D09 | `x`, `k` (3) |
| `dq_delay` | D09, D10 | `from`, `to`, `max_days` |
| `dq_identifying` | D12 | `x` |

## What check_dq.py proves

- Coverage: each column is checked on each dimension its kind needs
  (D02, D03, D04, D09, D12 per `references/dimensions.md`), and each sheet on
  D01, D05, D06, D07, D08, D10, and the workbook on D11, or the gap is in
  `not_applicable` with a reason.
- Well-formed: unique ids, valid dimensions, sheets and columns that exist,
  helpers that exist, a rule and a severity on every check.
- Consistent: number ranges on one column overlap; allowed-value lists on one
  column share a value; no allowed date is after `data_end`; per sheet, all
  date ranges and date orders can hold for one record at once.
- Findings: one per check, status agrees with the count, counts within the
  rows checked, no value from an identifying column shown.
