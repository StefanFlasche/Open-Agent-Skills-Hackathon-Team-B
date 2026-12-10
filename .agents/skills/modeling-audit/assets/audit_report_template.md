# Modeling Process Integrity Audit Certificate

- **Audited output directory**: `{{output_dir}}`
- **Audited script(s)**: `{{scripts}}`
- **Audited report**: `{{report}}`
- **Audit date**: `{{audit_date}}`
- **Overall verdict**: **{{verdict}}** (`{{n_pass}} PASS / {{n_skip}} SKIP [N/A] / {{n_fail}} FAIL`)

## 1. Automated 12-Gate Scorecard (`M1–M12`)

Source: `modeling_audit_summary.csv`

| Gate | Dimension | Status | Evidence |
|---|---|---|---|
| {{populate_from_modeling_audit_summary_csv}} | | | |

## 2. Anti-Leakage & Anti-Cheating Summary
- **Temporal split hygiene**: {{leakage_summary}}
- **Dynamic estimation (no hardcoded answers)**: {{hardcoding_summary}}

## 3. Parsimony, Calibration & Traceability Verdict
- **Model tier vs data capabilities**: {{parsimony_summary}}
- **Calibration & naive-baseline skill**: {{calibration_summary}}
- **Recommendations / caveats for human reviewer**: {{recommendations}}
