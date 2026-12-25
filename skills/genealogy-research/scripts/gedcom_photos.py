#!/usr/bin/env python3
"""List the photos/documents attached to people in a GEDCOM export (MyHeritage, Ancestry, Gramps).

One row per media file (deduplicated by MyHeritage photo id or by FILE), with every person it is attached
to, its title/date, whether a living person is on it (born < 100 years ago with no death), and a safe file
name "<photoId> <people> - <title> (<date>).<ext>" for downloads.
MyHeritage FILE URLs in an export expire (403) after a while: download through the user's signed-in browser
instead (search-other-sites.md, MyHeritage photos). Usage:
  gedcom_photos.py tree.ged [--json photos.json] [--skip-living]
"""
import argparse
import json
import re
from datetime import date


def parse(path):
    text = open(path, "rb").read().decode("utf-8-sig", errors="replace")
    people, cur, obj, sub = {}, None, None, None
    for l in text.splitlines():
        m = re.match(r"0 (@[^@]+@) (\w+)", l)
        if l.startswith("0 "):
            cur = m.group(1) if (m and m.group(2) == "INDI") else None
            if cur:
                people[cur] = {"name": "", "birth": "", "death": False, "media": []}
            obj = sub = None
            continue
        if not cur:
            continue
        p = people[cur]
        lvl = int(l.split(" ", 1)[0])
        if lvl == 1:
            obj, sub = None, l.split(" ")[1]
            if l.startswith("1 NAME") and not p["name"]:
                p["name"] = re.sub(r"\s+", " ", l[7:].replace("/", "")).strip()
            elif l.startswith("1 DEAT") or l.startswith("1 BURI"):
                p["death"] = True
            elif l.startswith("1 OBJE"):
                obj = {}
                p["media"].append(obj)
        elif lvl == 2 and sub == "BIRT" and l.startswith("2 DATE"):
            p["birth"] = l[7:]
        elif obj is not None and lvl >= 2:
            parts = l.split(" ", 2)
            tag, val = parts[1], (parts[2] if len(parts) > 2 else "")
            if tag in ("FILE", "TITL", "FORM", "_PRIM", "_PHOTO_RIN", "_DATE", "DATE", "_FILESIZE"):
                obj[tag] = val
    return people


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gedcom")
    ap.add_argument("--json")
    ap.add_argument("--skip-living", action="store_true")
    a = ap.parse_args()
    people = parse(a.gedcom)
    this_year = date.today().year
    media = {}
    for x, p in people.items():
        y = re.search(r"(1[5-9]\d\d|20\d\d)", p["birth"] or "")
        living = (not p["death"]) and (not y or this_year - int(y.group(1)) < 100)
        for o in p["media"]:
            f = o.get("FILE", "")
            m = re.search(r"/(\d{5,})_([0-9a-z]+)(?:_A)?\.(\w+)(?:\?|$)", f)
            key = m.group(1) if m else f
            e = media.setdefault(key, {"id": key, "file": f, "token": m.group(2) if m else "",
                                       "ext": (m.group(3) if m else f.rsplit(".", 1)[-1][:4]).lower(),
                                       "title": o.get("TITL", ""), "date": o.get("_DATE") or o.get("DATE", ""),
                                       "people": [], "xrefs": [], "living_on_it": False})
            if p["name"] not in e["people"]:
                e["people"].append(p["name"])
                e["xrefs"].append(x)
            e["living_on_it"] |= living
    rows = sorted(media.values(), key=lambda e: e["id"])
    for e in rows:
        t = e["title"]
        if re.match(r"^(IMG_|\d{6}_|Annotation|[\d-]{8,})", t) or t in e["people"]:
            t = ""
        base = f"{e['id']} {', '.join(e['people'][:3])}" + (f" - {t}" if t else "") + (f" ({e['date']})" if e["date"] else "")
        e["filename"] = re.sub(r"\s+", " ", re.sub(r"[^\w ,.()\-]", "", base)).strip()[:110] + "." + e["ext"]
    if a.skip_living:
        rows = [e for e in rows if not e["living_on_it"]]
    for e in rows:
        print(("L " if e["living_on_it"] else "  ") + e["filename"])
    print(f"{len(rows)} media files, {sum(e['living_on_it'] for e in rows)} with a possibly living person")
    if a.json:
        json.dump(rows, open(a.json, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
