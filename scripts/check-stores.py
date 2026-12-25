#!/usr/bin/env python3
"""Fails when two entries disagree on how a site can be reached: by script, only through a browser, or by hand.

Stores: record sources (genealogy-research/assets/sources/*.json), the portal adapters of the three side skills, and
digital-library-search/assets/libraries.json. Every entry is compared with every other one of the same host, also inside
a store; "www." does not count. An adapter speaks for its manual link and for every host named in its code.
Unverified entries say nothing and are left out. Run by check.sh.
"""
import argparse
import ast
import collections
import glob
import importlib.util
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# host: why both statements are right
EXCEPTIONS = {
    "apps.proni.gov.uk": "separate applications: the Covenant form answers a script, the will calendars need a browser",
    "archive.org": "full-text search is open (internet_archive); the New Jersey marriage index is page images to leaf through",
    "baza.polonika.pl": "the object search answers a script; the name box of the Rossa cemetery page does not filter for one",
    "fbc.pionier.net.pl": "the website is behind a browser check (libraries.json fbc); its Solr index, asked by fbc_index and "
                          "fbc_dlibra, and the archiwum_pamiatek collection are open",
    "jewishgen.org": "the town finder is open; the burial registry shows results only after login",
    "mbc.cyfrowemazowsze.pl": "robots.txt closes it: dlibra_fulltext lists it, but portal_common reads robots.txt first and the "
                              "library is skipped unless --robots ignore (test_robots_policy.py)",
    "paperspast.natlib.govt.nz": "nz_digitalnz asks api.digitalnz.org and only links to Papers Past, which is walled",
    "pgsa.org": "the listed indexes answer a script; the further ones gave it 0 rows, probably members only",
    "szukajwarchiwach.gov.pl": "plain scripts get an Incapsula page (libraries.json); a headless browser is let in (nac)",
    "tidningar.kb.se": "se_kb asks the open API data.kb.se for papers before 1920; the site itself needs a browser",
}


# XML namespaces and identifiers in adapter code: never requested
NOT_SITES = {"purl.org", "openarchives.org"}
IN_URL = re.compile(r"https?://([a-z0-9-]+(?:\.[a-z0-9-]+)+)")
BARE = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")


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


def code_hosts(source):
    """Hosts in the strings of an adapter: addresses, and bare names as in dlibra_fulltext.LIBRARIES. Docstrings and
    dict keys (ia_texts.MIRRORS names sites it does not ask) are not requests, except in HOSTS = {host: ...}."""
    tree = ast.parse(source)
    skip = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr)}
    hosts = {id(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "HOSTS"}
    skip |= {id(k) for n in ast.walk(tree) if isinstance(n, ast.Dict) and id(n) not in hosts for k in n.keys}
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip:
            out.update(IN_URL.findall(n.value), [n.value] if BARE.fullmatch(n.value) else [])
    return {h.removeprefix("www.") for h in out} - NOT_SITES


def portals():
    spec = importlib.util.spec_from_file_location("gen_tables", f"{ROOT}/scripts/gen-tables.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    for skill in (gen.NEWS, gen.PHOTO, gen.LIBS):
        for p in gen.adapters(skill, "").values():
            hosts = {host(p["manual_url"])}
            if p["file"]:
                with open(p["file"], encoding="utf-8") as f:
                    hosts |= code_hosts(f.read())
            shut = p["needs"] == "manual" or p.get("robots") == "closed" or p.get("walled")
            yield (f"adapter {p['id']} ({skill})", hosts,
                   {"by hand"} if shut else {"browser"} if p["needs"] == "browser" else {"script"})


def libraries():
    sys.path.insert(0, f"{ROOT}/skills/digital-library-search/scripts")
    import registry
    for r in registry.load():
        if r["status"] not in ("dead", "merged"):
            yield (f"libraries.json {r['id']}", {host(r["url"])},
                   {"script", "browser"} if registry.is_usable(r) else {"by hand"})


def conflicts(entries):
    """{host: message} for hosts where two entries have no way in common"""
    by = collections.defaultdict(list)
    for name, hosts, ways in entries:
        for h in hosts - {""}:
            by[h].append((ways, name))
    out = {}
    for h, found in sorted(by.items()):
        if any(not a & b for a, _ in found for b, _ in found):
            said = collections.defaultdict(list)
            for ways, name in found:
                said[" or ".join(sorted(ways))].append(name)
            out[h] = "; ".join(f"{ways} in {', '.join(names)}" for ways, names in said.items())
    return out


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    found = conflicts([*record_sources(), *portals(), *libraries()])
    bad = 0
    for h, text in found.items():
        if h not in EXCEPTIONS:
            bad += 1
            print(f"{h}: {text}")
    for h in sorted(set(EXCEPTIONS) - set(found)):
        bad += 1
        print(f"{h}: no longer in conflict, remove it from EXCEPTIONS")
    if bad:
        print("Correct the entry that is wrong, or explain the difference in EXCEPTIONS in scripts/check-stores.py")
    else:
        print(f"stores agree ({len(set(found) & set(EXCEPTIONS))} explained exceptions)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
