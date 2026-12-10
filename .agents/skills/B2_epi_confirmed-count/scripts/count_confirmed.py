#!/usr/bin/env python3
"""Count confirmed cases in an outbreak spreadsheet (xlsx/xls/csv).

Scans every sheet, finds the header row, identifies tables that can yield a
confirmed-case count (line lists or aggregated count tables), and reports a
count per candidate with full provenance. The agent decides which candidate
answers the question; the script never silently picks one.

Usage:
  python count_confirmed.py FILE [--sheet NAME] [--column COL] [--confirmed-values "a|b"]
                                [--no-dedup] [--json OUT] [--export-dir DIR]

--export-dir writes the de-duplicated confirmed rows of every line-list candidate to
DIR/<sheet>__<column>.csv so a subset (by ward, week, age...) can be counted from them.
"""
import argparse, json, os, re, sys
try:
    import pandas as pd
except ImportError:
    sys.exit('count_confirmed.py needs pandas (plus openpyxl for .xlsx, xlrd for .xls). '
             'Try another Python on this machine that has them, or ask before installing.')

# ---------- vocab ----------
CLASS_COL = re.compile(r'(case[ _]?type|classif|case[ _]?status|case[ _]?def|final[ _]?status|^status$|category|case[ _]?categ)', re.I)
LAB_COL = re.compile(r'(lab|pcr|rdt|test|result|assay|elisa|culture)', re.I)
CONFIRMED_VAL = re.compile(r'confirm|^lab[- ]?conf|^cc$', re.I)
NEG_QUAL = re.compile(r'\b(not|non|un|no|probable|possible|suspect\w*|discard\w*|ruled?\s*out|exclu\w*|pending)\b|^non|^un', re.I)
POS_VAL = re.compile(r'^(pos(itive)?|\+|detected|reactive|yes|1)$', re.I)
ID_COL = re.compile(r'(^id$|_id$|^id_|identifier|case[ _]?(no|num|code)|epid|record|alert[ _]?id|patient[ _]?id)', re.I)
NAME_COL = re.compile(r'(name|patient$|person)', re.I)
CONTACT_SHEET = re.compile(r'(contact|sero|survey|vacc|facilit|popul|mobil|dictionar|codebook|readme|notes?)', re.I)
TOTAL_ROW = re.compile(r'^\s*(grand\s*)?(sub)?total\b|^\s*all\b|^\s*all\s+\w+|^\s*sum\b|^\s*overall\b', re.I)
AGG_CONF_COL = re.compile(r'confirm', re.I)
MAX_BLOCK = 200  # largest group of look-alike rows compared pairwise in the near-duplicate search
CUM_COL = re.compile(r'cum|total|to[ _]?date|running', re.I)
NEW_COL = re.compile(r'new|incid|daily|weekly|^n_|count|cases', re.I)


def norm(v):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return None
    return re.sub(r'\s+', ' ', str(v)).strip() or None


def read_all(path):
    if str(path).lower().endswith(('.csv', '.txt', '.tsv')):
        sep = '\t' if str(path).lower().endswith('.tsv') else None
        return {'(csv)': pd.read_csv(path, header=None, sep=sep, engine='python', dtype=object)}
    return pd.read_excel(path, sheet_name=None, header=None, dtype=object)


def find_header(raw, scan=20):
    """Header = first row (in the top `scan`) whose non-null cells are mostly text and
    cover at least 60% of the widest row."""
    width = raw.notna().sum(axis=1).max() or 0
    for i in range(min(scan, len(raw))):
        row = raw.iloc[i]
        nn = row.dropna()
        if len(nn) == 0 or len(nn) < 0.6 * width:
            continue
        texty = sum(isinstance(v, str) and not re.fullmatch(r'[\d.,\s-]+', v) for v in nn)
        if texty >= 0.8 * len(nn):
            return i
    return 0


def frame(raw):
    h = find_header(raw)
    cols, seen = [], {}
    for j, v in enumerate(raw.iloc[h]):
        name = norm(v) or f'col{j}'
        seen[name] = seen.get(name, 0) + 1
        cols.append(name if seen[name] == 1 else f'{name}.{seen[name]-1}')
    df = raw.iloc[h + 1:].copy()
    df.columns = cols
    df = df.dropna(how='all').dropna(axis=1, how='all')
    return h, df


def value_profile(s, n=12):
    vc = s.map(norm).value_counts(dropna=False)
    return {str(k): int(v) for k, v in vc.head(n).items()}


def confirmed_mask_class(s, explicit=None):
    vals = s.map(norm)
    if explicit:
        allowed = {v.strip().lower() for v in explicit}
        return vals.map(lambda v: isinstance(v, str) and v.lower() in allowed)
    return vals.map(lambda v: isinstance(v, str) and bool(CONFIRMED_VAL.search(v)) and not NEG_QUAL.search(v))


def confirmed_mask_lab(s):
    return s.map(norm).map(lambda v: isinstance(v, str) and bool(POS_VAL.match(v)))


def pick_role(cols, rx, exclude=None):
    return [c for c in cols if rx.search(c) and not (exclude and exclude.search(c))]


def _weak_components(pairs):
    """Number of merges made only by the no-identifier rule (= rows removed by it)."""
    p = {}

    def f(i):
        p.setdefault(i, i)
        while p[i] != i:
            p[i] = p[p[i]]; i = p[i]
        return i
    merges = 0
    for pr in pairs:
        a, b = tuple(pr)
        ra, rb = f(a), f(b)
        if ra != rb:
            p[ra] = rb; merges += 1
    return merges


def dedup(df, idc, namec, ignore=(), extra_conflict=()):
    """Remove duplicate records of the same person.
    1) exact duplicate rows (after whitespace normalisation);
    2) rows agreeing on every shared non-identifier field, whose identifiers do not conflict
       (null-tolerant) and share at least one non-null identifier (id or name)."""
    # the column used to select confirmed rows is constant in meaning; spelling variants
    # ('Confirmed' vs 'CONFIRMED') must not stop two copies of a record matching
    d = df.drop(columns=[c for c in ignore if c in df.columns]).reset_index(drop=True)
    for c in d.columns:
        if d[c].dtype == object:
            d[c] = d[c].map(lambda v: norm(v).casefold() if isinstance(v, str) and norm(v) else (None if isinstance(v, str) else v))
    n0 = len(d)
    d = d.drop_duplicates()
    exact = n0 - len(d)
    idents = [c for c in (idc + namec)]
    if not idents:
        return d, {'exact_duplicates_removed': exact, 'near_duplicates_removed': 0,
                   'note': 'no id/name column found; only exact duplicates removed'}
    # blocking key: demographic/date columns that are mostly filled
    lowfill = {c for c in d.columns if d[c].notna().mean() < 0.8}
    block = [c for c in d.columns if c not in idents and c not in lowfill and
             re.search(r'sex|gender|age|ward|zone|district|region|village|onset|report|notif|test|result|sampl', c, re.I)]
    conflict_cols = idents + [c for c in d.columns if re.search(r'outcome|death|admi|hospital', c, re.I)] + \
        [c for c in extra_conflict if c in d.columns]
    # index labels stay = positions in the caller's (reset) frame, so kept rows can be mapped back
    par = {i: i for i in d.index}
    weak = set()

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    groups = d.groupby(block, dropna=False).groups if block else {None: d.index}
    skipped_blocks, skipped_rows = 0, 0
    for _, ix in groups.items():
        ix = list(ix)
        if len(ix) < 2:
            continue
        if len(ix) > MAX_BLOCK:
            # pairwise comparison would be too slow; reported so the reader knows the
            # near-duplicate search did not cover these rows
            skipped_blocks += 1; skipped_rows += len(ix)
            continue
        for a in range(len(ix)):
            A = d.loc[ix[a]]
            for b in range(a + 1, len(ix)):
                B = d.loc[ix[b]]
                if any(pd.notna(A[k]) and pd.notna(B[k]) and A[k] != B[k] for k in conflict_cols):
                    continue
                if any(pd.notna(A[k]) and A[k] == B[k] for k in idents):
                    par[f(ix[a])] = f(ix[b])
                    continue
                # No shared identifier. If one copy has no identifier at all and every
                # other field agrees (blanks allowed), it is almost surely the same record:
                # two different people matching on every field is rare, and ids/names are
                # exactly the fields that get dropped when a record is re-entered.
                if (all(pd.isna(A[k]) for k in idents) or all(pd.isna(B[k]) for k in idents)) and \
                        not any(pd.notna(A[k]) and pd.notna(B[k]) and A[k] != B[k] for k in d.columns):
                    par[f(ix[a])] = f(ix[b])
                    weak.add(frozenset((ix[a], ix[b])))
    roots = pd.Series({i: f(i) for i in d.index})
    keep = ~roots.duplicated()
    weak_n = _weak_components(weak)
    kept = d[keep.reindex(d.index).values]
    info = {'exact_duplicates_removed': exact,
            'near_duplicates_removed': int((~keep).sum()) - weak_n,
            'no_identifier_duplicates_removed': weak_n,
            'unique_if_no_identifier_rows_kept_separate': int(keep.sum()) + weak_n,
            'blocking_columns': block, 'identifier_columns': idents,
            'blocks_skipped_too_large': skipped_blocks,
            'rows_in_skipped_blocks': skipped_rows}
    info['cross_id_check'] = cross_id_candidates(kept, idc, namec)
    return kept, info


def cross_id_candidates(d, idc, namec):
    """Records still counted separately that look like the same person entered again:
    same name, sex, age and place, but a different id and/or different dates (a re-registration
    usually gets a new id and fresh dates, so the blocking above never compares them).
    Reported for review and as an alternative count; never merged automatically, because
    namesakes with the same age in the same place do exist."""
    if not namec:
        return {'checked': False, 'note': 'no name column, so re-registrations under a new id cannot be looked for'}
    demo = [c for c in d.columns if c not in idc + namec and not re.search(r'date', c, re.I) and
            re.search(r'sex|gender|(^|_)age($|_)|ward|zone|district|region|village', c, re.I)]
    key = namec[:1] + demo
    sub = d.dropna(subset=key)
    groups = [list(ix) for ix in sub.groupby(key, dropna=False).groups.values() if len(ix) > 1]
    extra = sum(len(g) - 1 for g in groups)
    show = idc[:1] + [c for c in d.columns if re.search(r'onset|report|outcome|death', c, re.I)][:4]
    def fmt(v):
        if pd.isna(v):
            return None
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        if isinstance(v, pd.Timestamp):
            return v.date().isoformat()
        return str(v)
    examples = [[{k: fmt(d.loc[i, k]) for k in show} for i in g] for g in groups[:10]]
    return {'checked': True, 'key_columns': key,
            'not_checked_rows_missing_key': int(len(d) - len(sub)),
            'possible_duplicate_groups': len(groups),
            'possible_extra_records': int(extra),
            'unique_if_possible_duplicates_merged': int(len(d) - extra),
            'examples': examples,
            '_rows': [i for g in groups for i in g]}


def analyse_linelist(sheet, h, df, args):
    cols = list(df.columns)
    out = []
    class_cols = [args.column] if args.column else pick_role(cols, CLASS_COL)
    # value-based detection too: any text column whose values contain 'confirm'
    for c in cols:
        if c in class_cols or df[c].dtype != object:
            continue
        sample = df[c].dropna().astype(str).head(5000)
        if len(sample) and sample.str.contains('confirm', case=False).mean() > 0.01 and sample.nunique() <= 30:
            class_cols.append(c)
    lab_cols = [] if args.column else [c for c in pick_role(cols, LAB_COL, re.compile(r'date|time|day', re.I))
                                       if df[c].dropna().astype(str).str.match(POS_VAL).any()]
    idc = pick_role(cols, ID_COL, re.compile(r'date', re.I))
    namec = pick_role(cols, NAME_COL, re.compile(r'hospital|facility|ward|zone|district|named_by|^from$', re.I))
    explicit = args.confirmed_values.split('|') if args.confirmed_values else None
    for kind, cands in (('classification', class_cols), ('lab_result', lab_cols)):
        for c in cands:
            m = confirmed_mask_class(df[c], explicit) if kind == 'classification' else confirmed_mask_lab(df[c])
            sub = df[m]
            if len(sub) == 0:
                continue
            rec = {'sheet': sheet, 'table_type': 'line_list', 'header_row': h + 1, 'basis': kind,
                   'column': c, 'values_counted': sorted({norm(v) for v in df.loc[m, c]}),
                   'value_profile': value_profile(df[c]), 'rows_total': int(len(df)),
                   'confirmed_rows_raw': int(len(sub))}
            if not args.no_dedup:
                ded, info = dedup(sub, idc, namec, ignore=[c])
                cross_rows = info.get('cross_id_check', {}).pop('_rows', [])
                rec['confirmed_unique'] = int(len(ded)); rec['dedup'] = info
                if args.export_dir:
                    os.makedirs(args.export_dir, exist_ok=True)
                    stem = os.path.join(args.export_dir, re.sub(r'[^\w.-]+', '_', f'{sheet}__{c}'))
                    # export the original (un-normalised) rows that survived de-duplication; names are
                    # never written to outputs (personal data): reviewers look them up by id in the source
                    sub.reset_index(drop=True).loc[ded.index].drop(columns=[x for x in namec if x in sub.columns]).to_csv(stem + '.csv', index=False)
                    rec['exported_rows'] = stem + '.csv'
                    if cross_rows:
                        sub.reset_index(drop=True).loc[cross_rows].drop(columns=[x for x in namec if x in sub.columns]).to_csv(stem + '__possible_duplicates.csv', index=False)
                        rec['exported_possible_duplicates'] = stem + '__possible_duplicates.csv'
            else:
                rec['confirmed_unique'] = None
            rec['looks_like_secondary_sheet'] = bool(CONTACT_SHEET.search(sheet))
            if args.export_linelist and args.column and kind == 'classification' and c == args.column:
                rec['full_linelist'] = export_full_linelist(df, c, idc, namec, args.export_linelist)
            out.append(rec)
    return out


def export_full_linelist(df, class_col, idc, namec, path):
    """De-duplicate the whole line list (every classification) with the same rules, so other
    analyses can use one de-duplicated denominator. Two copies are never merged if their
    classification differs. Name columns are dropped from the export (personal data)."""
    ded, info = dedup(df, idc, namec, extra_conflict=[class_col])
    info.get('cross_id_check', {}).pop('_rows', None)
    out = df.reset_index(drop=True).loc[ded.index].drop(columns=[c for c in namec if c in df.columns])
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    if path.lower().endswith('.xlsx'):
        # same sheet name and columns as the source, so R code written for the source workbook reads it unchanged
        for c in out.columns:  # numbers stored as text in an object column would be written as text
            conv = pd.to_numeric(out[c], errors='coerce')
            if out[c].notna().sum() and conv.notna().sum() == out[c].notna().sum() and out[c].map(lambda v: isinstance(v, (int, float))).all():
                out[c] = conv
        out.to_excel(path, sheet_name='linelist', index=False)
    else:
        out.to_csv(path, index=False)
    norm_cls = lambda s: s.map(norm)
    return {'path': path, 'rows_raw': int(len(df)), 'records_deduplicated': int(len(ded)),
            'name_columns_dropped': [c for c in namec if c in df.columns],
            'by_class_raw': {str(k): int(v) for k, v in norm_cls(df[class_col]).value_counts(dropna=False).items()},
            'by_class_deduplicated': {str(k): int(v) for k, v in norm_cls(out[class_col]).value_counts(dropna=False).items()},
            'dedup': info}


def write_summary_csv(rec, path, official=None):
    """One tidy CSV of the headline count and every number behind it (B2 output convention)."""
    import csv
    d, x = rec['dedup'], rec['dedup'].get('cross_id_check', {})
    rows = [
        ('line_list_rows', '', rec['rows_total'], f"sheet {rec['sheet']}"),
        ('confirmed_rows_raw', '', rec['confirmed_rows_raw'], f"{rec['column']} in {rec['values_counted']}"),
        ('exact_duplicates_removed', '', d['exact_duplicates_removed'], ''),
        ('near_duplicates_removed', '', d['near_duplicates_removed'], 'share an id or name; no conflicting id, name, outcome or hospital'),
        ('no_identifier_duplicates_removed', '', d['no_identifier_duplicates_removed'], 'no id or name; every other field agrees'),
        ('confirmed_unique', '', rec['confirmed_unique'], 'headline: distinct confirmed people'),
        ('unique_if_no_identifier_rows_kept_separate', '', d['unique_if_no_identifier_rows_kept_separate'], 'alternative count'),
        ('possible_reregistrations_new_id', '', x.get('possible_extra_records', ''), 'same name, sex, age and place; not merged'),
        ('unique_if_possible_reregistrations_merged', '', x.get('unique_if_possible_duplicates_merged', ''), 'alternative count'),
        ('rows_not_checked_for_reregistration', '', x.get('not_checked_rows_missing_key', ''), 'missing name, sex, age or place'),
        ('blocks_skipped_too_large', '', d.get('blocks_skipped_too_large', 0), f"rows in them: {d.get('rows_in_skipped_blocks', 0)}"),
    ]
    if official is not None:
        rows += [('official_confirmed', '', official, 'given by the user or the documentation'),
                 ('difference_from_official', '', rec['confirmed_unique'] - official, 'confirmed_unique minus official')]
    fl = rec.get('full_linelist')
    if fl:
        rows.append(('linelist_records_deduplicated', '', fl['records_deduplicated'], f"of {fl['rows_raw']} rows; export {fl['path']}"))
        for k in sorted(set(fl['by_class_raw']) | set(fl['by_class_deduplicated'])):
            rows.append(('class_rows_raw', k, fl['by_class_raw'].get(k, 0), ''))
            rows.append(('class_records_deduplicated', k, fl['by_class_deduplicated'].get(k, 0), ''))
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['measure', 'stratum', 'value', 'notes'])
        w.writerows(rows)


def analyse_aggregate(sheet, h, df):
    cols = list(df.columns)
    conf = pick_role(cols, AGG_CONF_COL)
    out = []
    if not conf:
        return out
    text_cols = [c for c in cols if df[c].dtype == object]
    is_total = df[text_cols].apply(lambda r: any(isinstance(v, str) and TOTAL_ROW.search(v) for v in r), axis=1) if text_cols else pd.Series(False, index=df.index)
    for c in conf:
        num = pd.to_numeric(df[c], errors='coerce')
        if num.notna().mean() < 0.5:
            continue
        cumulative = bool(CUM_COL.search(c)) and not re.search(r'new|incid', c, re.I)
        rec = {'sheet': sheet, 'table_type': 'aggregated', 'header_row': h + 1, 'column': c,
               'column_kind': 'cumulative' if cumulative else 'incident',
               'total_or_subtotal_rows_excluded': int(is_total.sum()),
               'sum_all_rows': float(num.sum()), 'sum_excluding_total_rows': float(num[~is_total].sum())}
        if cumulative:
            # latest value per unit: need a date-ish column and a unit column
            datec = [x for x in cols if re.search(r'date|week|period|epi', x, re.I)]
            unitc = [x for x in text_cols if x not in datec and re.search(r'ward|zone|district|region|area|unit|site', x, re.I)]
            if datec and unitc:
                d = df[~is_total].assign(_n=num)
                last = d.sort_values(datec[0]).groupby(unitc[-1])['_n'].last()
                rec['sum_of_latest_per_unit'] = float(last.sum()); rec['unit_column'] = unitc[-1]
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file'); ap.add_argument('--sheet'); ap.add_argument('--column')
    ap.add_argument('--confirmed-values'); ap.add_argument('--no-dedup', action='store_true')
    ap.add_argument('--json'); ap.add_argument('--export-dir')
    ap.add_argument('--export-linelist', help='write the whole line list de-duplicated (all classifications, names '
                    'removed) to this .xlsx (sheet "linelist") or .csv; needs --sheet and --column')
    ap.add_argument('--summary-csv', help='write the headline count and its components as a CSV; needs --sheet and --column')
    ap.add_argument('--official-confirmed', type=int, help='official confirmed total to compare against, if one exists')
    args = ap.parse_args()
    if (args.export_linelist or args.summary_csv) and not (args.sheet and args.column):
        sys.exit('--export-linelist and --summary-csv need --sheet and --column: choose the candidate first (step 2).')
    sheets = read_all(args.file)
    report = {'file': args.file, 'sheets': {}, 'candidates': []}
    for name, raw in sheets.items():
        if args.sheet and name != args.sheet:
            continue
        if raw.dropna(how='all').empty:
            continue
        h, df = frame(raw)
        report['sheets'][name] = {'header_row': h + 1, 'n_rows': int(len(df)), 'columns': list(df.columns)[:40]}
        # small key/value sheets (e.g. a summary) are reported verbatim, never counted
        if df.shape[1] <= 3 and len(df) <= 40:
            report['sheets'][name]['preview'] = raw.dropna(how='all').head(15).astype(str).values.tolist()
            continue
        report['candidates'] += analyse_linelist(name, h, df, args)
        report['candidates'] += analyse_aggregate(name, h, df)
    if args.summary_csv:
        chosen = [c for c in report['candidates'] if c.get('table_type') == 'line_list' and c.get('confirmed_unique') is not None]
        if not chosen:
            sys.exit(f'no de-duplicated line-list candidate for --sheet {args.sheet} --column {args.column}')
        write_summary_csv(chosen[0], args.summary_csv, args.official_confirmed)
        report['summary_csv'] = args.summary_csv
    txt = json.dumps(report, indent=2, default=str)
    if args.json:
        if os.path.dirname(args.json):
            os.makedirs(os.path.dirname(args.json), exist_ok=True)
        with open(args.json, 'w') as fh:
            fh.write(txt)
    print(txt)


if __name__ == '__main__':
    main()
