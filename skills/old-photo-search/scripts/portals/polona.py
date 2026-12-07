"""Polona (Biblioteka Narodowa) — reference adapter, shared by both skills (keep copies identical).

photo mode:     metadata search (POST /api/search-service/search/simple) limited to postcards,
                photographs and graphics that are online (copyright=false).
newspaper mode: full-text (OCR) search inside periodicals
                (POST /api/search-service/fulltext/polona/fulltext/{page}/{size}); one hit = one page,
                with OCR context; fetch_text() returns the page's OCR text
                (GET /api/search-service/fulltext/polona/fulltext/content/single/{objectId}/{contentId}).
Found by logging the SPA's XHR and its API client (checked Dec 2026). Full-text query syntax: words are
ANDed (searchOperator), "quoted phrases" and trailing wildcards (Kowalsk*) work, no OR operator;
matching is stemmed (Kowalskiego also finds Kowalski/Kowalska).
"""
import urllib.parse

from portal_common import Hit, clean_html

API = "https://polona.pl/api/search-service"
PORTAL = {
    "id": "polona", "name": "Polona (Biblioteka Narodowa)", "kinds": ["photo", "newspaper"],
    "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON API (metadata + full-text OCR search, page text), ~1 s per call",
    "manual_url": "https://polona.pl/objects?searchLike={q}&copyright=false",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}
PHOTO_CATEGORIES = ["Pocztówki", "Fotografia", "Grafika i Rysunek"]
NEWS_CATEGORIES = ["Czasopisma", "Prasa"]


def _filters(categories, years):
    f = {"keywordFilters": {"copyright": ["false"], "category": categories}, "temporalFilters": None}
    if years and (years[0] or years[1]):
        f["temporalFilters"] = {"dates": {"startRange": f"{years[0] or 1000}-01-01",
                                          "endRange": f"{years[1] or 2100}-12-31"}}
    return f


def _vals(hit, group, name):
    return (hit.get(group, {}).get(name) or {}).get("values") or []


def _attr(hit, name):
    a = hit.get("attributes", {}).get(name) or {}
    return a.get("stringValue") or a.get("stringArrValues") or a.get("boolValue")


def _common(hit, query):
    oid = hit["objectId"]
    title = " ".join(_vals(hit, "basicFields", "title")) or "(untitled)"
    date = (_vals(hit, "basicFields", "dateDescriptive") or _vals(hit, "hiddenFields", "date") or [""])[0]
    thumb = _attr(hit, "thumbnail") or hit.get("resourceUrl") or ""
    holder = _attr(hit, "instanceName") or (_vals(hit, "expandedFields", "sourceMeta") or [""])[0]
    return {
        "portal": "polona", "query": query, "title": title, "date": date,
        "image_url": f"https://polona.pl/api{thumb}" if thumb.startswith("/") else thumb,
        "iiif_manifest": f"{API}/search/iiif/{oid}/manifest.json",
        "holder": holder, "signature": "; ".join(_vals(hit, "expandedFields", "callNumber")),
        "rights": _attr(hit, "licenseName") or ("public domain" if any(
            "Domena Publiczna" in r for r in _vals(hit, "expandedFields", "rights")) else ""),
    }


def search(http, query, *, years=None, place=None, limit=20, mode="photo"):
    size = max(1, min(limit, 100))
    if mode == "newspaper":
        q = f"{query} {place}" if place and place.lower() not in query.lower() else query
        body = {"searchOperator": "AND", "filters": _filters(NEWS_CATEGORIES, years)}
        data = http.post_json(f"{API}/fulltext/polona/fulltext/0/{size}", body,
                              params={"query": q, "sort": "RELEVANCE"})
        hits = []
        for h in data.get("hits", [])[:limit]:
            c = _common(h, q)
            pn = int(h.get("pageNumber") or 0)
            hits.append(Hit(
                url=f"https://polona.pl/item-view/{h['objectId']}?page={pn}", kind="newspaper-page",
                snippet=" … ".join(clean_html(x) for x in (h.get("highlights") or [])[:3]),
                page=f"scan {pn + 1}",
                extra={"objectId": h["objectId"], "contentId": h.get("contentId"), "pageIndex": pn,
                       "total": data.get("totalElements")}, **c))
        return hits
    data = http.post_json(f"{API}/search/simple", _filters(PHOTO_CATEGORIES, years),
                          params={"query": query, "page": 0, "pageSize": size, "sort": "RELEVANCE"})
    hits = []
    for h in data.get("hits", [])[:limit]:
        c = _common(h, query)
        genre = " ".join(_vals(h, "expandedFields", "metatype")).lower()
        kind = "postcard" if "pocztówk" in genre else "photo" if "fotogra" in genre else "other"
        desc = [", ".join(_vals(h, "expandedFields", "keywords")), " ".join(_vals(h, "expandedFields", "imprint")),
                " ".join(_vals(h, "expandedFields", "physicalDescription"))]
        hits.append(Hit(url=f"https://polona.pl/item-view/{h['objectId']}?page=0", kind=kind,
                        snippet=" · ".join(x for x in desc if x),
                        extra={"objectId": h["objectId"], "genre": genre,
                               "total": data.get("totalElements")}, **c))
    return hits


def fetch_text(http, hit):
    """OCR text of the hit page (newspaper mode hits only)."""
    oid, cid = hit.extra.get("objectId"), hit.extra.get("contentId")
    if not (oid and cid):
        return ""
    return http.get_text(f"{API}/fulltext/polona/fulltext/content/single/"
                         f"{urllib.parse.quote(oid)}/{urllib.parse.quote(cid)}")
