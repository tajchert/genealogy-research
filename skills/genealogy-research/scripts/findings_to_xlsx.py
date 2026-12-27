#!/usr/bin/env python3
"""Build the findings workbook from findings.json.

Sheets: Summary, People, Facts (one row per fact, with confidence), Records, Research log, To-do,
Assumptions & hypotheses, Sources. Living people: name, birth year and line only.
Uses openpyxl if available (pip install openpyxl --break-system-packages); otherwise writes one CSV
per sheet next to the output path.

Usage: python3 findings_to_xlsx.py findings.json -o workbook.xlsx
"""
import argparse
import csv
import json
import os
import re
import sys


def year_of(d):
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", str(d or ""))
    return m.group(1) if m else ""


def src_text(srcs, sources):
    out = []
    for s in srcs or []:
        s = {"id": s} if isinstance(s, str) else s
        t = sources.get(s["id"], {}).get("title", s["id"])
        out.append(t + (f" — {s['page']}" if s.get("page") else ""))
    return "; ".join(out)


def first_event(p, types):
    for e in p.get("events", []):
        if str(e.get("type", "")).upper() in types:
            return e
    return {}


def build(data):
    people = {p["id"]: p for p in data.get("people", [])}
    sources = {s["id"]: s for s in data.get("sources", [])}
    name = lambda pid: (lambda p: f"{p.get('given', '')} {p.get('surname', '')}".strip())(people.get(pid, {})) or (pid or "")
    parents, spouses = {}, {}
    for f in data.get("families", []):
        for c in f.get("children", []):
            parents[c] = (f.get("husband"), f.get("wife"))
        h, w = f.get("husband"), f.get("wife")
        if h and w:
            spouses.setdefault(h, []).append(w)
            spouses.setdefault(w, []).append(h)

    sheets = {}
    meta = data.get("meta", {})
    sheets["Summary"] = [["Field", "Value"],
                         ["Root / focus", f"{meta.get('root', '')} — {meta.get('focus', '')}"],
                         ["People", len(people)], ["Families", len(data.get("families", []))],
                         ["Records read", len(data.get("records", []))],
                         ["Searches logged", len(data.get("log", []))],
                         ["Open to-dos", sum(1 for t in data.get("todo", []) if t.get("status", "open") == "open")],
                         ["Privacy", meta.get("privacy", "family: living = name + birth year")]]
    for s in meta.get("sessions", []):
        sheets["Summary"].append([f"Session {s.get('date', '')}", s.get("summary", "")])

    rows = [["ID", "Tree ID", "Given", "Surname", "Sex", "Line", "Born", "Birth place", "Died", "Death place",
             "Father", "Mother", "Spouse(s)", "Living", "Notes"]]
    for pid, p in people.items():
        b, d = first_event(p, {"BIRT", "CHR", "BAPM"}), first_event(p, {"DEAT", "BURI"})
        fa, mo = parents.get(pid, (None, None))
        living = bool(p.get("living"))
        rows.append([pid, p.get("existing_gedcom_id", ""), p.get("given", ""), p.get("surname", ""), p.get("sex", ""),
                     p.get("line", ""), year_of(b.get("date")) if living else b.get("date", ""),
                     "" if living else b.get("place", ""), "" if living else d.get("date", ""),
                     "" if living else d.get("place", ""), name(fa) if fa else "", name(mo) if mo else "",
                     ", ".join(name(s) for s in spouses.get(pid, [])), "yes" if living else "",
                     "" if living else " | ".join(p.get("notes", []))])
    sheets["People"] = rows

    rows = [["Person", "ID", "Fact", "Value", "Date", "Place", "Confidence", "Sources", "Note"]]
    for pid, p in people.items():
        if p.get("living"):
            continue
        for e in p.get("events", []):
            rows.append([name(pid), pid, e.get("type", ""), e.get("value", ""), e.get("date", ""), e.get("place", ""),
                         e.get("confidence", p.get("confidence", "")), src_text(e.get("sources"), sources), e.get("note", "")])
    for f in data.get("families", []):
        for e in f.get("events", []):
            rows.append([f"{name(f.get('husband'))} × {name(f.get('wife'))}", f["id"], e.get("type", ""), e.get("value", ""),
                         e.get("date", ""), e.get("place", ""), e.get("confidence", f.get("confidence", "")),
                         src_text(e.get("sources"), sources), e.get("note", "")])
    sheets["Facts"] = rows

    rows = [["ID", "Type", "Date", "Place", "Act", "Scan", "Source", "Citation", "URL", "People (roles)", "Read by",
             "Summary", "Transcription"]]
    for r in data.get("records", []):
        src = r.get("source")
        src = src if isinstance(src, dict) else {"id": src}  # "S1" or {"id": "S1", "page": "act 57"}, as on events
        s = sources.get(src.get("id"), {})
        ppl = "; ".join(f"{name(x['person']) if x.get('person') else x.get('name', '')} ({x.get('role', '')}"
                        f"{', ' + str(x['age']) if x.get('age') else ''})" for x in r.get("people", []))
        rows.append([r.get("id", ""), r.get("type", ""), r.get("date", ""), r.get("place", ""), r.get("act", ""),
                     r.get("scan") or src.get("page", ""), s.get("title", src.get("id") or ""), s.get("citation", ""),
                     r.get("url") or s.get("url", ""), ppl, r.get("read_by", ""), r.get("summary", ""),
                     r.get("transcription", "")])
    sheets["Records"] = rows

    rows = [["Date", "Person", "Question", "Source", "Parameters", "Result", "Coverage checked", "By", "Next step"]]
    for l in data.get("log", []):
        rows.append([l.get("date", ""), name(l.get("person")) if l.get("person") in people else l.get("person", ""),
                     l.get("question", ""), l.get("source", ""), l.get("params", ""), l.get("result", ""),
                     {True: "yes", False: "no"}.get(l.get("coverage_checked"), ""), l.get("by", ""), l.get("next", "")])
    sheets["Research log"] = rows

    rows = [["Rank", "Question", "Where", "Site", "Needs", "Direct line", "Status"]]
    for t in sorted(data.get("todo", []), key=lambda t: t.get("rank", 999)):
        rows.append([t.get("rank", ""), t.get("question", ""), t.get("where", ""), t.get("site", ""), t.get("needs", ""),
                     "yes" if t.get("direct_line") else "", t.get("status", "open")])
    sheets["To-do"] = rows

    rows = [["Kind", "Statement", "Evidence / status", "Confidence", "Would refute / settle with"]]
    for a in data.get("assumptions", []):
        rows.append(["assumption", a.get("text", ""), a.get("evidence", ""), a.get("confidence", ""), a.get("would_refute", "")])
    for h in data.get("hypotheses", []):
        rows.append(["hypothesis", h.get("text", ""), h.get("status", ""), "", h.get("settle_with", "")])
    sheets["Assumptions"] = rows

    rows = [["ID", "Title", "Repository", "Citation", "URL"]]
    for s in data.get("sources", []):
        rows.append([s["id"], s.get("title", ""), s.get("repository", ""), s.get("citation", ""), s.get("url", "")])
    sheets["Sources"] = rows
    return sheets


def write_xlsx(sheets, out):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows in sheets.items():
        ws = wb.create_sheet(title[:31])
        for r in rows:
            ws.append([("" if v is None else v) for v in r])
        for c in ws[1]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="EEEEEE")
        ws.freeze_panes = "A2"
        for col in ws.columns:
            width = min(60, max(10, max(len(str(c.value or "")) for c in col[:200]) + 2))
            ws.column_dimensions[col[0].column_letter].width = width
            for c in col[1:]:
                c.alignment = Alignment(wrap_text=width >= 60, vertical="top")
        for c in ws[1]:
            if str(c.value).lower() in ("url",):
                for cell in ws[c.column_letter][1:]:
                    if str(cell.value or "").startswith("http"):
                        cell.hyperlink = cell.value
                        cell.font = Font(color="1F56C4", underline="single")
    wb.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_file")
    ap.add_argument("-o", "--output", default="findings_workbook.xlsx")
    a = ap.parse_args(argv)
    sheets = build(json.load(open(a.json_file, encoding="utf-8")))
    try:
        write_xlsx(sheets, a.output)
        print(f"Wrote {a.output}: " + ", ".join(f"{k} ({len(v) - 1})" for k, v in sheets.items()))
    except ImportError:
        base = os.path.splitext(a.output)[0]
        for k, v in sheets.items():
            with open(f"{base} - {k}.csv", "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows(v)
        print(f"openpyxl missing: wrote CSVs '{base} - <sheet>.csv'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
