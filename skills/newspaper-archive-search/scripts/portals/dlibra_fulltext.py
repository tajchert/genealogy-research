"""dLibra full-text search across Polish regional digital libraries (JBC, ŚBC, PBC, UMCS, DBC, Mazowiecka, ...).

One adapter, library list below. dLibra 7 libraries (new "Next.js" UI) expose an open GraphQL endpoint,
POST https://<host>/graphql, the same one their search page calls (found by logging the SPA's XHR,
checked Dec 2026). The "search everywhere" mode (type=-6) searches metadata AND OCR: hits that matched in
the text carry `contentHighlight` (OCR context). Older dLibra 6 libraries are read from the server-rendered
results HTML: type=-6 searches the scanned text there too, but the page shows no OCR context. Failing
libraries are skipped as long as one library answers.

Query syntax, both generations: words are ANDed, "quoted phrases", AND OR NOT ( ), "a b"~5, Kowalsk*,
Kowalski~1; matching is stemmed.

Advanced search (compile_query, proved live Dec 2026 on the dLibra 7 GraphQL libraries, totalResultsCount of
periodicals, JBC): Wróbel 30 767; "Jan Wróbel" 647 < "Jan Wróbel"~5 1 552 < Jan AND Wróbel 28 136; Jan OR Wróbel
443 535; Wróbel NOT Jan 2 716; Wróbl* 53 739; Wróbel~1 36 237 (fuzzy); (Wróbel OR Wróblewski) AND Lwów 46 076 vs
Wróbel OR Wróblewski 54 429 and Wróbel AND Lwów 25 766; qf Language:pol 29 123, Language:ger 325 (ISO 639-2).
Years: dLibra 7, dbc and wbc filter on the server (qf Date_range:19000101~19391231; wbc calls it
CreationPublicationDate_range). That filter drops every object without a date field (whole newspapers in
pbc.gda.pl), so the undated query is asked too and filtered here by the year in the date or title. The other
dLibra 6 libraries are only filtered here.
Not used here: the title filter (it works, action=AdvancedSearchAction val1=Title:..., see
digital-library-search/references/dlibra-api.md; titles are post-filtered), place of publication, sort
(sf=Date orders strings oddly), region.
"""
import html as _html
import queue
import re
import sys
import threading
import time
import urllib.parse

from portal_common import LANG3, FetchError, Hit, WallError, clean_html, query_features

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
    ("wbc", "WBC (Wielkopolska DL)", "www.wbc.poznan.pl", "html"),  # now and then "Verifying Browser" wall
    ("kpbc", "KPBC (Kujawsko-Pomorska DL)", "kpbc.umk.pl", "gql"),
]
# server-side year filter: field name per library (gql libraries: Date_range); html libraries not listed have none
DATE_FIELDS = {"dbc": "Date_range", "wbc": "CreationPublicationDate_range"}

PORTAL = {
    "id": "dlibra_fulltext", "name": "dLibra libraries (JBC, ŚBC, PBC, UMCS, DBC, MBC, WBC, KPBC)",
    "kinds": ["newspaper"], "regions": ["pl"], "needs": "api", "key_env": None,
    "about": "periodicals of 10 Polish libraries",
    "status": "checked Dec 2026: JBC/ŚBC/PBC/KPBC GraphQL open, 0.2-3 s (ŚBC slow at times); DBC/WBC/Podkarpacka "
              "HTML; WBC and DBC show a 'verifying browser' wall now and then; UMCS certificate expired; "
              "Mazowiecka closes robots.txt; MBC Małopolska is not dLibra-accessible (manual)",
    "manual_url": "https://jbc.bj.uj.edu.pl/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "language"},
}

GQL = ("query($r: RequestInput){components(requestInput:$r){searchResults{searchResults{"
       "Title: attributeValues(rdfName:\"Title\") Creator: attributeValues(rdfName:\"Creator\") "
       "Date: attributeValues(rdfName:\"Date\") Type: attributeValues(rdfName:\"Type\") "
       "Description: attributeValues(rdfName:\"Description\") "
       "elementId publicationId contentHighlight} totalResultsCount}}}")
PERIODICAL_TYPES = ("czasopism", "gazeta", "dziennik", "tygodnik", "kalendarz")


def _t(t, fuzzy=False):
    t = t.strip()
    if " " in t:
        return f'"{t}"'
    return t + "~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_query(q):
    """Query -> {"q": Lucene-style text (both generations), "qf": ["Language:pol"]}. Years are passed to search()
    separately (server filter where the library has one); finer dates, titles, place of publication, region and
    sort are not applied server-side."""
    cl = [_t(t, q.fuzzy) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_t(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _t(g[0], q.fuzzy))
    for terms, dist in q.near:
        wild = bool(re.search(r"[*?]", " ".join(terms)))
        cl.append("(" + " AND ".join(_t(t) for t in terms) + ")" if wild else
                  '"' + " ".join(terms) + '"' + f"~{int(dist)}")
    if q.place and q.place.lower() not in " ".join(cl).lower():
        cl.append(_t(q.place))
    text = q.raw or (" AND ".join(cl) + "".join(f" NOT {_t(t)}" for t in q.exclude)).strip()
    qf = ["Language:" + LANG3.get(q.language.lower(), q.language.lower())] if q.language else []
    uns = query_features(q) & {"date_day", "date_year", "title", "pub_place", "region", "sort"}
    url = ("https://jbc.bj.uj.edu.pl/dlibra/results?" + urllib.parse.urlencode(
        {"q": text, "action": "SimpleSearchAction", "type": "-6", "p": "0"}) +
        "".join(f"&qf{i + 2}={urllib.parse.quote(v)}" for i, v in enumerate(qf)))
    return {"query": text, "params": {"q": text, "qf": qf}, "unsupported": sorted(uns),
            "url": url}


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


def _date_filter(field, years):
    """qf value for the years, or None."""
    if not (field and years and (years[0] or years[1])):
        return None
    lo, hi = years
    return f"{field}:{f'{lo}0101' if lo else ''}~{f'{hi}1231' if hi else ''}"


def _with_date_filter(http, host, run, field, years, qf):
    """run(qf) -> hits. With a server date filter: its hits first, then those only the undated query finds
    (the filter drops objects without a date field; run() keeps the ones whose year fits)."""
    date = _date_filter(field, years)
    if not date:
        return run(list(qf))
    out = run(list(qf) + [date])
    try:
        more = run(list(qf))
    except (FetchError, WallError) as e:
        if not out:
            raise
        if hasattr(http, "note"):
            why = "bot wall" if isinstance(e, WallError) else "no answer"
            http.note(f"{host}: results without a date may be missing (second query failed: {why})")
        return out
    seen = {h.url for h in out}
    return out + [h for h in more if h.url not in seen]


def _search_gql(http, lib, query, years, size, qf=()):
    return _with_date_filter(http, lib[2], lambda f: _ask_gql(http, lib, query, years, size, f), "Date_range", years, qf)


def _ask_gql(http, lib, query, years, size, qf):
    params = [("q", query), ("action", "SimpleSearchAction"), ("type", "-6"), ("p", "0"), ("ipp", str(size)),
              ("qf1", "Type:czasopismo")]     # periodicals only (newspapers)
    params += [(f"qf{i + 2}", v) for i, v in enumerate(qf)]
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


def _search_html(http, lib, query, years, size, qf=()):
    return _with_date_filter(http, lib[2], lambda f: _ask_html(http, lib, query, years, size, f), DATE_FIELDS.get(lib[0]),
                             years, qf)


def _ask_html(http, lib, query, years, size, qf):
    params = {"q": query, "action": "SimpleSearchAction", "type": "-6", "p": "0", "ipp": str(size)}
    params.update({f"qf{i + 1}": v for i, v in enumerate(qf)})
    page = http.get_text(f"https://{lib[2]}/dlibra/results", params=params)
    if re.search(r"<title>[^<]*(High Load|Verifying Browser|Just a moment)", page[:3000], re.I):
        http.forget(f"https://{lib[2]}/dlibra/results", params=params)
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


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:       # advanced Query: send exactly what compile_query says
        c = compile_query(q)["params"]
        qtext, qf = c["q"], c["qf"]
    else:
        qtext = f"{query} {place}" if place and place.lower() not in query.lower() else query
        qf = []
    size = max(10, min(50, limit * 2 if years else limit))
    done = queue.Queue()

    def one(lib):
        try:
            find = _search_gql if lib[3] == "gql" else _search_html
            done.put((lib, find(http, lib, qtext, years, size, *([qf] if qf else [])), None))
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
