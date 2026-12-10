#!/usr/bin/env python3
"""Check a set of PICOT aims and pipeline requirements with the Z3 solver.

Usage (from the project root):
    python .agents/skills/picot-aims/scripts/check_aims.py \
        --aims outputs/01_aims/aims.json \
        --briefing README.md \
        --workbook data-scenario-B/raw/outbreak_data_2026-04-29.xlsx \
        --outdir outputs/01_aims

What it does
  1. Reads aims.json (schema: see the skill's references/aims_schema.md).
  2. Turns every value into a Z3 fact (dates become day numbers, aim types an
     enumeration, presence of fields booleans).
  3. Adds every rule as a *named* assertion, then asks Z3 whether facts and
     rules can all hold at once.
       sat   -> PASS: every rule holds. Writes formalized_aim.md.
       unsat -> FAIL: Z3 returns the names of the rules that conflict with the
                facts (the "unsat core"). No formalized_aim.md is written.
  4. Always writes aims.smt2 (the whole formalisation in SMT-LIB, the solver's
     standard text format) and z3_report.json.

Exit code: 0 = pass, 1 = rules violated, 2 = aims.json unreadable or malformed.
Requires: python -m pip install z3-solver openpyxl
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys

try:
    import z3
except ImportError:
    sys.exit("z3-solver is not installed: run  python -m pip install z3-solver openpyxl")

AIM_TYPES = ["data_management", "descriptive", "analytic", "predictive"]
REQ_TYPES = ["input", "process", "output", "constraint", "validation_target", "context"]
PICOT = ["P", "I", "C", "O", "T"]


# ---------------------------------------------------------------- helpers
def norm(s):
    """Collapse whitespace and markdown emphasis so quotes match the briefing."""
    s = re.sub(r"[*_`|]", "", str(s))
    return re.sub(r"\s+", " ", s).strip().lower()


def day(s):
    """ISO date -> integer day number (Z3 works with integers)."""
    return dt.date.fromisoformat(str(s)).toordinal()


def nonempty(x):
    return isinstance(x, str) and x.strip() != ""


def read_dictionary(workbook):
    """Return {(sheet, column)} from the workbook's data_dictionary sheet, plus sheet names."""
    if not workbook:
        return None, None
    import openpyxl
    wb = openpyxl.load_workbook(workbook, read_only=True)
    sheets = set(wb.sheetnames)
    pairs = set()
    if "data_dictionary" in wb.sheetnames:
        for row in wb["data_dictionary"].iter_rows(min_row=2, values_only=True):
            if row[0] and row[1]:
                pairs.add((str(row[0]).strip(), str(row[1]).strip()))
    else:  # fall back to header rows
        for ws in wb.worksheets:
            hdr = next(ws.iter_rows(max_row=1, values_only=True), ())
            pairs |= {(ws.title, str(h).strip()) for h in hdr if h}
    return pairs, sheets


# ---------------------------------------------------------------- main check
def build(spec, briefing_text, dict_pairs, sheets, root):
    s = z3.Solver()
    s.set(unsat_core=True)
    rules = []  # (label, expression, plain-language description)
    facts = []  # the values read from aims.json, as Z3 equalities

    def fact(*exprs):
        s.add(*exprs)
        facts.extend(exprs)

    def rule(label, expr, text):
        s.assert_and_track(expr, z3.Bool(label))
        rules.append((label, expr, text))

    AimType, aim_consts = z3.EnumSort("AimType", AIM_TYPES)
    T = dict(zip(AIM_TYPES, aim_consts))

    ctx = spec.get("context", {})
    reqs = spec.get("requirements", [])
    aims = spec.get("aims", [])
    oos = {o.get("requirement"): o.get("reason", "") for o in spec.get("out_of_scope", [])}
    req_ids = [r.get("id") for r in reqs]
    aim_ids = [a.get("id") for a in aims]
    lines = briefing_text.splitlines()
    nbrief = norm(briefing_text)

    # ---- context: the dates that anchor every time window
    data_end = z3.Int("data_end")
    study_start = z3.Int("study_start")
    fact(data_end == day(ctx["data_end"]), study_start == day(ctx["study_start"]))
    rule("CTX.study_start_before_data_end", study_start <= data_end,
         "context.study_start is on or before context.data_end")

    # ---- requirements: unique ids, valid type, quote really in the briefing
    rule("REQ.ids_unique", z3.BoolVal(len(req_ids) == len(set(req_ids)) and len(req_ids) > 0),
         "requirement ids are unique and there is at least one requirement")
    for r in reqs:
        rid = r.get("id", "?")
        src = r.get("source", {})
        quote = src.get("quote", "")
        ln = src.get("lines", [])
        in_brief = nonempty(quote) and norm(quote) in nbrief
        in_lines = False
        if in_brief and len(ln) == 2 and 1 <= ln[0] <= ln[1] <= len(lines):
            in_lines = norm(quote) in norm(" ".join(lines[ln[0] - 1:ln[1]]))
        q_ok, l_ok = z3.Bool(f"{rid}__quote_found"), z3.Bool(f"{rid}__lines_match")
        fact(q_ok == in_brief, l_ok == in_lines)
        rule(f"{rid}.type_valid", z3.BoolVal(r.get("type") in REQ_TYPES), f"{rid}: type is one of {REQ_TYPES}")
        rule(f"{rid}.statement_present", z3.BoolVal(nonempty(r.get("statement"))), f"{rid}: has a statement")
        rule(f"{rid}.quote_in_briefing", q_ok, f"{rid}: source.quote appears word for word in the briefing")
        rule(f"{rid}.quote_on_cited_lines", l_ok, f"{rid}: source.lines cover the quoted text")
        if r.get("type") == "constraint" and r.get("allowed_input"):
            path = os.path.join(root, r["allowed_input"])
            rule(f"{rid}.allowed_input_exists", z3.BoolVal(os.path.exists(path)),
                 f"{rid}: allowed_input {r['allowed_input']} exists in the project")

    # ---- aims
    rule("AIM.ids_unique", z3.BoolVal(len(aim_ids) == len(set(aim_ids)) and len(aim_ids) > 0),
         "aim ids are unique and there is at least one aim")
    covered = set()
    for a in aims:
        aid = a.get("id", "?")
        p = a.get("picot", {})
        typ = a.get("type")
        rule(f"{aid}.type_valid", z3.BoolVal(typ in AIM_TYPES), f"{aid}: type is one of {AIM_TYPES}")
        if typ not in AIM_TYPES:
            continue
        t = z3.Const(f"{aid}__type", AimType)
        fact(t == T[typ])
        rule(f"{aid}.statement_present", z3.BoolVal(nonempty(a.get("statement"))), f"{aid}: has a one-sentence aim")

        # presence / applicability of each PICOT element
        has = {}
        appl = {}
        for k in PICOT:
            e = p.get(k, {}) or {}
            has[k] = z3.Bool(f"{aid}__has_{k}")
            appl[k] = z3.Bool(f"{aid}__applicable_{k}")
            fact(has[k] == nonempty(e.get("text")))
            fact(appl[k] == bool(e.get("applicable", True)))
            if not e.get("applicable", True):
                rule(f"{aid}.{k}_na_has_reason", z3.BoolVal(nonempty(e.get("reason"))),
                     f"{aid}: {k} marked not applicable must give a reason")
        rule(f"{aid}.P_present", z3.And(appl["P"], has["P"]), f"{aid}: Population is stated")
        rule(f"{aid}.O_present", z3.And(appl["O"], has["O"]), f"{aid}: Outcome is stated")
        rule(f"{aid}.T_present", z3.And(appl["T"], has["T"]), f"{aid}: Time is stated")
        for k in ("I", "C"):
            rule(f"{aid}.{k}_stated_if_applicable", z3.Implies(appl[k], has[k]),
                 f"{aid}: {k}, when applicable, is stated")
        rule(f"{aid}.I_required_for_analytic_or_dm",
             z3.Implies(z3.Or(t == T["analytic"], t == T["data_management"]), appl["I"]),
             f"{aid}: analytic and data-management aims name an intervention/exposure (I)")
        rule(f"{aid}.C_required_when_I", z3.Implies(z3.And(appl["I"], t != T["predictive"]), appl["C"]),
             f"{aid}: an intervention/exposure needs a comparator (C), except in predictive aims")
        mtype = (p.get("O") or {}).get("measure")
        rule(f"{aid}.O_measure_named", z3.BoolVal(nonempty(mtype)),
             f"{aid}: Outcome names its measure (count, proportion, rate, delay, ratio, R, ...)")

        # time window
        Te = p.get("T", {}) or {}
        start, end, hz = z3.Int(f"{aid}__start"), z3.Int(f"{aid}__end"), z3.Int(f"{aid}__horizon_end")
        has_h = z3.Bool(f"{aid}__has_horizon")
        try:
            fact(start == day(Te["start"]), end == day(Te["end"]))
            fact(has_h == bool(Te.get("horizon_end")))
            fact(hz == (day(Te["horizon_end"]) if Te.get("horizon_end") else 0))
            dates_ok = True
        except (KeyError, ValueError, TypeError):
            dates_ok = False
        rule(f"{aid}.T_dates_iso", z3.BoolVal(dates_ok), f"{aid}: T.start and T.end are ISO dates (YYYY-MM-DD)")
        if dates_ok:
            rule(f"{aid}.T_start_before_end", start <= end, f"{aid}: T.start <= T.end")
            rule(f"{aid}.T_within_data", z3.And(start >= study_start, end <= data_end),
                 f"{aid}: the observed window lies between context.study_start and context.data_end")
            rule(f"{aid}.T_horizon_iff_predictive", has_h == (t == T["predictive"]),
                 f"{aid}: a projection horizon is given if and only if the aim is predictive")
            rule(f"{aid}.T_horizon_after_data", z3.Implies(has_h, hz > data_end),
                 f"{aid}: a projection horizon lies after context.data_end")
            # an intervention with a start date must fall inside the window, with time before it
            I_e = p.get("I", {}) or {}
            if I_e.get("applicable", True) and I_e.get("start"):
                istart = z3.Int(f"{aid}__intervention_start")
                fact(istart == day(I_e["start"]))
                rule(f"{aid}.I_start_inside_T", z3.And(start < istart, istart <= end),
                     f"{aid}: the intervention starts inside the window, with time before it to compare")

        # data mapping: P and O must be computable, every reference must exist
        for k in ("P", "I", "C", "O"):
            refs = (p.get(k) or {}).get("data", []) or []
            if k in ("P", "O"):
                rule(f"{aid}.{k}_has_data", z3.BoolVal(len(refs) > 0),
                     f"{aid}: {k} names at least one sheet/column it is computed from")
            if dict_pairs is not None:
                for j, ref in enumerate(refs):
                    sh, col = ref.get("sheet"), ref.get("column")
                    ok = (sh in sheets) and (col is None or (sh, col) in dict_pairs)
                    rule(f"{aid}.{k}_ref{j+1}_exists", z3.BoolVal(ok),
                         f"{aid}: {k} data reference {sh}.{col} exists in the data dictionary")

        # input file and briefing constraints on which file a domain may use
        inp = a.get("input_file", "")
        rule(f"{aid}.input_exists", z3.BoolVal(nonempty(inp) and os.path.exists(os.path.join(root, inp))),
             f"{aid}: input_file exists in the project")
        for r in reqs:
            if r.get("type") == "constraint" and r.get("allowed_input") and \
               str(a.get("domain", "")).strip() in [str(d).strip() for d in r.get("applies_to_domains", [])]:
                rule(f"{aid}.input_obeys_{r['id']}", z3.BoolVal(inp == r["allowed_input"]),
                     f"{aid}: input_file is {r['allowed_input']}, as {r['id']} requires for its domain")

        # traceability
        refs = a.get("requirements", [])
        rule(f"{aid}.traces_to_requirement", z3.BoolVal(len(refs) > 0 and all(x in req_ids for x in refs)),
             f"{aid}: lists at least one requirement, and only ones that exist")
        covered |= set(refs)

    # every requirement is served by an aim or explicitly put out of scope
    for rid in req_ids:
        rule(f"{rid}.covered_or_out_of_scope", z3.BoolVal(rid in covered or nonempty(oos.get(rid, ""))),
             f"{rid}: is served by at least one aim, or listed in out_of_scope with a reason")
    # no two aims identical in all of P, I, C, O, T
    sig = [json.dumps({k: a.get("picot", {}).get(k) for k in PICOT}, sort_keys=True) for a in aims]
    rule("AIM.no_identical_picot", z3.BoolVal(len(sig) == len(set(sig))), "no two aims have identical PICOT")
    return s, rules, facts


def render_md(spec, rules, aims_hash, args):
    ctx = spec.get("context", {})
    req_by = {r["id"]: r for r in spec["requirements"]}
    out = [f"# Formalized aims: {ctx.get('title', 'analysis aims')}", "",
           f"Briefing: `{args.briefing}`. Data extract up to {ctx.get('data_end')}; "
           f"study period from {ctx.get('study_start')}.", "",
           f"**Z3 check: PASS.** {len(rules)} rules hold together (Z3 {z3.get_version_string()}). "
           f"Checked file: `{os.path.relpath(args.aims)}` (sha256 `{aims_hash[:16]}`). "
           f"Full formalisation: `aims.smt2`.", "",
           "## Aims", ""]
    for a in spec["aims"]:
        p = a["picot"]
        out += [f"### {a['id']}. {a['statement']}", "",
                f"Domain: {a.get('domain', '')}. Type: {a['type']}. Input: `{a.get('input_file', '')}`.", "",
                "| | Element | Specification | Data |", "|---|---|---|---|"]
        names = {"P": "Population", "I": "Intervention / exposure", "C": "Comparison", "O": "Outcome", "T": "Time"}
        for k in PICOT:
            e = p.get(k, {}) or {}
            if not e.get("applicable", True):
                spec_txt = f"Not applicable: {e.get('reason', '')}"
            else:
                spec_txt = e.get("text", "")
                if k == "O" and e.get("measure"):
                    spec_txt += f" (measure: {e['measure']})"
                if k == "T":
                    spec_txt += f" [{e.get('start')} to {e.get('end')}" + \
                        (f"; projected to {e['horizon_end']}]" if e.get("horizon_end") else "]")
                if k == "I" and e.get("start"):
                    spec_txt += f" (from {e['start']})"
            data = "; ".join(f"`{d.get('sheet')}.{d.get('column')}`" + (f" {d['filter']}" if d.get("filter") else "")
                             for d in e.get("data", []) or [])
            out.append(f"| {k} | {names[k]} | {spec_txt.replace('|', '/')} | {data.replace('|', '/')} |")
        out += ["", "Requirements served: " + ", ".join(a.get("requirements", [])), ""]
    out += ["## Pipeline requirements", "", "| ID | Type | Requirement | Briefing lines |", "|---|---|---|---|"]
    for r in spec["requirements"]:
        ln = r.get("source", {}).get("lines", [])
        out.append(f"| {r['id']} | {r['type']} | {r['statement'].replace('|', '/')} | {ln[0]}–{ln[1]} |")
    if spec.get("out_of_scope"):
        out += ["", "## Out of scope", ""] + [f"- {o['requirement']}: {o['reason']}" for o in spec["out_of_scope"]]
    # rules grouped by kind: the label after the requirement/aim id
    fam = {}
    for lab, _, txt in rules:
        key = lab.split(".", 1)[1] if "." in lab else lab
        key = re.sub(r"ref\d+_", "ref_", key)
        meaning = re.sub(r"^[A-Z]+\d*: ", "", txt)
        fam.setdefault(key, [0, meaning])[0] += 1
    out += ["", "## Rules checked", "", "| Rule | Times checked | Meaning |", "|---|---|---|"]
    out += [f"| `{k}` | {n} | {m.replace('|', '/')} |" for k, (n, m) in fam.items()]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aims", required=True)
    ap.add_argument("--briefing", required=True)
    ap.add_argument("--workbook", help="xlsx with a data_dictionary sheet; enables the column checks")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--root", default=".", help="project root that input paths are relative to")
    args = ap.parse_args()
    outdir = args.outdir or os.path.dirname(os.path.abspath(args.aims))
    os.makedirs(outdir, exist_ok=True)

    raw = open(args.aims, "rb").read()
    aims_hash = hashlib.sha256(raw).hexdigest()
    try:
        spec = json.loads(raw)
        for key in ("context", "requirements", "aims"):
            assert key in spec, f"missing top-level key '{key}'"
        for key in ("data_end", "study_start"):
            assert key in spec["context"], f"missing context.{key}"
    except (json.JSONDecodeError, AssertionError, KeyError) as e:
        print(f"MALFORMED aims.json: {e}")
        sys.exit(2)

    briefing_text = open(args.briefing, encoding="utf-8").read()
    dict_pairs, sheets = read_dictionary(args.workbook)
    s, rules, facts = build(spec, briefing_text, dict_pairs, sheets, args.root)

    with open(os.path.join(outdir, "aims.smt2"), "w", encoding="utf-8") as f:
        f.write(f"; Z3 formalisation of {os.path.basename(args.aims)} (sha256 {aims_hash})\n")
        f.write(s.sexpr())
        f.write("(check-sat)\n")
    result = s.check()
    labels = {lab: txt for lab, _, txt in rules}
    report = {"result": "PASS" if result == z3.sat else "FAIL", "z3_version": z3.get_version_string(),
              "aims_sha256": aims_hash, "n_rules": len(rules),
              "n_aims": len(spec["aims"]), "n_requirements": len(spec["requirements"])}
    if result == z3.sat:
        md = render_md(spec, rules, aims_hash, args)
        with open(os.path.join(outdir, "formalized_aim.md"), "w", encoding="utf-8") as f:
            f.write(md)
        print(f"PASS: all {len(rules)} rules hold for {len(spec['aims'])} aims and "
              f"{len(spec['requirements'])} requirements. Wrote formalized_aim.md and aims.smt2.")
    else:
        # Z3's unsat core is one conflicting set of rules. To list every broken rule,
        # take the facts on their own (always satisfiable: they are fixed values)
        # and evaluate each rule in that model.
        core = [str(c) for c in s.unsat_core()]
        fs = z3.Solver()
        fs.add(*facts)
        assert fs.check() == z3.sat
        m = fs.model()
        failed = [lab for lab, expr, _ in rules if z3.is_false(m.eval(expr, model_completion=True))]
        report["unsat_core"] = core
        report["violated_rules"] = [{"rule": f, "meaning": labels.get(f, "")} for f in failed]
        stale = os.path.join(outdir, "formalized_aim.md")
        if os.path.exists(stale):
            os.remove(stale)
        print(f"FAIL: {len(failed)} rule(s) cannot hold with these aims. No formalized_aim.md written.")
        for f in failed:
            print(f"  - {f}: {labels.get(f, '')}")
    with open(os.path.join(outdir, "z3_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    sys.exit(0 if result == z3.sat else 1)


if __name__ == "__main__":
    main()
