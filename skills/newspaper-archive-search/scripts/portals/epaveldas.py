"""ePaveldas (Lithuanian Integrated Library Information System; Vilnius/Kaunas papers, Polish and Yiddish too).

Open JSON search behind the SPA (found by logging its XHR, checked Dec 2026):
  POST https://www.epaveldas.lt/vepis-api/internal/find   {"term": ..., "full": true, "includeFullText": true, ...}
`full` + `includeFullText` make it a full-text (OCR) search over periodicals, books and archive descriptions.
One hit = one object (issue / book / file); the API returns no OCR context, so the snippet stays empty and
the user must open the link (search term is highlighted in the viewer). No fetch_text: the page text is
not exposed by a public endpoint we could find. First request is often slow (up to ~15 s): retries are on.
NOTE: the portal announced its move to ekultura.lt (which answers 403 to scripts: open it in a browser).
Years are filtered client-side. Query syntax: quotes are passed through. NOTE: bare words are ORed, not ANDed
("Jan Wróbel" finds 22 594 objects, "Jan AND Wróbel" 41), which the old plain path still does.

Advanced search (compile_query -> POST /vepis-api/internal/advancedSearch, the SPA's detailed-search form;
same engine as /find; proved live Dec 2026, "count"): Wróbel 75; Jan AND Wróbel 41; "Jan Wróbel" 1;
Wróbel AND NOT Jan 15 (Jan AND Wróbel AND NOT Chata 37 < 41); (Wróbel OR Wróblewski) AND Jan 212; fromDate/toDate
(ISO) 1936-01-01..1936-12-31 -> 7 of 41 (stored at year precision: the same issues sit in Jan-Mar, not Jul-Dec, so
only whole years work); title=Słowo -> 21 and title="Chata Rodzinna" -> 4 of 41 (only those titles).
Not supported (tested): wildcard (Wróbl* 0), near ("a b"~3 -> 0 or nonsense), fuzzy, language, place, sort
(only order=name_str works; issued -> HTTP 500), region.
"""
import re
import urllib.parse

from portal_common import Hit, date_bounds, fold

API = "https://www.epaveldas.lt/vepis-api/internal/find"
ADV_API = "https://www.epaveldas.lt/vepis-api/internal/advancedSearch"
PORTAL = {
    "id": "epaveldas", "name": "ePaveldas (Lithuania)", "kinds": ["newspaper"],
    "regions": ["lt", "pl", "by"], "needs": "api", "key_env": None,
    "about": "Lithuanian issues, books, archive files",
    "status": "checked Dec 2026: open JSON API (full-text flag), 0.1-15 s, no OCR snippet; ekultura.lt successor blocks scripts",
    "manual_url": "https://www.epaveldas.lt/search?query={q}",
    "syntax": {"or": "OR", "wildcard": None, "phrase": True, "max_terms": 3},
    "capabilities": {"phrase", "boolean", "group", "not", "date_year", "title"},
}


def _t(t):
    t = t.strip().rstrip("*?")
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> advancedSearch body: text with explicit AND / OR / NOT and groups, fromDate / toDate (whole
    years: ePaveldas stores issue dates at year precision), title (one only). Not applied: wildcard (term sent
    without *), near (words ANDed), fuzzy, day/month dates, several titles, language, place, region, sort."""
    uns = set()
    cl = [_t(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_t(t) for t in g) + ")" if len(g) > 1 else _t(g[0]))
    for terms, _ in q.near:
        cl.extend(_t(t) for t in terms)
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_t(q.place))
    text = q.raw or (" AND ".join(dict.fromkeys(cl)) + "".join(f" AND NOT {_t(t)}" for t in q.exclude)).strip()
    if text.startswith(" AND NOT "):
        text = text[5:]
    body = {"text": text, "includeFullText": True, "filters": {}}
    lo, hi = date_bounds(q)
    if lo or hi:
        body["fromDate"], body["toDate"] = (lo[:4] if lo else "1000") + "-01-01", (hi[:4] if hi else "2100") + "-12-31"
    if len(q.titles) == 1:
        body["title"] = q.titles[0]
    feats = {"wildcard"} if any(re.search(r"[*?]", t) for t in
                                list(q.all) + [x for g in q.any for x in g] + [x for ts, _ in q.near for x in ts]) else set()
    uns |= feats
    if q.near:
        uns.add("near")
    for f, v in (("fuzzy", q.fuzzy), ("language", q.language), ("pub_place", q.pub_place), ("region", q.region),
                 ("sort", q.sort != "relevance"), ("title", len(q.titles) > 1)):
        if v:
            uns.add(f)
    if any(len(re.findall(r"\d+", s)) > 1 for s in (q.date_from, q.date_to)):
        uns.add("date_day")
    url = "https://www.epaveldas.lt/search?" + urllib.parse.urlencode({"query": text})
    return {"query": text, "body": body, "params": body, "unsupported": sorted(uns), "url": url}


def _year(s):
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", s or "")
    return int(m.group(1)) if m else None


def search(http, query, *, years=None, place=None, limit=20, q=None):
    page_size = min(100, max(limit, limit * 3 if years else limit))
    if q is not None:       # advanced Query: send exactly what compile_query says
        c = compile_query(q)
        term = c["query"]
        data = http.post_json(ADV_API, dict(c["body"], page=0, pageSize=page_size, order="name_str",
                                            orderDirection="desc"))
    else:
        term = f"{query} {place}" if place and place.lower() not in query.lower() else query
        body = {"term": term, "page": 0, "pageSize": page_size,
                "grid": False, "order": "", "orderDirection": "desc", "full": True, "isMap": False, "filters": {},
                "isDetailed": False, "boost": None, "state": "PUBLISHED", "includeFullText": True}
        data = http.post_json(API, body)
    hits = []
    for it in data.get("items", []):
        y = _year(it.get("dateString") or it.get("issued"))
        if years and y and ((years[0] and y < years[0]) or (years[1] and y > years[1])):
            continue
        oid = it["id"]
        issue = bool(re.search(r"-(Nr|No)\.?\d|-\d{4}-", oid))
        title = re.sub(r"\s+", " ", it.get("name") or it.get("title") or "").strip()
        hits.append(Hit(
            portal="epaveldas", query=term, title=title[:200], url=f"https://www.epaveldas.lt/object/{oid}",
            date=(it.get("dateString") or "").strip(), kind="issue" if issue else "other",
            snippet=" … ".join(it.get("highlights") or []) if isinstance(it.get("highlights"), list) else "",
            image_url=it.get("thunmbail") or "", holder=it.get("provider") or "", signature=oid,
            rights=it.get("license") or "", extra={"total": data.get("count"), "type": it.get("type")}))
        if len(hits) >= limit:
            break
    return hits
