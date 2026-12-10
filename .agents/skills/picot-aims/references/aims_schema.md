# aims.json schema

One JSON file holds everything the Z3 check reads. Field names are fixed;
the checker refuses a file without `context`, `requirements` and `aims`.

```json
{
  "context": {
    "title": "short name of the scenario",
    "briefing": "path of the briefing file",
    "data_end": "YYYY-MM-DD   last day the data covers",
    "study_start": "YYYY-MM-DD   earliest date the briefing gives for the event"
  },
  "requirements": [
    {
      "id": "R1",
      "type": "input | process | output | constraint | validation_target | context",
      "statement": "the requirement in your own words, one sentence",
      "source": {"lines": [first, last], "quote": "exact words copied from those lines"},

      "allowed_input": "only for a constraint on which file may be used: its path",
      "applies_to_domains": ["only with allowed_input: domain names exactly as the briefing writes them"]
    }
  ],
  "aims": [
    {
      "id": "A1",
      "domain": "domain name exactly as the briefing writes it",
      "type": "data_management | descriptive | analytic | predictive",
      "statement": "the aim in one sentence",
      "input_file": "path of the data file this aim uses",
      "requirements": ["R1", "R4"],
      "picot": {
        "P": {"text": "...", "data": [{"sheet": "...", "column": "...", "filter": "optional"}]},
        "I": {"text": "...", "start": "optional YYYY-MM-DD", "data": []},
        "C": {"text": "...", "data": []},
        "O": {"text": "...", "measure": "count | proportion | rate | delay | ratio | ...", "data": [ ... ]},
        "T": {"text": "...", "start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "horizon_end": "only for predictive aims"}
      }
    }
  ],
  "out_of_scope": [
    {"requirement": "R9", "reason": "why no aim serves it"}
  ]
}
```

## Not applicable elements

I and C may be marked `{"applicable": false, "reason": "..."}`. P, O and T
may not. The reason is required.

## What each aim type needs

| Type | I | C | T.horizon_end |
|---|---|---|---|
| data_management | required (the processing done) | required (what the result is checked against) | not allowed |
| descriptive | optional | required if I is given | not allowed |
| analytic | required | required | not allowed |
| predictive | optional | optional | required, after `data_end` |

## Rules the checker applies

- Every quote appears word for word in the briefing, on the lines cited
  (case, whitespace and markdown marks are ignored).
- Every requirement is served by at least one aim or listed in
  `out_of_scope` with a reason.
- Every aim lists at least one existing requirement.
- T lies between `study_start` and `data_end`. An intervention with a
  `start` date starts inside T, with time before it.
- P and O each name at least one sheet and column. Every sheet and column
  named exists in the workbook's `data_dictionary` sheet (or in its sheet
  headers if no `data_dictionary` sheet is present).
- `input_file` exists, and obeys any constraint whose
  `applies_to_domains` includes the aim's domain.
- Ids are unique. No two aims have identical PICOT.
