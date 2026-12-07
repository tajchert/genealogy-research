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
"""
import urllib.parse

from portal_common import Hit, clean_html

API = "https://anno.onb.ac.at/anno-suche/rest/search"
PORTAL = {
    "id": "anno", "name": "ANNO (ÖNB historic newspapers)", "kinds": ["newspaper"],
    "regions": ["at", "pl", "cz", "ua", "hu"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open REST/JSON search + OCR snippets, 0.1-1 s; reader pages behind Turnstile",
    "manual_url": "https://anno.onb.ac.at/anno-suche#searchMode=simple&query={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}
SNIPPET_HITS = 5


def _snippets(http, doc_id, query):
    q = query if query.startswith('"') else f'"{query}"' if " " in query.strip() else query
    d = http.get_json(f"{API}/snippet", params={"documentId": doc_id, "query": q})
    out = []
    for pg in d.get("snippetPages") or []:
        for sn in pg.get("snippets") or []:
            out.append((pg.get("pageLabel") or pg.get("page"), clean_html(sn.get("text", "").replace("<br/>", " "))
                        .replace("­", ""), sn.get("openURL") or pg.get("openURL")))
    return out


def search(http, query, *, years=None, place=None, limit=20):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    if years and (years[0] or years[1]):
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
                sn = _snippets(http, d["docId"], q)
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
                   "places": d.get("places"), "total": data.get("totalHits"), "query": q}))
    return hits


def fetch_text(http, hit):
    """OCR snippets of the issue (page number + text around each hit, up to ~10)."""
    doc_id = hit.extra.get("docId")
    if not doc_id:
        return ""
    sn = _snippets(http, doc_id, hit.extra.get("query") or hit.query)
    return "\n\n".join(f"[page {p}] {t}\n{u}" for p, t, u in sn)
