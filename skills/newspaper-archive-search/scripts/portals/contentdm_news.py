"""CONTENTdm newspaper collections: Ohio Memory (ohiomemory.org). Add a host to HOSTS if it behaves the same.

GET https://ohiomemory.org/digital/api/search/searchterm/{t1!t2}/field/{f!f}/mode/{m!m}/conn/{and!and}/
    maxRecords/N[/order/date/ad/asc]
Hits are newspaper issues ("Title. (Town, Ohio), 1906-08-11"). fetch_text finds the matching page and its OCR.

Measured (checked Dec 2026): Kowalski 968; "John Kowalski" mode exact 118, mode all 683; (Kowalski|Nowak, mode any)
1951; with John added 1444; nonsense 0; date term 19000101-19391231 58, 19060801-19060831 6; Kowalsk* 1045;
Łukasiewicz 22 = Lukasiewicz 22; page sizes to 200 work.
Traps: conn "not" returns the same count as "and" (no NOT); a title-field term plus full text gives 0 (text is on
pages, titles on issues); results include student papers and some non-newspapers (kept only if the title ends in
a date). robots.txt ("*", Crawl-delay 1) bans /digital/search/ (not used) and /utils/, not /digital/api/ or
/digital/bl/dmwebservices/ (used by fetch_text).
Missouri (digital.shsmo.org) has almost no newspapers (Kowalski 36, 1 in 1900-1939), so it is not listed.
"""
import re
import urllib.parse

from portal_common import FEATURES, FetchError, Hit, date_bounds, query_features

HOSTS = {"ohiomemory.org": "us-oh"}
PORTAL = {
    "id": "contentdm_news", "name": "Ohio Memory newspapers (CONTENTdm)", "kinds": ["newspaper"],
    "regions": ["us-oh"], "needs": "api", "key_env": None,
    "about": "Ohio newspapers",
    "status": "checked Dec 2026: open CONTENTdm search API, issue hits, page OCR on request",
    "manual_url": "https://ohiomemory.org/digital/search/searchterm/{q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "wildcard", "date_day", "date_year", "sort"},
}
_DATED = re.compile(r"(\d{4}-\d{2}-\d{2})\D{0,3}$")


def _clean(t):
    return re.sub(r'["!/?&#^]+', " ", t).strip().lstrip("-+")


def compile_query(q):
    """One CONTENTdm term per word group: words mode all, phrases mode exact, OR groups mode any, dates as a
    YYYYMMDD-YYYYMMDD term on the date field. NOT, proximity, fuzzy, title, language are not applied."""
    uns = set()
    rows = []
    words = [_clean(t) for t in q.all if " " not in t.strip()]
    for p in list(q.phrases) + [t for t in q.all if " " in t.strip()]:
        rows.append((_clean(p), "exact"))
    for g in [g for g in q.any if g]:
        if len(g) > 1 and any(" " in t.strip() for t in g):   # mode any would split the forms into single words
            rows.append((_clean(g[0]), "exact"))
            uns.update({"boolean", "group"})
        elif len(g) > 1:
            rows.append((" ".join(dict.fromkeys(_clean(t) for t in g)), "any"))
        else:
            words.append(_clean(g[0]))
    for terms, _ in q.near:
        words += [_clean(t) for t in terms]
        uns.add("near")
    if q.place:
        words.append(_clean(q.place))
    if q.raw:
        words, rows = [_clean(q.raw)], []
    if words:
        rows.insert(0, (" ".join(dict.fromkeys(w for w in words if w)), "all"))
    for feat, v in (("not", q.exclude), ("fuzzy", q.fuzzy), ("title", q.titles), ("pub_place", q.pub_place),
                    ("language", q.language),
                    ("region", q.region and q.region.strip().lower() not in ("us-oh", "oh", "ohio"))):
        if v:
            uns.add(feat)
    if any("?" in t for t in q.all + [x for g in q.any for x in g]):
        uns.add("wildcard")
    lo, hi = date_bounds(q)
    params = {"terms": rows}
    if lo or hi:
        params["dates"] = [lo, hi]
    if q.sort in ("date_asc", "date_desc"):
        params["sort"] = q.sort
    shown = " AND ".join(f'"{t}"' if m == "exact" else f"({t.replace(' ', ' OR ')})" if m == "any" else t
                         for t, m in rows)
    return {"query": shown, "params": params, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(" ".join(t for t, _ in rows), safe=""))}


def _path(rows, lo, hi, n, order):
    spec = [(t, "all", m) for t, m in rows]
    if lo or hi:
        spec.append((f"{(lo or '1700-01-01').replace('-', '')}-{(hi or '2030-12-31').replace('-', '')}",
                     "date", "all"))
    quote = lambda s: urllib.parse.quote(s, safe="*-")
    path = ("searchterm/" + "!".join(quote(s[0]) for s in spec) + "/field/" + "!".join(s[1] for s in spec)
            + "/mode/" + "!".join(s[2] for s in spec) + "/conn/" + "!".join("and" for _ in spec)
            + f"/maxRecords/{n}")
    if order:
        path += "/order/date/ad/" + ("desc" if order == "date_desc" else "asc")
    return path


def search(http, query, *, years=None, place=None, limit=20, q=None):
    lo = hi = order = ""
    if q is not None:
        c = compile_query(q)
        rows, query = c["params"]["terms"], c["query"]
        lo, hi = c["params"].get("dates", ["", ""])
        order = c["params"].get("sort", "")
    else:
        phrases = re.findall(r'"([^"]+)"', query)
        rest = re.sub(r'-?"[^"]+"', " ", query).split()
        left_out = re.findall(r'(?<!\S)-(?:"[^"]+"|[^\s"]+)', query)
        if left_out:
            phrases = [p for p in phrases if f'-"{p}"' not in left_out]
            http.note(f"NOT not applied: {' '.join(left_out)}")
        words = [_clean(w) for w in rest if w not in ("AND", "OR") and not w.startswith("-")]
        if " OR " in query and phrases:
            rows = [(_clean(phrases[0]), "exact")]
            http.note("OR between phrases not applied: only the first phrase searched")
        elif " OR " in query:
            rows = [(" ".join(words), "any")]
        else:
            rows = ([(" ".join(words), "all")] if words else []) + [(_clean(p), "exact") for p in phrases]
        if place and place.lower() not in query.lower():
            rows.append((_clean(place), "all"))
        if years:
            lo = f"{years[0]}-01-01" if years[0] else ""
            hi = f"{years[1]}-12-31" if years[1] else ""
    if not rows:
        raise FetchError(f"https://{next(iter(HOSTS))}/digital/", "no search word left")
    n = min(max(limit * 3, 30), 200)
    hits = []
    for host in HOSTS:
        url = f"https://{host}/digital/api/search/{_path(rows, lo, hi, n, order)}"
        data = http.get_json(url)
        try:
            total, items = int(data["totalResults"]), data["items"]
        except (KeyError, TypeError, ValueError):
            raise FetchError(url, "unexpected response (no totalResults/items)")
        if total and not items:
            raise FetchError(url, f"totalResults={total} but no items")
        for it in items:
            title = it.get("title") or ""
            dated = _DATED.search(title)
            if not dated:
                continue
            link = f"https://{host}/digital{it.get('itemLink', '')}"
            hits.append(Hit(portal=PORTAL["id"], query=query, title=title[:dated.start()].rstrip(" ,"), url=link,
                            date=dated.group(1), kind="issue", holder=host,
                            extra={"collection": str(it.get("collectionAlias", "")).strip("/"),
                                   "item": str(it.get("itemId", "")), "term": rows[0][0], "mode": rows[0][1],
                                   "total": total}))
            if len(hits) >= limit:
                return hits
        if total and not hits:
            if total > len(items):
                raise FetchError(url, f"no dated newspaper issue in the first {len(items)} of {total}; add years")
    return hits


def fetch_text(http, hit):
    """OCR of the first page of the issue matching the first search row (two requests); sets hit.page."""
    host = urllib.parse.urlsplit(hit.url).netloc
    alias, item = hit.extra["collection"], hit.extra["item"]
    term = urllib.parse.quote(hit.extra["term"], safe="*")
    url = (f"https://{host}/digital/bl/dmwebservices/index.php?q=dmQuery/{alias}/CISOSEARCHALL^{term}"
           f"^{hit.extra.get('mode', 'all')}^and/"
           f"title/nosort/10/0/0/{item}/0/0/0/0/json")
    data = http.get_json(url)
    try:
        records = data["records"]
    except (KeyError, TypeError):
        raise FetchError(url, "unexpected response (no records)")
    if not records:
        raise FetchError(url, "no single page of this issue matches the search words; open the issue")
    hit.page = str(records[0].get("title", ""))
    page = http.get_json(f"https://{host}/digital/api/singleitem/collection/{alias}/id/{records[0]['pointer']}")
    return page.get("text") or ""
