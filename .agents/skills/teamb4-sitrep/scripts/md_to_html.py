#!/usr/bin/env python3
"""Convert a report written in simple Markdown into one self-contained HTML file
(figures embedded), ready to print to PDF from a browser.

Usage:
    python md_to_html.py --md report.md --out report.html [--css ../assets/report.css] [--banner "DRAFT"]

Supports: # headings, paragraphs, - and 1. lists, - [ ] / - [x] checkboxes,
| tables |, ![alt](image.png), *italic*, **bold**, `code`, > quotes, --- rules.
Refuses to convert while <!-- WRITE: --> blocks or [MISSING: ...] markers remain
(use --allow-unfinished for a preview).
"""
import argparse
import base64
import html
import mimetypes
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def inline(s, base):
    s = re.sub(r"<!--.*?-->", "", s).strip()
    s = html.escape(s, quote=False)

    def img(m):
        alt, src = m.group(1), m.group(2)
        p = os.path.join(base, src)
        if os.path.exists(p):
            mt = mimetypes.guess_type(p)[0] or "image/png"
            src = f"data:{mt};base64," + base64.b64encode(open(p, "rb").read()).decode()
        return f'<img alt="{html.escape(alt)}" src="{src}">'
    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", img, s)
    s = re.sub(r"\[([^\]]+)\]\((https?://(?:[^()\s]|\([^()\s]*\))+)\)", r'<a href="\2">\1</a>', s)  # an address may hold (brackets)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def convert(md, base):
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        if ln.lstrip().startswith("<") and not ln.lstrip().startswith("<!--"):
            out.append(ln); i += 1; continue
        if ln.startswith("<!--"):
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1; continue
        m = re.match(r"(#{1,4})\s+(.*)", ln)
        if m:
            n = len(m.group(1)); hid = re.sub(r"[^a-z0-9]+", "-", m.group(2).lower()).strip("-")
            out.append(f"<h{n} id='{hid}'>{inline(m.group(2), base)}</h{n}>"); i += 1; continue
        if ln.strip() == "---":
            out.append("<hr>"); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c, base)}</th>" for c in head) + "</tr></thead><tbody>" +
                       "".join("<tr>" + "".join(f"<td>{inline(c, base)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>")
            continue
        if re.match(r"\s*([-*]|\d+\.)\s", ln):
            ordered = bool(re.match(r"\s*\d+\.", ln)); items = []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.)\s", lines[i]):
                items.append(re.sub(r"\s*([-*]|\d+\.)\s+", "", lines[i], count=1)); i += 1
            tag = "ol" if ordered else "ul"
            lis = []
            for it in items:
                cb = re.match(r"\[( |x|X)\]\s*(.*)", it)
                lis.append(f"<li class='cb'>{'☒' if cb.group(1).lower() == 'x' else '☐'} {inline(cb.group(2), base)}</li>" if cb else f"<li>{inline(it, base)}</li>")
            out.append(f"<{tag}>" + "".join(lis) + f"</{tag}>")
            continue
        if ln.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i][1:].strip()); i += 1
            out.append(f"<blockquote>{inline(' '.join(q), base)}</blockquote>"); continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,4}\s|\||\s*([-*]|\d+\.)\s|>|\s*<|---$)", lines[i]):
            para.append(lines[i].strip()); i += 1
        txt = inline(" ".join(para), base)
        out.append(f"<p class='cap'>{txt}</p>" if para and re.match(r"\*(Figure|Table) \d", para[0]) else f"<p>{txt}</p>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--md", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--css", default=os.path.join(HERE, "..", "assets", "report.css"))
    ap.add_argument("--banner", default="Draft for review, generated with AI assistance. Aggregates only; no personal data.")
    ap.add_argument("--allow-unfinished", action="store_true")
    a = ap.parse_args()
    md = open(a.md, encoding="utf-8").read()
    left = re.findall(r"<!-- WRITE:|\[MISSING:", md)
    reviews = len(re.findall(r"<!-- REVIEW:", md))
    if left and not a.allow_unfinished:
        sys.exit(f"{len(left)} WRITE blocks or MISSING markers remain in {a.md}; finish them or pass --allow-unfinished for a preview.")
    title = (re.search(r"^#\s+(.*)", md, re.M) or [None, "Report"])[1]
    body = convert(md, os.path.dirname(os.path.abspath(a.md)))
    css = open(a.css, encoding="utf-8").read() if os.path.exists(a.css) else ""
    doc = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{html.escape(title)}</title><style>{css}</style></head><body>"
           + (f"<div class='banner'>{html.escape(a.banner)}</div>" if a.banner else "") + f"<main>{body}</main></body></html>")
    open(a.out, "w", encoding="utf-8").write(doc)
    print(f"wrote {a.out} ({len(doc) // 1024} KB)" + (f"; {len(left)} unfinished markers" if left else "") + (f"; {reviews} REVIEW notes for the expert (not shown in the HTML)" if reviews else ""))


if __name__ == "__main__":
    main()
