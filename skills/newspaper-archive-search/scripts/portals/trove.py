"""Trove (National Library of Australia) — Australian newspapers 1803-1995, article-level OCR.

Needs a free API key in TROVE_API_KEY (register at https://trove.nla.gov.au/about/create-something/using-api);
the portal is skipped with a note when it is missing. API v3: GET /v3/result?category=newspaper, key in
the X-API-KEY header (checked Dec 2026: endpoint answers 401 "No API key found" without one; response
parsing follows the v3 documentation and is covered by an offline test on a hand-written fixture only,
because no key was available when this was written). One hit = one article with headline, paper, date,
page and a snippet; fetch_text() returns the full corrected OCR text of the article.
Query: words ANDed, "phrases", wildcard * allowed.
"""
import os

from portal_common import Hit, clean_html

API = "https://api.trove.nla.gov.au/v3"
PORTAL = {
    "id": "trove", "name": "Trove (NLA, Australia)", "kinds": ["newspaper"], "regions": ["au", "world"],
    "needs": "key", "key_env": "TROVE_API_KEY",
    "status": "checked Dec 2026: v3 API needs a free key (401 without); parser untested live",
    "manual_url": "https://trove.nla.gov.au/search/category/newspapers?keyword={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}


def _headers():
    return {"X-API-KEY": os.environ.get("TROVE_API_KEY", "")}


def search(http, query, *, years=None, place=None, limit=20):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    if years and (years[0] or years[1]):
        q += f" date:[{years[0] or 1803} TO {years[1] or 1995}]"
    data = http.get_json(f"{API}/result", params={
        "q": q, "category": "newspaper", "n": max(1, min(limit, 100)), "encoding": "json",
        "sortby": "relevance"}, headers=_headers())
    hits = []
    for cat in data.get("category") or []:
        recs = cat.get("records") or {}
        total = recs.get("total")
        for a in (recs.get("article") or [])[:limit]:
            aid = str(a.get("id", ""))
            title = a.get("title") or {}
            paper = title.get("title", "") if isinstance(title, dict) else str(title)
            hits.append(Hit(
                portal="trove", query=query, kind="article", title=f"{a.get('heading') or '(no heading)'} — {paper}",
                date=a.get("date", ""), url=a.get("troveUrl") or f"https://nla.gov.au/nla.news-article{aid}",
                snippet=clean_html(a.get("snippet", "")), page=str(a.get("page", "") or ""),
                holder="National Library of Australia", rights="public domain (pre-1955) / see Trove",
                signature=f"nla.news-article{aid}", extra={"article_id": aid, "total": total}))
    return hits[:limit]


def fetch_text(http, hit):
    aid = hit.extra.get("article_id")
    if not aid:
        return ""
    data = http.get_json(f"{API}/newspaper/{aid}", params={"encoding": "json", "include": "articletext"},
                         headers=_headers())
    return clean_html(data.get("articleText") or data.get("text") or "")
