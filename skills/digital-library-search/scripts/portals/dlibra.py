"""Every dLibra library of the registry (assets/libraries.json) in one search: descriptions and scanned text.

Libraries are asked in parallel, one request a second to each. A slow or dead library does not hold up the others:
GRACE seconds after the last library was asked the run ends without it (longer with --patient) and says so.
Hits are capped per library and interleaved, most useful libraries first. Hit.extra: "library", "type" (the library's
own name), "doc_type" (dlibra_client.TYPES), "total" (matches in that library); the first hit also has
"library_totals" {library id: total or None}. Proved per generation, checked Dec 2026: references/dlibra-api.md.

  run(http, rows, query, ...) -> {"hits": {id: [Hit]}, "totals": {id: n}, "errors": {id: exception}, "slow": [id]}
"""
import queue
import sys
import threading
import time
import urllib.parse

import dlibra_client as client
import registry
from portal_common import FetchError, WallError, query_features

PORTAL = {
    "id": "dlibra", "name": "Polish digital libraries on dLibra (all in the registry)",
    "kinds": ["newspaper", "photo", "library"], "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: dLibra 7 GraphQL and dLibra 6/5 result pages open, 0.2-3 s each; some hosts show a "
              "'Verifying Browser' wall at times",
    "manual_url": "https://jbc.bj.uj.edu.pl/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "language"},
}
PLATFORMS = ("dlibra7", "dlibra6", "dlibra5")
GRACE = 20              # seconds to wait once a library has answered and the last one was asked
PATIENT_GRACE = 300     # same, with --patient
MAX_WAIT = 60           # seconds to wait when no library has answered at all
PARALLEL = 20           # libraries asked at the same time ...
STUCK = 10              # ... not counting those silent for this many seconds
PER_LIBRARY = 10        # default cap of hits from one library
MODE_TYPES = {"newspaper": ["newspaper", "periodical"], "photo": ["photo"]}


def compile_query(q):
    """Query -> search text (AND, OR, NOT, groups, "phrases", "a b"~5, Kowalsk*, Kowalski~1) and the filters.
    Dates, titles and language are applied by the library, or on the hits where a library has no such filter."""
    text = client.compile_text(q)
    spec = client._Spec(None, None, None, True, 25, q)
    qf = ([f"Date_range:{spec.range()}"] if spec.dated else []) + ([f"Language:{spec.lang}"] if spec.lang else [])
    url = "https://jbc.bj.uj.edu.pl/dlibra/results?" + urllib.parse.urlencode(client._params(spec, qf, 25))
    return {"query": text or " ".join(q.titles), "params": {"q": text, "titles": list(q.titles), "qf": qf},
            "unsupported": sorted(query_features(q) & {"pub_place", "region", "sort"}), "url": url}


def _order(rows):
    """Quick libraries first, then by use for genealogy, one row per host."""
    hosts = {}
    for r in sorted(rows, key=lambda r: (r.get("status") == "slow", -(r.get("genealogy") or 0), r["id"])):
        hosts.setdefault(client.base_url(r).split("://")[-1], r)
    return list(hosts.values())


def run(http, rows, query, *, years=None, types=None, fulltext=True, per_library=PER_LIBRARY, q=None):
    """Search the given registry rows in parallel. Never raises for a library: see "errors" and "slow"."""
    rows, portal = _order(rows), getattr(http, "portal", None)
    done, waiting, started = queue.Queue(), list(rows), {}
    out = {"hits": {}, "totals": {}, "errors": {}, "slow": []}
    grace = PATIENT_GRACE if getattr(http, "patient", False) else GRACE

    def one(row):
        http.set_portal(portal or PORTAL["id"])
        try:
            done.put((row["id"], client.search(http, row, query, years=years, types=types, fulltext=fulltext,
                                               limit=per_library, q=q), None))
        except Exception as e:      # reported per library
            done.put((row["id"], None, e))

    last = time.monotonic()
    while waiting or started:
        now = time.monotonic()
        busy = sum(now - t < STUCK for t in started.values())
        while waiting and busy < PARALLEL:
            row = waiting.pop(0)
            started[row["id"]] = last = now
            busy += 1
            threading.Thread(target=one, args=(row,), daemon=True).start()
        left = last + (grace if out["hits"] else max(grace, MAX_WAIT)) - now
        if left <= 0 and not waiting:
            break
        try:
            lib, res, err = done.get(timeout=min(0.5, max(left, 0.01)))
        except queue.Empty:
            continue
        del started[lib]
        if err is None:
            out["hits"][lib], out["totals"][lib] = res
        else:
            out["errors"][lib] = err
    out["slow"] = [r["id"] for r in rows if r["id"] in started]
    return out


def interleave(hits, order, limit):
    """First hit of every library, then the second ones, ...: a big library does not crowd out the rest."""
    lists = [hits[i] for i in order if hits.get(i)]
    return [x[n] for n in range(max(map(len, lists), default=0)) for x in lists if n < len(x)][:limit]


def _choose(http, libraries):
    """(rows to search, dLibra rows that can't be searched by a script)."""
    if libraries not in (None, "", "all", ["all"]):
        rows = registry.select(libraries)
        other = [r["id"] for r in rows if r.get("platform") not in PLATFORMS]
        if other:
            raise ValueError(f"not dLibra: {', '.join(other)}")
    else:
        rows = registry.select(platform=PLATFORMS, min_genealogy=1, usable=False)

    def ok(r):       # a site closed by robots.txt is searched only when the user chose --robots ignore
        return registry.is_usable(r) or (getattr(http, "robots", "") == "ignore"
                                         and r.get("status") in registry.USABLE + ("robots_closed",))
    gone = ("dead", "merged")
    return [r for r in rows if ok(r)], [r for r in rows if not ok(r) and (libraries or r.get("status") not in gone)]


def _why(e):
    if isinstance(e, WallError):
        return "robots.txt" if "robots.txt" in str(e) else "bot wall"
    return "slow" if getattr(e, "slow", False) else "error"


def search(http, query, *, years=None, place=None, limit=20, mode=None, q=None, libraries=None, types=None,
           fulltext=True, per_library=None, report=None):
    """libraries: registry ids (comma list); default every usable dLibra library of some use for genealogy.
    types: comma list of dlibra_client.TYPES; the runner's mode "newspaper" / "photo" sets it when it is not given.
    report: a dict to fill with {"rows", "closed", "hits", "totals", "errors", "slow"} for a caller that prints the
    per-library outcome itself; nothing is printed here then."""
    if q is None and place and place.lower() not in query.lower():
        query = f"{query} {place}"
    rows, closed = _choose(http, libraries)
    say = (lambda msg: None) if report is not None else (lambda msg: print(msg, file=sys.stderr))
    if report is not None:
        report.update(rows=rows, closed=closed, hits={}, totals={}, errors={}, slow=[])
    if q is not None and any(t.isdigit() for t in q.titles) and len(rows) != 1:
        raise ValueError("a numeric title id belongs to one library: name that library, or use the title's words")
    if not rows:
        if closed:
            raise WallError(closed[0]["url"], registry.why_unusable(closed[0]))
        raise FetchError("dlibra", "no library selected")
    cap = per_library or (limit if len(rows) == 1 else min(limit, PER_LIBRARY))
    res = run(http, rows, query, years=years, types=types or MODE_TYPES.get(mode), fulltext=fulltext, per_library=cap,
              q=q)
    if report is not None:
        report.update(res)
    names = {r["id"]: r for r in rows}
    for i, e in res["errors"].items():
        say(f"  dlibra: {i} skipped: {type(e).__name__}: {str(e)[:120]} → {registry_link(names[i], query)}")
    if not res["hits"]:
        errors = list(res["errors"].values())
        walls = [e for e in errors if isinstance(e, WallError)]
        raise (walls or errors or [FetchError("dlibra", "no library answered in time", slow=True)])[0]
    missed = [f"{i} ({_why(e)})" for i, e in res["errors"].items()] + [f"{i} (slow)" for i in res["slow"]]
    if missed:
        http.note("not searched: " + ", ".join(missed))
    if closed:
        http.note("search by hand: " + ", ".join(f"{r['id']} ({registry.why_unusable(r)})" for r in closed))
        for r in closed:
            say(f"  dlibra: {r['id']} needs you ({registry.why_unusable(r)}) → {registry_link(r, query)}")
    found = {i: n for i, n in res["totals"].items() if n}
    say(f"  dlibra: {len(res['hits'])} of {len(rows)} libraries answered; matches: "
        + (", ".join(f"{i} {n}" for i, n in sorted(found.items(), key=lambda x: -x[1])) or "none"))
    out = interleave(res["hits"], [r["id"] for r in rows], limit)
    if out:
        out[0].extra["library_totals"] = res["totals"]
    return out


def registry_link(row, query):
    """One-click search link of a library."""
    url = row.get("query_url") or client.base_url(row) + "/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0"
    return url.replace("{q}", urllib.parse.quote(query or ""))


def fetch_text(http, hit):
    """The found passages with page numbers, read from the scan's text layer; else the library's own snippet."""
    fallback = hit.extra.get("highlight") or hit.snippet or ""
    try:
        row = registry.get(hit.extra["library"])
        parts = client.text(http, row, hit.extra["elementId"], find=hit.query) if hit.extra.get("elementId") else []
    except (FetchError, WallError, ValueError, OSError):
        return fallback
    text = "\n\n".join((f"[scan {p['page']}] " if p["page"] != "" else "") + p["text"] for p in parts) or fallback
    gap = parts.gap() if isinstance(parts, client.Pages) else ""
    return f"{gap}\n\n{text}" if gap and text else text
