"""ePaveldas (Lithuanian Integrated Library Information System; Vilnius/Kaunas papers, Polish and Yiddish too).

Open JSON search behind the SPA (found by logging its XHR, checked Dec 2026):
  POST https://www.epaveldas.lt/vepis-api/internal/find   {"term": ..., "full": true, "includeFullText": true, ...}
`full` + `includeFullText` make it a full-text (OCR) search over periodicals, books and archive descriptions.
One hit = one object (issue / book / file); the API returns no OCR context, so the snippet stays empty and
the user must open the link (search term is highlighted in the viewer). No fetch_text: the page text is
not exposed by a public endpoint we could find. First request is often slow (up to ~15 s): retries are on.
NOTE: the portal announced its move to ekultura.lt (which answers 403 to scripts: open it in a browser).
Years are filtered client-side. Query syntax: plain words (ANDed); quotes are passed through.
"""
import re

from portal_common import Hit

API = "https://www.epaveldas.lt/vepis-api/internal/find"
PORTAL = {
    "id": "epaveldas", "name": "ePaveldas (Lithuania)", "kinds": ["newspaper"],
    "regions": ["lt", "pl", "by"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON API (full-text flag), 0.1-15 s, no OCR snippet; ekultura.lt successor blocks scripts",
    "manual_url": "https://www.epaveldas.lt/search?query={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def _year(s):
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", s or "")
    return int(m.group(1)) if m else None


def search(http, query, *, years=None, place=None, limit=20):
    term = f"{query} {place}" if place and place.lower() not in query.lower() else query
    body = {"term": term, "page": 0, "pageSize": min(100, max(limit, limit * 3 if years else limit)),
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
