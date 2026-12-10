#!/usr/bin/env python3
"""Lightweight .xlsx reader preserving cell storage types and date format classes.

Uses openpyxl when installed, and falls back to Python's standard library
(zipfile + xml.etree.ElementTree) so date reconnaissance and flagging work
without extra packages. Works on any .xlsx workbook with or without a
data_dictionary sheet.
"""
import datetime as dt
import hashlib
import os
import re
import xml.etree.ElementTree as ET
import zipfile

EXCEL_EPOCH = dt.date(1899, 12, 30)
BUILTIN_DATE_NUMFMTS = {14, 15, 16, 17, 18, 19, 20, 21, 22, 45, 46, 47}
COL_REF_RE = re.compile(r"^([A-Z]+)")

ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?$")
YMD_SEP_RE = re.compile(r"^(\d{4})[/\.](\d{1,2})[/\.](\d{1,2})(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$")
DMY_MDY_RE = re.compile(r"^(\d{1,2})[/\-\.](\d{1,2})[/\-\.](\d{4})(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$")
TEXT_MONTH_FORMATS = (
    "%d-%b-%Y", "%d %b %Y", "%d-%B-%Y", "%d %B %Y",
    "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y",
    "%Y-%b-%d", "%Y %b %d",
)
DEFAULT_PLACEHOLDERS = ("na", "n/a", "nan", "null", "none", "unknown", "unk", "missing", "-", "--", "?")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _col_to_index(col_letters):
    idx = 0
    for ch in col_letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _serial_to_date(serial):
    try:
        val = float(serial)
    except (TypeError, ValueError):
        return None
    if val < 1 or val > 2958465:  # 1900-01-01 to 9999-12-31
        return None
    return EXCEL_EPOCH + dt.timedelta(days=int(val))


def _is_date_format_code(code):
    if not code:
        return False
    cleaned = re.sub(r'"[^"]*"', "", code)
    cleaned = re.sub(r"\[[^\]]*\]", "", cleaned)
    cleaned = re.sub(r"\\.", "", cleaned)
    low = cleaned.lower()
    return ("y" in low and "d" in low) or ("m" in low and "d" in low) or ("y" in low and "m" in low)


def parse_date_cell(value, storage_kind, placeholders=None):
    """Parse a cell into (iso_date_or_None, status, raw_repr).

    status is one of:
      - 'blank': empty cell or whitespace only
      - 'placeholder': matches a configured placeholder token
      - 'excel_date': native Excel date/datetime cell
      - 'text_iso': valid ISO YYYY-MM-DD (or ISO timestamp) stored as text
      - 'text_non_iso': unambiguous non-ISO date string (e.g. YYYY/MM/DD, 15-Apr-2025,
                        or 25/04/2025 where day > 12); parsed to ISO but flagged as non-ISO
      - 'ambiguous_format': numeric DD/MM/YYYY vs MM/DD/YYYY where both parts <= 12
                            (never guessed silently; iso_date is None)
      - 'unparseable': non-blank value that is not a valid calendar date
    """
    ph = {str(p).strip().lower() for p in (placeholders if placeholders is not None else DEFAULT_PLACEHOLDERS)}
    if value is None or storage_kind == "empty":
        return None, "blank", ""
    if isinstance(value, dt.datetime):
        d = value.date()
        return d.isoformat(), "excel_date", d.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat(), "excel_date", value.isoformat()

    raw = str(value)
    stripped = raw.strip()
    if not stripped:
        return None, "blank", raw
    if stripped.lower() in ph:
        return None, "placeholder", raw

    # 1. Strict ISO YYYY-MM-DD
    m = ISO_DATE_RE.match(stripped)
    if m:
        try:
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            return d.isoformat(), "text_iso", raw
        except ValueError:
            return None, "unparseable", raw

    # 2. Native Excel serial flagged by style
    if storage_kind == "excel_date":
        d = _serial_to_date(stripped)
        if d is not None:
            return d.isoformat(), "excel_date", d.isoformat()

    # 3. Unambiguous YYYY/MM/DD or YYYY.MM.DD
    m = YMD_SEP_RE.match(stripped)
    if m:
        try:
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            return d.isoformat(), "text_non_iso", raw
        except ValueError:
            return None, "unparseable", raw

    # 4. DD/MM/YYYY or MM/DD/YYYY (never guess when both parts <= 12)
    m = DMY_MDY_RE.match(stripped)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a > 12 and 1 <= b <= 12:
            try:
                return dt.date(y, b, a).isoformat(), "text_non_iso", raw
            except ValueError:
                return None, "unparseable", raw
        if b > 12 and 1 <= a <= 12:
            try:
                return dt.date(y, a, b).isoformat(), "text_non_iso", raw
            except ValueError:
                return None, "unparseable", raw
        if 1 <= a <= 12 and 1 <= b <= 12:
            if a == b:
                try:
                    return dt.date(y, a, b).isoformat(), "text_non_iso", raw
                except ValueError:
                    return None, "unparseable", raw
            return None, "ambiguous_format", raw
        return None, "unparseable", raw

    # 5. Text month formats (e.g. 15-Apr-2025, Apr 15, 2025)
    for fmt in TEXT_MONTH_FORMATS:
        try:
            d = dt.datetime.strptime(stripped, fmt).date()
            return d.isoformat(), "text_non_iso", raw
        except ValueError:
            pass

    return None, "unparseable", raw


def _read_workbook_openpyxl(path, sheets=None):
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    target_sheets = sheets if sheets is not None else wb.sheetnames
    result = {}
    for name in target_sheets:
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        rows_iter = ws.iter_rows(values_only=False)
        try:
            hdr_cells = next(rows_iter)
        except StopIteration:
            result[name] = {"headers": [], "rows": []}
            continue
        headers = [str(c.value).strip() if c.value is not None else "" for c in hdr_cells]
        n_cols = len(headers)
        rows = []
        for excel_row, cell_row in enumerate(rows_iter, start=2):
            vals = []
            kinds = []
            all_empty = True
            for i in range(n_cols):
                if i < len(cell_row):
                    c = cell_row[i]
                    v = c.value
                    if v is not None and str(v).strip() != "":
                        all_empty = False
                    if v is None:
                        vals.append(None)
                        kinds.append("empty")
                    elif isinstance(v, (dt.datetime, dt.date)):
                        vals.append(v.date() if isinstance(v, dt.datetime) else v)
                        kinds.append("excel_date")
                    elif isinstance(v, bool):
                        vals.append(v)
                        kinds.append("bool")
                    elif isinstance(v, (int, float)):
                        if getattr(c, "is_date", False):
                            d = _serial_to_date(v)
                            vals.append(d if d is not None else v)
                            kinds.append("excel_date" if d is not None else "number")
                        else:
                            vals.append(v)
                            kinds.append("number")
                    else:
                        vals.append(str(v))
                        kinds.append("text")
                else:
                    vals.append(None)
                    kinds.append("empty")
            if not all_empty:
                rows.append((excel_row, vals, kinds))
        result[name] = {"headers": headers, "rows": rows}
    wb.close()
    return result


def _read_workbook_stdlib(path, sheets=None):
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ns_pkg = "http://schemas.openxmlformats.org/package/2006/relationships"

    with zipfile.ZipFile(path, "r") as zf:
        wb_xml = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_xml = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {}
        for rel in rels_xml.findall(f"{{{ns_pkg}}}Relationship"):
            rel_map[rel.attrib["Id"]] = rel.attrib["Target"]

        sheet_targets = []
        for sh in wb_xml.findall(f".//{{{ns_main}}}sheet"):
            name = sh.attrib["name"]
            rid = sh.attrib.get(f"{{{ns_rel}}}id")
            target = rel_map.get(rid, "")
            if target.startswith("/"):
                target = target.lstrip("/")
            elif not target.startswith("xl/"):
                target = "xl/" + target
            sheet_targets.append((name, target))

        shared_strings = []
        if "xl/sharedStrings.xml" in zf.namelist():
            with zf.open("xl/sharedStrings.xml") as ss_fh:
                for event, elem in ET.iterparse(ss_fh, events=("end",)):
                    if elem.tag == f"{{{ns_main}}}si":
                        parts = [t.text or "" for t in elem.iter(f"{{{ns_main}}}t")]
                        shared_strings.append("".join(parts))
                        elem.clear()

        date_style_indices = set()
        if "xl/styles.xml" in zf.namelist():
            st_xml = ET.fromstring(zf.read("xl/styles.xml"))
            custom_fmts = {}
            for nf in st_xml.findall(f".//{{{ns_main}}}numFmts/{{{ns_main}}}numFmt"):
                try:
                    custom_fmts[int(nf.attrib["numFmtId"])] = nf.attrib.get("formatCode", "")
                except (KeyError, ValueError):
                    pass
            xfs = st_xml.findall(f".//{{{ns_main}}}cellXfs/{{{ns_main}}}xf")
            for idx, xf in enumerate(xfs):
                nfid = int(xf.attrib.get("numFmtId", "0"))
                if nfid in BUILTIN_DATE_NUMFMTS or _is_date_format_code(custom_fmts.get(nfid, "")):
                    date_style_indices.add(idx)

        target_set = set(sheets) if sheets is not None else None
        result = {}
        row_tag = f"{{{ns_main}}}row"
        c_tag = f"{{{ns_main}}}c"
        v_tag = f"{{{ns_main}}}v"
        is_tag = f"{{{ns_main}}}is"
        t_tag = f"{{{ns_main}}}t"

        for name, target in sheet_targets:
            if target_set is not None and name not in target_set:
                continue
            if target not in zf.namelist():
                continue
            headers = None
            n_cols = 0
            rows = []
            with zf.open(target) as sh_fh:
                for event, elem in ET.iterparse(sh_fh, events=("end",)):
                    if elem.tag != row_tag:
                        continue
                    r_num = int(elem.attrib.get("r", "0"))
                    row_vals = {}
                    row_kinds = {}
                    for c_el in elem.findall(c_tag):
                        ref = c_el.attrib.get("r", "")
                        m = COL_REF_RE.match(ref)
                        if not m:
                            continue
                        col_i = _col_to_index(m.group(1))
                        ctype = c_el.attrib.get("t", "")
                        style_i = int(c_el.attrib.get("s", "-1"))
                        if ctype == "s":
                            v_el = c_el.find(v_tag)
                            if v_el is not None and v_el.text is not None:
                                s_idx = int(v_el.text)
                                row_vals[col_i] = shared_strings[s_idx] if s_idx < len(shared_strings) else ""
                                row_kinds[col_i] = "text"
                        elif ctype == "inlineStr":
                            is_el = c_el.find(is_tag)
                            if is_el is not None:
                                row_vals[col_i] = "".join(t.text or "" for t in is_el.iter(t_tag))
                                row_kinds[col_i] = "text"
                        elif ctype == "b":
                            v_el = c_el.find(v_tag)
                            if v_el is not None and v_el.text is not None:
                                row_vals[col_i] = v_el.text == "1"
                                row_kinds[col_i] = "bool"
                        elif ctype == "str":
                            v_el = c_el.find(v_tag)
                            if v_el is not None and v_el.text is not None:
                                row_vals[col_i] = v_el.text
                                row_kinds[col_i] = "text"
                        else:
                            v_el = c_el.find(v_tag)
                            if v_el is not None and v_el.text is not None:
                                raw_num = v_el.text
                                if style_i in date_style_indices:
                                    d = _serial_to_date(raw_num)
                                    if d is not None:
                                        row_vals[col_i] = d
                                        row_kinds[col_i] = "excel_date"
                                    else:
                                        row_vals[col_i] = raw_num
                                        row_kinds[col_i] = "number"
                                else:
                                    try:
                                        f = float(raw_num)
                                        row_vals[col_i] = int(f) if f.is_integer() else f
                                    except ValueError:
                                        row_vals[col_i] = raw_num
                                    row_kinds[col_i] = "number"
                    if headers is None and r_num == 1:
                        n_cols = (max(row_vals.keys()) + 1) if row_vals else 0
                        headers = [str(row_vals.get(i, "")).strip() for i in range(n_cols)]
                    elif headers is not None:
                        vals = [row_vals.get(i, None) for i in range(n_cols)]
                        kinds = [row_kinds.get(i, "empty") for i in range(n_cols)]
                        if any(v is not None and str(v).strip() != "" for v in vals):
                            rows.append((r_num, vals, kinds))
                    elem.clear()
            result[name] = {"headers": headers or [], "rows": rows}
    return result


def read_workbook(path, sheets=None):
    """Read workbook sheets as {sheet: {'headers': [...], 'rows': [(excel_row, vals, kinds), ...]}}."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Workbook not found: {path}")
    try:
        import openpyxl  # noqa: F401
        return _read_workbook_openpyxl(path, sheets=sheets)
    except ImportError:
        return _read_workbook_stdlib(path, sheets=sheets)


def read_data_dictionary(path):
    """Return list of (sheet, column, description).

    Reads the 'data_dictionary' sheet if present; otherwise inspects every sheet's
    header row directly so the skill works on any workbook structure.
    """
    wb_all = read_workbook(path)
    dd = wb_all.get("data_dictionary")
    if dd and dd["rows"]:
        out = []
        for _, vals, _ in dd["rows"]:
            sh = str(vals[0]).strip() if len(vals) > 0 and vals[0] is not None else ""
            col = str(vals[1]).strip() if len(vals) > 1 and vals[1] is not None else ""
            desc = str(vals[2]).strip() if len(vals) > 2 and vals[2] is not None else ""
            if sh and col:
                out.append((sh, col, desc))
        if out:
            return out

    # Fallback: derive schema directly from sheet headers
    out = []
    for sh, sdata in wb_all.items():
        if sh.lower() in ("data_dictionary", "dictionary", "readme", "notes", "metadata"):
            continue
        for col in sdata["headers"]:
            if col:
                out.append((sh, col, ""))
    return out
