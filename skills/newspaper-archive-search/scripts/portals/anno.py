"""ANNO (Österreichische Nationalbibliothek): Austrian + Galician + Czech/Bukowina newspapers 1568-1950.

Open REST API behind the ANNO-Suche SPA (found by logging its XHR, checked Dec 2026):
  GET /anno-suche/rest/search/simple?query=...&from=1&facets=false      (issue-level hits, 10 per page)
  GET /anno-suche/rest/search/complex?text=...&dateFrom=1900&dateTo=1939&from=1&facets=false
  GET /anno-suche/rest/search/snippet?documentId=ANNO_czt19060913&query=...   (OCR snippets per page)
One hit = one issue. The OCR snippets (page number + text around the hit) come from the snippet call: the
search fills them in for the first `SNIPPET_HITS` hits, fetch_text() returns them for any hit.
The reader pages (anno.onb.ac.at/cgi-content/anno?...) sit behind a Cloudflare Turnstile check: the adapter
never touches them, it hands out the data.onb.ac.at issue link (opens the viewer in the user's browser).
Query syntax: words ANDed, "quoted phrases", * and ? wildcards; spelling is as printed (Fraktur OCR errors).

Advanced search (compile_query -> /search/complex, proved live Dec 2026, totalHits): Wróbel 2 444; "Jan Wróbel"
34 < "Jan Wróbel"~5 64 < Jan AND Wróbel 1 453; Jan OR Wróbel 617 417; Wróbel NOT Jan 1 140; Wróbl* 5 667;
(Wróbel OR Wróblewski) AND Lemberg 2 217 > Wróbel AND Lemberg 1 121; dateFrom/dateTo ISO day: 1914 -> 180,
1914-03 -> 32, 1914-03-28 -> 3 (open end works: from 1914-01-01 1 066 + to 1914-01-01 1 378); title=Gleichheit
-> 2, title=Kurjer Stanislawowski -> 40 (a title name or part of it; only ONE title: a second is ignored);
place=Lemberg 536 vs Wien 1 191; language=pol 593 vs ger 1 836 (ISO 639-2 codes from /complex/config);
sort="date asc" / "date desc" reorder (1818 first / 2010 first). Not supported: fuzzy (~ alone -> HTTP 400), region.
"""
import urllib.parse

from portal_common import LANG3, Hit, clean_html, date_bounds, fold

API = "https://anno.onb.ac.at/anno-suche/rest/search"
PORTAL = {
    "id": "anno", "name": "ANNO (ÖNB historic newspapers)", "kinds": ["newspaper"],
    "regions": ["at", "pl", "cz", "ua", "hu"], "needs": "api", "key_env": None,
    "about": "Austrian and Galician press 1700-1950, loss lists",
    "status": "checked Dec 2026: open REST/JSON search + OCR snippets, 0.1-1 s; reader pages behind Turnstile",
    "manual_url": "https://anno.onb.ac.at/anno-suche#searchMode=simple&query={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "near", "date_day", "date_year", "title",
                     "pub_place", "language", "sort"},
}
SNIPPET_HITS = 5
SORTS = {"date_asc": "date asc", "date_desc": "date desc"}


def _t(t):
    return f'"{t}"' if " " in t.strip() else t.strip()


def compile_query(q):
    """Query -> /search/complex params: Lucene text (AND / OR / NOT, groups, "phrase", "a b"~N, wildcards),
    dateFrom / dateTo (ISO day), title (one only), place, language (ISO 639-2), sort. Not applied: fuzzy, region;
    several titles -> not sent, post-filtered on the issue title."""
    uns, cl = set(), [_t(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_t(t) for t in g) + ")" if len(g) > 1 else _t(g[0]))
    for terms, dist in q.near:
        if any("*" in t or "?" in t for t in terms):      # no wildcards inside a phrase
            cl.append("(" + " AND ".join(_t(t) for t in terms) + ")")
            uns.add("near")
        else:
            cl.append('"' + " ".join(terms) + '"' + (f"~{int(dist)}" if dist else ""))
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_t(q.place))
    text = q.raw or (" AND ".join(cl) + "".join(f" NOT {_t(t)}" for t in q.exclude)).strip()
    params = {"text": text, "from": 1, "facets": "false"}
    lo, hi = date_bounds(q)
    if lo:
        params["dateFrom"] = lo
    if hi:
        params["dateTo"] = hi
    if len(q.titles) == 1:
        params["title"] = q.titles[0]
    elif q.titles:
        uns.add("title")
    if q.pub_place:
        params["place"] = q.pub_place
    if q.language:
        params["language"] = LANG3.get(q.language.lower(), q.language.lower())
    if q.sort in SORTS:
        params["sort"] = SORTS[q.sort]
    if q.fuzzy:
        uns.add("fuzzy")
    if q.region:
        uns.add("region")
    frag = {"searchMode": "complex", "text": text, "dateMode": "date"}
    for k in ("title", "place", "language", "sort"):
        if k in params:
            frag[k] = params[k]
    for k in ("dateFrom", "dateTo"):    # the page's fragment takes DD.MM.YYYY
        if k in params:
            y, m, d = params[k].split("-")
            frag[k] = f"{d}.{m}.{y}"
    url = "https://anno.onb.ac.at/anno-suche#" + urllib.parse.urlencode(frag, quote_via=urllib.parse.quote)
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def _snippets(http, doc_id, query, raw=False):
    q = query if raw or query.startswith('"') else f'"{query}"' if " " in query.strip() else query
    d = http.get_json(f"{API}/snippet", params={"documentId": doc_id, "query": q})
    out = []
    for pg in d.get("snippetPages") or []:
        for sn in pg.get("snippets") or []:
            out.append((pg.get("pageLabel") or pg.get("page"), clean_html(sn.get("text", "").replace("<br/>", " "))
                        .replace("­", ""), sn.get("openURL") or pg.get("openURL")))
    return out


def search(http, query, *, years=None, place=None, limit=20, q=None):
    advanced = q is not None      # advanced Query: send exactly what compile_query says
    if advanced:
        params = compile_query(q)["params"]
        query = params["text"]
    q = f"{query} {place}" if place and place.lower() not in query.lower() and not advanced else query
    if advanced:
        data = http.get_json(f"{API}/complex", params=params)
    elif years and (years[0] or years[1]):
        data = http.get_json(f"{API}/complex", params={
            "text": q, "dateFrom": years[0] or 1568, "dateTo": years[1] or 1950, "from": 1, "facets": "false"})
    else:
        data = http.get_json(f"{API}/simple", params={"query": q, "from": 1, "facets": "false"})
    hits = []
    for i, d in enumerate((data.get("documents") or [])[:limit]):
        date = (d.get("uid", {}).get("annoDate") or {}).get("date", "")
        url = (d.get("openUrl") or "").replace("http://", "https://", 1)
        sn_text, page = "", ""
        if i < SNIPPET_HITS:
            try:
                sn = _snippets(http, d["docId"], q, raw=advanced)
                if sn:
                    page = str(sn[0][0])
                    url = (sn[0][2] or url).replace("http://", "https://", 1)
                    sn_text = " … ".join(f"[p.{p}] {t}" for p, t, _u in sn[:2])
            except Exception:  # snippets are a bonus; the hit stays valid without them
                pass
        hits.append(Hit(
            portal="anno", query=q, title=d.get("displayTitle", ""), url=url, date=date, kind="issue",
            snippet=sn_text, image_url=d.get("thumbnailURL", ""), holder="ÖNB / ANNO",
            signature=d.get("docId", ""), page=page,
            extra={"docId": d.get("docId"), "hitsInIssue": d.get("totalHitsInDoc"), "pageCount": d.get("pageCount"),
                   "places": d.get("places"), "total": data.get("totalHits"), "query": q, "advanced": advanced}))
    return hits


def fetch_text(http, hit):
    """OCR snippets of the issue (page number + text around each hit, up to ~10)."""
    doc_id = hit.extra.get("docId")
    if not doc_id:
        return ""
    sn = _snippets(http, doc_id, hit.extra.get("query") or hit.query, raw=bool(hit.extra.get("advanced")))
    return "\n\n".join(f"[page {p}] {t}\n{u}" for p, t, u in sn)
