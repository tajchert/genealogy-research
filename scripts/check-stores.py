#!/usr/bin/env python3
"""Fails when two stores disagree on how a site can be reached: by script, only through a browser, or by hand.

Stores: record sources (genealogy-research/assets/sources/*.json), portal adapters (PORTAL dicts), and
digital-library-search/assets/libraries.json. They are compared by host name without "www." (adapters: the host of the manual link); a host with several
entries in one store may be all of what they say. Unverified entries say nothing and are left out. Run by check.sh.
"""
import argparse
import collections
import glob
import importlib.util
import json
import os
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# host: why both statements are right
EXCEPTIONS = {
    "archive.org": "full-text search is open (internet_archive); the New Jersey marriage index is page images to leaf through",
    "szukajwarchiwach.gov.pl": "plain scripts get an Incapsula page (libraries.json); a headless browser is let in (nac)",
    "tidningar.kb.se": "se_kb asks the open API data.kb.se for papers before 1920; the site itself needs a browser",
}
# host: temporary, stream B corrects the record source; delete this dict after its merge
TEMPORARY = {
    "digi.kansalliskirjasto.fi": "nordics.json fi-digi says browser, but the open JSON search works from scripts",
    "memoria.bn.gov.br": "latin-south.json br-hemeroteca says browser, but it asks for a CAPTCHA: by hand",
    "www2.statsbiblioteket.dk": "nordics.json dk-mediestream says browser, but robots.txt closes it: by hand",
}


def host(url):
    return urllib.parse.urlsplit(url or "").netloc.lower().split(":")[0].removeprefix("www.")


def record_sources():
    """(entry, hosts, ways in)"""
    way = {"api": {"script"}, "http": {"script"}, "browser": {"browser"}}
    for path in sorted(glob.glob(f"{ROOT}/skills/genealogy-research/assets/sources/*.json")):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for s in data["sources"] if isinstance(data, dict) else data:
            if s.get("status") != "unverified":
                yield (f"{os.path.basename(path)} {s['id']}", {host(s.get("url")), host((s.get("query") or {}).get("url"))},
                       {"by hand"} if s.get("status") == "blocked" else way.get(s.get("automation"), {"by hand"}))


def portals():
    spec = importlib.util.spec_from_file_location("gen_tables", f"{ROOT}/scripts/gen-tables.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    for skill, kind in ((gen.NEWS, "newspaper"), (gen.PHOTO, "photo")):
        for p in gen.adapters(skill, kind).values():
            shut = p["needs"] == "manual" or p.get("robots") == "closed" or p.get("walled")
            yield (f"adapter {p['id']} ({skill})", {host(p["manual_url"])},
                   {"by hand"} if shut else {"browser"} if p["needs"] == "browser" else {"script"})


def libraries():
    sys.path.insert(0, f"{ROOT}/skills/digital-library-search/scripts")
    import registry
    for r in registry.load():
        if r["status"] not in ("dead", "merged"):
            yield (f"libraries.json {r['id']}", {host(r["url"])},
                   {"script", "browser"} if registry.is_usable(r) else {"by hand"})


def conflicts():
    """{host: message} for hosts where two stores have no way in common"""
    by = collections.defaultdict(list)
    for store in (record_sources, portals, libraries):
        here = collections.defaultdict(lambda: (set(), []))
        for name, hosts, ways in store():
            for h in hosts - {""}:
                here[h][0].update(ways)
                here[h][1].append(name)
        for h, (ways, names) in here.items():
            by[h].append((ways, f"{' or '.join(sorted(ways))} in {', '.join(names)}"))
    return {h: "; ".join(text for _, text in v) for h, v in sorted(by.items())
            if any(not a[0] & b[0] for a in v for b in v)}


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    found = conflicts()
    known = {**EXCEPTIONS, **TEMPORARY}
    bad = 0
    for h, text in found.items():
        if h not in known:
            bad += 1
            print(f"{h}: {text}")
    for h in sorted(set(EXCEPTIONS) - set(found)):
        bad += 1
        print(f"{h}: no longer in conflict, remove it from EXCEPTIONS")
    if bad:
        print("Correct the entry that is wrong, or explain the difference in EXCEPTIONS in scripts/check-stores.py")
    else:
        print(f"stores agree ({len(set(found) & set(EXCEPTIONS))} explained exceptions, "
              f"{len(set(found) & set(TEMPORARY))} temporary)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
