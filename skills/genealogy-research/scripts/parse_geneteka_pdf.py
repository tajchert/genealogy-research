#!/usr/bin/env python3
"""Parse Geneteka result pages the user printed to PDF (or copied as text) into rows.

For each file it recovers: the query (from the footer URL if present: surname, given name, region,
record type, years), the hit count ("Pozycje od X do Y z N" / "Showing X to Y of N"), and every data
row. Rows are split on runs of 2+ spaces from `pdftotext -layout`; columns differ by record type, so
each row is kept both as a list of cells and as raw text. Check odd rows against the PDF by eye.

Usage:
  python3 parse_geneteka_pdf.py results/*.pdf [--json rows.json] [--tsv rows.tsv]
  python3 parse_geneteka_pdf.py pasted.txt
Requires pdftotext (poppler-utils) for PDFs.
"""
import argparse
import json
import re
import subprocess
import sys
from urllib.parse import parse_qs, urlparse

TYPE = {"B": "births", "S": "marriages", "D": "deaths"}
COUNT_RE = re.compile(r"(?:Pozycj\w*|Showing)\s+(?:od\s+)?(\d+)\s+(?:do|to)\s+(\d+)\s+(?:z|of)\s+([\d\s.,]+)", re.I)
ROW_RE = re.compile(r"^\s*(1[5-9]\d\d|20[0-2]\d)\s{1,}(\S+)\s{2,}(.+)$", re.M)
PAGES_RE = re.compile(r"(?:Strona|Page)\s+(\d+)\s*(?:z|of|/)\s*(\d+)", re.I)


def text_of(path):
    if not path.lower().endswith(".pdf"):
        return open(path, encoding="utf-8", errors="replace").read()
    t = ""
    try:
        t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    if not ROW_RE.search(t or "") or not t.strip():      # fallback: pdfplumber keeps columns apart differently
        try:
            import pdfplumber
            with pdfplumber.open(path) as pdf:
                t2 = "\n".join((pg.extract_text(layout=True) or "") for pg in pdf.pages)
            if ROW_RE.search(t2) or not t.strip():
                t = t2
        except ImportError:
            if not t:
                sys.exit("neither pdftotext (poppler-utils) nor pdfplumber available — use the Read tool on the PDF")
    return t


def parse(path):
    t = text_of(path)
    q = {}
    for m in re.finditer(r"https?://geneteka\.genealodzy\.pl/\S+", t.replace("\n", "")):
        qs = parse_qs(urlparse(m.group(0)).query)
        if "search_lastname" in qs or "bdm" in qs:
            q = {k: v[0] for k, v in qs.items()}
            # newlines were removed to rejoin a wrapped URL, so the next line's text may be glued on
            for k, pat in (("from_date", r"\d{4}"), ("to_date", r"\d{4}"), ("w", r"\d\d[a-z]{2}"), ("bdm", r"[BSD]")):
                mm = re.match(pat, q.get(k, ""))
                q[k] = mm.group(0) if mm else ""
            break
    count = None
    m = COUNT_RE.search(t)
    if m:
        count = int(re.sub(r"\D", "", m.group(3)) or 0)
    rows_hint = None
    if re.search(r"Brak danych|No data available|Nie znaleziono", t, re.I) and count is None:
        count = 0
    rows = []
    for line in t.splitlines():
        m = ROW_RE.match(line)
        if not m:
            continue
        cells = [c.strip() for c in re.split(r"\s{2,}", line.strip()) if c.strip()]
        if cells and re.fullmatch(r"\d{4}\s+\S+", cells[0]):   # year and act merged by narrow PDF spacing
            cells = cells[0].split(None, 1) + cells[1:]
        rows.append({"year": int(m.group(1)), "act": m.group(2), "cells": cells, "raw": line.strip()})
    return {
        "file": path,
        "query": {"surname": q.get("search_lastname", ""), "given": q.get("search_name", ""),
                  "surname2": q.get("search_lastname2", ""), "given2": q.get("search_name2", ""),
                  "region": q.get("w", ""), "type": TYPE.get(q.get("bdm", ""), q.get("bdm", "")),
                  "from": q.get("from_date", ""), "to": q.get("to_date", ""), "exact": q.get("exac") == "1"},
        "count": count, "rows": rows,
        "pages": (lambda m: f"{m[-1][0]}/{m[-1][1]}" if m else "")(PAGES_RE.findall(t)),
        "warning": (("hit count says %d but %d rows parsed — " % (count, len(rows))) +
                    ("probably only the first result page was printed: ask for the other pages or for "
                     "the largest 'Pokaż … pozycji' value before printing" if count > len(rows) else "check wrapped rows in the PDF"))
                   if count is not None and count != len(rows) else "",
    }


KEYS = [("search_lastname", "surname"), ("search_name", "given"), ("search_lastname2", "surname2"),
        ("search_name2", "given2"), ("w", "region"), ("bdm", "type"), ("from_date", "from"), ("to_date", "to")]


def reconcile(results, links_path):
    """Match PDFs to the numbered links: by the query in the PDF footer URL, else by a number in the file name."""
    links = []
    for line in open(links_path, encoding="utf-8"):
        m = re.match(r"\|\s*(\d+)\s*\|(.*?)\|.*\((https?://geneteka[^)]+)\)", line)
        if m:
            qs = {k: v[0] for k, v in parse_qs(urlparse(m.group(3)).query).items()}
            links.append((int(m.group(1)), m.group(2).strip(), {b: qs.get(k, "") for k, b in KEYS}))
    used = set()
    print(f"\n## Reconciliation with {links_path}")
    for no, label, q in links:
        hit = None
        for r in results:
            rq = dict(r["query"])
            rq["type"] = {v: k for k, v in TYPE.items()}.get(rq["type"], rq["type"])
            same = all(str(rq.get(k, "")).lower() == str(v).lower() for k, v in q.items() if k != "given2") if rq["surname"] else False
            byname = re.search(r"(?<!\d)0*%d(?!\d)" % no, r["file"].rsplit("/", 1)[-1])
            if r["file"] not in used and (same or (not rq["surname"] and byname)):
                hit = r
                break
        if hit:
            used.add(hit["file"])
            print(f"- #{no:02d} {label}: {hit['file']} → {hit['count'] if hit['count'] is not None else '?'} hits, "
                  f"{len(hit['rows'])} rows{' — ' + hit['warning'] if hit['warning'] else ''}")
        else:
            print(f"- #{no:02d} {label}: NO PDF → zero hits if the user said 'no PDF = no result'; log it as a negative")
    for r in results:
        if r["file"] not in used:
            print(f"- unmatched PDF {r['file']} (query {r['query']}) — match it by hand")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--json")
    ap.add_argument("--tsv")
    ap.add_argument("--links", help="the link table you sent (markdown from geneteka_url.py --batch/--markdown): "
                                    "reconcile every numbered link with a PDF; links without a PDF are listed as "
                                    "'no PDF' (ask/record: zero hits if the user said so)")
    a = ap.parse_args(argv)
    results = [parse(f) for f in a.files]
    if a.links:
        reconcile(results, a.links)
    for r in results:
        q = r["query"]
        print(f"## {r['file']}: {q['surname'] or '?'} {q['given']} | {q['type'] or '?'} | region {q['region'] or '?'} | "
              f"{q['from']}–{q['to']} | {'exact' if q['exact'] else 'fuzzy'} → {r['count'] if r['count'] is not None else '?'} hits, {len(r['rows'])} rows parsed")
        if r["warning"]:
            print("   warning:", r["warning"])
        for row in r["rows"]:
            print("   " + " | ".join(row["cells"]))
    if a.json:
        json.dump(results, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as fh:
            for r in results:
                for row in r["rows"]:
                    fh.write("\t".join([r["file"], r["query"]["type"], r["query"]["region"]] + row["cells"]) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
