#!/usr/bin/env python3
"""Writes the status tables in the skills' reference files from the data the scripts use.

  python3 scripts/gen-tables.py          rewrite the tables
  python3 scripts/gen-tables.py --check  exit 1 and name the file when a table is out of date (run by check.sh)

A table sits between <!-- table:NAME --> and <!-- /table -->. Portal rows come from the PORTAL dicts of the adapters,
library rows from digital-library-search/assets/libraries.json: change those, then run this script.
Every adapter must be in exactly one of the lists below.
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEWS, PHOTO, LIBS = "newspaper-archive-search", "old-photo-search", "digital-library-search"
GUIDE = f"{LIBS}/references/libraries-guide.md"

# file: portal ids in reading order
PORTAL_TABLES = {
    f"{NEWS}/references/automation-east.md":
        "polona dlibra_fulltext anno kramerius epaveldas periodika libraria digar jpress",
    f"{NEWS}/references/automation-de-at.md": "compgen_verlustlisten adressbuecher digipress lehmann hungaricana",
    f"{NEWS}/references/automation-ru.md": "nekrasovka nlr prlib rusneb gwar",
    f"{NEWS}/references/automation-west.md":
        "ddb_zeitungsportal europeana_news internet_archive belgicapress trove chronam gallica delpher paperspast",
    f"{NEWS}/references/automation-world.md":
        "open_oni unt_newspapers udn contentdm_news canadiana banq no_nb nz_digitalnz gb_gazette fi_digi se_kb lu_bnl "
        "dk_mediestream is_timarit ch_enewspaperarchives gb_welsh gb_bna lastampa digibis hephaestus tessmann "
        "hemeroteca_lisboa efimeris_nlg pretraziva dlib_si dikda moldavica plovdiv nsk_hr bcucluj eggsa_newspapers hndm "
        "dloc br_hemeroteca",
    f"{PHOTO}/references/automation.md":
        "polona europeana commons fbc_dlibra nac fotopolska deutsche_fotothek bundesarchiv_bild ushmm onb",
    f"{PHOTO}/references/automation-more.md": "pastvu herder ostpreussen wienmuseum",
}
# libraries with an open API and no adapter
OPEN_APIS = "kronika mnk_zbiory mnw mzuk_slaskie wmm repo_amu repo_umk repo_ur repo_ukw pauart cbdu".split()
CLOSED = re.compile(r"^robots\.txt closes the site \(checked \w+ \d{4}\): manual unless --robots ignore\. ")
SHUT = "robots.txt closes the site to scripts; if ignored: "
# "manual" in the needs column already says it
BY_HAND = re.compile(r"[;,]? (?:open (?:it )?(?:yourself|in your own browser)|user opens it by hand|user only)(?=$|;)")
CHECKED = re.compile(r"\bchecked ([A-Z][a-z]{2} \d{4}): ")


def adapters(skill, kind):
    """{id: PORTAL plus "text" and "file" (None for an entry of a shared table such as links.py)}; kind "" = all.
    A child process per skill: every skill names its module portal_common."""
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]); import portal_common as pc\n"
            "print(json.dumps({i: {**m.PORTAL, 'text': hasattr(m, 'fetch_text'), "
            "'file': getattr(m, '__file__', None)} for i, m in "
            "pc.load_portals(sys.argv[2]).items()}, default=sorted))")
    out = subprocess.run([sys.executable, "-c", code, f"{ROOT}/skills/{skill}/scripts", kind],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def row(*cells):
    return "| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |"


def table(head, rows):
    return "\n".join([row(*head), "|" + "---|" * len(head), *rows])


def access(p):
    if p["needs"] == "manual":
        return "manual"
    if p.get("robots") == "closed":
        return "manual unless `--robots ignore`"
    if p.get("walled"):
        return f"{p['needs']}, walled"
    return f"key `{p['key_env']}`" if p["needs"] == "key" else p["needs"]


def portal_table(ps, photo):
    """photo: the manual URL as last column; photo_search.py has no --fetch-text."""
    dates = {p["id"]: m.group(1) for p in ps if (m := CHECKED.search(p["status"]))}
    missing = [p["id"] for p in ps if p["id"] not in dates]
    if missing:
        raise SystemExit(f"gen-tables: no 'checked Mon YYYY: ' in the status of {', '.join(missing)}")
    usual = collections.Counter(dates.values()).most_common(1)[0][0]
    rows = []
    for p in ps:
        what = "; ".join(x for x in (p.get("about"), CHECKED.sub("", CLOSED.sub(SHUT, p["status"]))) if x)
        if p["needs"] == "manual":
            what = BY_HAND.sub("", what)
        if dates[p["id"]] != usual:
            what += f" (checked {dates[p['id']]})"
        last = f"`{p['manual_url']}`" if photo else "yes" if p["text"] else "-"
        rows.append(row(f"`{p['id']}`", access(p), what, last))
    return (f"Checked {usual}." + ("" if photo else " `text`: `--fetch-text` works.") + "\n\n"
            + table(("id", "needs", "what works", "manual URL" if photo else "text"), rows))


def country_table(portals):
    """Which ids cover which country, scripts and links apart."""
    by = collections.defaultdict(lambda: ([], []))
    for p in portals.values():
        for r in p["regions"]:
            by[r.split("-")[0]][access(p).startswith("manual") or bool(p.get("walled"))].append(p["id"])
    same = collections.defaultdict(list)
    for c in sorted(by):
        same[tuple(", ".join(sorted(set(ids))) or "-" for ids in by[c])].append(f"`{c}`")
    return table(("Country", "Script searches", "Link for the user"),
                 [row(", ".join(cs), *cells) for cells, cs in same.items()])


def library_tables():
    sys.path.insert(0, f"{ROOT}/skills/{LIBS}/scripts")
    import library_search
    import registry
    rows = registry.load()
    by_id = {r["id"]: r for r in rows}

    def name(r):
        return " ".join(r["name"].split())

    def how(r):
        own = library_search.OWN_PORTAL.get(r["id"])
        reason = registry.why_unusable(r)
        if own:
            out = f"script (`{own}`)" + (f", {r['id'].upper()} site itself: {reason}" if reason else "")
        elif registry.is_usable(r) and r["platform"].startswith("dlibra"):
            out = "script" + ("; bot wall at times" if r["status"] == "wall" else "")
        else:
            out = "by hand" + (f": {reason}" if reason else "")
        return (out + (", slow" if r["status"] == "slow" and r["parallel"] != "serial" and r["parallel"] != "limited" else "")
                + ("; never in parallel" if r["parallel"] in ("serial", "limited") else ""))

    live = [r for r in rows if r["genealogy"] >= 2 and r["status"] not in ("dead", "merged")]
    regions = sorted({r["region"] for r in live} - {"pl"}, key=registry.fold)
    out = []
    for reg in ["pl", *regions]:
        rs = sorted((r for r in live if r["region"] == reg), key=lambda r: (-r["genealogy"], r["id"]))
        out.append(f"### {'Nationwide' if reg == 'pl' else reg}\n\n" + table(
            ("Library (id)", "Use", "Access", "Holds", "Address"),
            [row(f"{name(r)} (`{r['id']}`)", r["genealogy"], how(r), r["holds"] or "-", r["url"]) for r in rs]))
    moved = [row(f"`{r['id']}`", r["old_url"].split("?")[0], r["url"])
             for r in rows if r["status"] == "moved" and r["genealogy"]]
    gone = []
    for r in sorted((r for r in rows if r["status"] in ("dead", "merged") and r["genealogy"]),
                    key=lambda r: (r["status"], -r["genealogy"] if r["status"] == "dead" else 0, r["id"])):
        to = by_id.get(r["successor"])
        what = (f"now in `{to['id']}` ({to['url']})" if to
                else re.sub(r"^checked \w+ \d{4}\. |Reachable: ", "", r["notes"] or "-"))
        gone.append(row(f"`{r['id']}`", name(r), (r["old_url"] or r["url"]).split("?")[0], what))
    apis = [row(f"{name(r)} (`{r['id']}`, {r['platform']})",
                f"`{(r['api']['other'] or r['api']['oai']).replace('{q}', 'Kowalski')}`") for r in map(by_id.get, OPEN_APIS)]
    return {"libraries": "\n\n".join(out), "moved": table(("Id", "Old address", "Now"), moved),
            "gone": table(("Id", "Library", "Old address", "What happened"), gone),
            "apis": table(("Service", "Request"), apis)}


def replace(text, name, body, path):
    pat = re.compile(rf"(<!-- table:{name} -->\n).*?(\n<!-- /table -->)", re.S)
    if len(pat.findall(text)) != 1:
        raise SystemExit(f"gen-tables: skills/{path} needs one <!-- table:{name} --> ... <!-- /table --> block")
    return pat.sub(lambda m: m.group(1) + body + m.group(2), text)


def build():
    """{path under skills/: new text}"""
    out = {}

    def put(path, name, body):
        if path not in out:
            with open(f"{ROOT}/skills/{path}", encoding="utf-8") as f:
                out[path] = f.read()
        out[path] = replace(out[path], name, body, path)

    for skill, kind in ((NEWS, "newspaper"), (PHOTO, "photo")):
        portals = adapters(skill, kind)
        listed = [i for path, ids in PORTAL_TABLES.items() if path.startswith(skill) for i in ids.split()]
        wrong = sorted(set(portals) ^ set(listed)) + [i for i, n in collections.Counter(listed).items() if n > 1]
        if wrong:
            raise SystemExit(f"gen-tables: PORTAL_TABLES in scripts/gen-tables.py must name each {skill} adapter once: "
                             + ", ".join(wrong))
        for path, ids in PORTAL_TABLES.items():
            if path.startswith(skill):
                put(path, "portals", portal_table([portals[i] for i in ids.split()], photo=skill == PHOTO))
        if skill == NEWS:
            put(f"{NEWS}/references/portals-routing.md", "countries", country_table(portals))
    for name, body in library_tables().items():
        put(GUIDE, name, body)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 when a table is out of date")
    a = ap.parse_args()
    stale = []
    for path, text in build().items():
        with open(f"{ROOT}/skills/{path}", encoding="utf-8") as f:
            if f.read() == text:
                continue
        stale.append(path)
        if not a.check:
            with open(f"{ROOT}/skills/{path}", "w", encoding="utf-8") as f:
                f.write(text)
    for path in stale:
        print(f"skills/{path}: " + ("table out of date, run: python3 scripts/gen-tables.py" if a.check else "updated"))
    if not stale:
        print("tables up to date")
    return 1 if a.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
