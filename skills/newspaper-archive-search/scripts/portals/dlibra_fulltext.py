"""dLibra full-text search across Polish regional digital libraries (JBC, ŚBC, PBC, UMCS, DBC, Mazowiecka, ...).

One adapter, library list below. dLibra 7 libraries (new "Next.js" UI) expose an open GraphQL endpoint,
POST https://<host>/graphql, the same one their search page calls (found by logging the SPA's XHR,
checked Dec 2026). The "search everywhere" mode (type=-6) searches metadata AND OCR: hits that matched in
the text carry `contentHighlight` (OCR context). Older dLibra 6 libraries are read from the server-rendered
results HTML (metadata only, no OCR context). Failing libraries are skipped as long as one library answers.

Query syntax: words are ANDed, "quoted phrases" work, matching is stemmed.
"""
import html as _html
import queue
import re
import sys
import threading
import time
import urllib.parse

from portal_common import FetchError, Hit, WallError, clean_html

# (key, name, host, ui)  ui: "gql" = dLibra 7 GraphQL, "html" = dLibra 6 results page
LIBRARIES = [
    ("jbc", "JBC (Jagiellonian DL)", "jbc.bj.uj.edu.pl", "gql"),
    ("sbc", "ŚBC (Silesian DL)", "sbc.org.pl", "gql"),
    ("pbc", "PBC (Pomeranian DL)", "pbc.gda.pl", "gql"),
    ("umcs", "UMCS Lublin DL", "dlibra.umcs.lublin.pl", "gql"),
    ("bce", "bibliotekacyfrowa.eu", "bibliotekacyfrowa.eu", "gql"),
    ("mbc", "Mazowiecka BC", "mbc.cyfrowemazowsze.pl", "html"),
    ("dbc", "Dolnośląska BC", "dbc.wroc.pl", "html"),
    ("pbcrz", "Podkarpacka BC", "pbc.rzeszow.pl", "html"),
    ("wbc", "WBC (Wielkopolska DL)", "wbc.poznan.pl", "html"),      # "High Load - Verifying Browser" wall
    ("kpbc", "KPBC (Kujawsko-Pomorska DL)", "kpbc.umk.pl", "gql"),   # frequently down
]

PORTAL = {
    "id": "dlibra_fulltext", "name": "dLibra libraries (JBC, ŚBC, PBC, UMCS, DBC, MBC, WBC, KPBC)",
    "kinds": ["newspaper"], "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: JBC/ŚBC/PBC/UMCS GraphQL open, 0.2-3 s; DBC/Mazowiecka/Podkarpacka HTML; "
              "WBC behind a 'verifying browser' wall; KPBC down; MBC Małopolska is not dLibra-accessible (manual)",
    "manual_url": "https://jbc.bj.uj.edu.pl/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}

GQL = ("query($r: RequestInput){components(requestInput:$r){searchResults{searchResults{"
       "Title: attributeValues(rdfName:\"Title\") Creator: attributeValues(rdfName:\"Creator\") "
       "Date: attributeValues(rdfName:\"Date\") Type: attributeValues(rdfName:\"Type\") "
       "Description: attributeValues(rdfName:\"Description\") "
       "elementId publicationId contentHighlight} totalResultsCount}}}")
PERIODICAL_TYPES = ("czasopism", "gazeta", "dziennik", "tygodnik", "kalendarz")


def _year_of(values):
    for v in values or []:
        m = re.search(r"\b(1[4-9]\d\d|20\d\d)\b", str(v))
        if m:
            return int(m.group(1))
    return None


def _in_years(date_values, years):
    if not years:
        return True
    y = _year_of(date_values)
    if y is None:
        return True
    return (years[0] is None or y >= years[0]) and (years[1] is None or y <= years[1])


def _hit(lib, query, title, date, typ, url, snippet, extra):
    kind = "issue" if any(t in typ.lower() for t in PERIODICAL_TYPES) else "other"
    if snippet and kind == "issue":
        kind = "newspaper-page"
    return Hit(portal="dlibra_fulltext", query=query, title=title, url=url, date=date, kind=kind,
               snippet=snippet, holder=lib[1], extra=dict(extra, library=lib[0], type=typ))


def _search_gql(http, lib, query, years, size):
    params = [("q", query), ("action", "SimpleSearchAction"), ("type", "-6"), ("p", "0"), ("ipp", str(size))]
    if not lib[0] in ("kpbc",):
        params.append(("qf1", "Type:czasopismo"))     # periodicals only (newspapers)
    body = {"query": GQL, "variables": {"r": {"page": "results", "language": "pl",
                                              "params": [{"name": a, "value": b} for a, b in params]}}}
    data = http.post_json(f"https://{lib[2]}/graphql", body)
    if data.get("errors") and not data.get("data"):
        raise FetchError(lib[2], "GraphQL error " + str(data["errors"])[:120])
    sr = data["data"]["components"]["searchResults"]
    out = []
    for r in sr["searchResults"] or []:
        if not _in_years(r.get("Date") or [" ".join(r.get("Title") or [])], years):   # no date: year in title
            continue
        title = clean_html(" ".join(r.get("Title") or [])).replace("**", "")
        url = f"https://{lib[2]}/dlibra/publication/{r['publicationId']}/edition/{r['elementId']}"
        hl = clean_html(r.get("contentHighlight") or "")
        out.append(_hit(lib, query, title, ", ".join(r.get("Date") or []), ", ".join(r.get("Type") or []),
                        url, hl, {"elementId": r["elementId"], "publicationId": r["publicationId"],
                                  "total": sr.get("totalResultsCount"), "highlight": hl}))
    return out


_BOX = re.compile(r'<div class="objectbox objectbox--main">(.*?)(?=<div class="objectbox objectbox--main">|'
                  r'<div class="component__objects--morerow|\Z)', re.S)


def _span(block, cls):
    m = re.search(r'<div class="objectbox__%s">(.*?)</div>' % cls, block, re.S)
    return clean_html(m.group(1)).replace("**", "") if m else ""


def _search_html(http, lib, query, years, size):
    page = http.get_text(f"https://{lib[2]}/dlibra/results", params={
        "q": query, "action": "SimpleSearchAction", "type": "-6", "p": "0", "ipp": str(size)})
    if re.search(r"<title>[^<]*(High Load|Verifying Browser|Just a moment)", page[:3000], re.I):
        raise WallError(f"https://{lib[2]}/dlibra/results?q={urllib.parse.quote(query)}")
    out = []
    for blk in _BOX.findall(page):
        m = re.search(r'href="(https?://[^"]*/dlibra/publication/(\d+)/edition/(\d+))"', blk)
        t = re.search(r'objectbox__text--title"\s+title="([^"]*)"', blk)
        if not m:
            continue
        date, typ = _span(blk, "date"), _span(blk, "type")
        if not _in_years([date], years):
            continue
        out.append(_hit(lib, query, _html.unescape(t.group(1)).strip() if t else "", date, typ, m.group(1), "",
                        {"elementId": m.group(3), "publicationId": m.group(2)}))
    return out


GRACE = 75            # seconds to wait for the slower libraries after the first one has answered
PATIENT_GRACE = 300   # same, with --patient


def search(http, query, *, years=None, place=None, limit=20):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    size = max(10, min(50, limit * 2 if years else limit))
    done = queue.Queue()

    def one(lib):
        try:
            fn = _search_gql if lib[3] == "gql" else _search_html
            done.put((lib, fn(http, lib, q, years, size), None))
        except Exception as e:  # reported per library below
            done.put((lib, None, e))

    for lib in LIBRARIES:
        threading.Thread(target=one, args=(lib,), daemon=True).start()
    results, errors, pending, deadline = {}, [], len(LIBRARIES), None
    grace = max(GRACE, getattr(http, "patient", False) and PATIENT_GRACE or 0)
    answered = set()
    while pending:
        try:
            lib, hits, err = done.get(timeout=1 if deadline is None else max(0.1, deadline - time.monotonic()))
        except queue.Empty:
            if deadline is not None and time.monotonic() >= deadline:
                slow = [x[0] for x in LIBRARIES if x[0] not in answered]
                print(f"  dlibra_fulltext: {pending} slow librar{'y' if pending == 1 else 'ies'} still retrying after "
                      f"{grace}s - left out of this run (use --patient to wait longer)", file=sys.stderr)
                if hasattr(http, "note"):
                    http.note(f"slow libraries {', '.join(slow)} not searched")
                break
            continue
        pending -= 1
        answered.add(lib[0])
        if err is None:
            results[lib[0]] = hits
            deadline = deadline or time.monotonic() + grace
        else:
            errors.append((lib, err))
            print(f"  dlibra_fulltext: {lib[0]} skipped: {type(err).__name__}: {str(err)[:120]}", file=sys.stderr)
    if not results:
        walls = [e for _l, e in errors if isinstance(e, WallError)]
        raise walls[0] if walls else (errors[0][1] if errors else FetchError("dlibra", "no library answered", slow=True))
    # interleave libraries (library order) so one big library does not crowd out the rest
    merged, order = [], [lib[0] for lib in LIBRARIES if lib[0] in results]
    i = 0
    while len(merged) < limit and any(i < len(results[k]) for k in order):
        for k in order:
            if i < len(results[k]) and len(merged) < limit:
                merged.append(results[k][i])
        i += 1
    return merged


def fetch_text(http, hit):
    """OCR context of the hit (dLibra exposes only the matched text fragment through search)."""
    return hit.extra.get("highlight") or hit.snippet or ""
