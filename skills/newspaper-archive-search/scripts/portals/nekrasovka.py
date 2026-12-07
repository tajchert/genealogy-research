"""Elektronekrasovka (Nekrasov Library, Moscow): digitised Russian/Soviet newspapers, journals, books 1564-2017,
full-text (OCR) search over every page, plus the Izoteka picture collection.

Open JSON API behind the React SPA (found by logging its XHR, checked Dec 2026):
  POST https://api.electro.nekrasovka.ru/api/search/books
       {"query": "...", "filter": [{"type": "dates", "value": ["1900", "1939"]}, {"type": "languages", "value": ["rus"]}],
        "order": {"type": "book_create" | "book_year", "value": "asc" | "desc"}, "limit": 12, "offset": 0, "common_type": ""}
  -> {"response": {"items": [{"type": "pages" | "visuals" | "editions" | ..., "title", "year", "url": "/books/<id>/pages/<n>",
     "edition": {...}, "breadcrumbs": [...]}], "items_count": N}}
Each hit is one OCR page (or one picture/issue); the API returns no OCR snippet. fetch_text reads the page text:
  GET /api/books/<id>/pages?limit=1&offset=<n-1> -> items[0].text
Behaviour proved live Dec 2026 ("Седлец": 227 hits): all words are ANDed ("Седлец Варшава" 3; quotes change nothing;
AND/OR/NOT/-/| are taken as words and give 0), so phrase, boolean, group, not and near are NOT declared and stay
post-filtered. Declared: wildcard (Седле* 3657; the * is a prefix match), date_year (filter dates 1900-1939: 23),
sort (book_year asc/desc re-orders; there is no relevance order, default is date added), language (ISO 639-2 codes:
Варшава pol 2, eng 21, ukr 5, ger 0). Date filter works on whole years only.
PRE-1918 ORTHOGRAPHY: the OCR keeps the old spelling, so send both forms ("Сѣдлецъ" 36 hits, "Седлец" 227, "Седльце" 16).
"""
import re
import urllib.parse

from portal_common import FEATURES, Hit, clean_html, date_bounds, query_features

SITE = "https://electro.nekrasovka.ru"
API = "https://api.electro.nekrasovka.ru/api"
PORTAL = {
    "id": "nekrasovka", "name": "Elektronekrasovka (Nekrasov Library, Moscow)", "kinds": ["newspaper"],
    "regions": ["ru", "ua", "by", "pl", "lt"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON API, 0.3-1.5 s, OCR full text per page (no snippet); fetch_text works",
    "manual_url": "https://electro.nekrasovka.ru/books?query={q}&order=book_create,desc&page=1",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 3},
    "capabilities": {"wildcard", "date_year", "sort", "language"},
}
ISO3 = {"ru": "rus", "pl": "pol", "uk": "ukr", "en": "eng", "de": "ger", "fr": "fre", "be": "bel", "lt": "lit",
        "la": "lat", "it": "ita", "es": "spa", "cs": "cze", "yi": "yid", "he": "heb"}
_ID = re.compile(r"/books/(\d+)(?:/pages/(\d+))?")


def _year(s):
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", s or "")
    return int(m.group(1)) if m else None


def _body(text, years=None, language="", sort="relevance", limit=12, offset=0):
    filt = []
    if years and (years[0] or years[1]):
        filt.append({"type": "dates", "value": [str(years[0] or 1564), str(years[1] or 2026)]})
    if language:
        filt.append({"type": "languages", "value": [ISO3.get(language.lower(), language.lower())]})
    order = {"date_asc": ("book_year", "asc"), "date_desc": ("book_year", "desc")}.get(sort, ("book_create", "desc"))
    return {"query": text, "filter": filt, "order": {"type": order[0], "value": order[1]}, "limit": limit,
            "offset": offset, "common_type": ""}


def compile_query(q):
    """Query -> POST body. The engine ANDs words: terms, phrase words, the first form of every any-group (or a
    shared-stem wildcard when the forms share a prefix) and the place are sent; date_from/date_to (whole years),
    language and sort go to filters. Phrase, OR groups, NOT, near, fuzzy, day dates, title, place, region are
    post-filtered."""
    from portal_common import common_stem
    uns = query_features(q) - {"wildcard", "date_year", "sort", "language"}
    words = list(q.all) + [w for p in q.phrases for w in p.split()] + [w for ts, _ in q.near for t in ts for w in t.split()]
    for g in (g for g in q.any if g):
        words.append(g[0] if len(g) == 1 else (common_stem(g) or g[0]))
    if q.place and q.place.lower() not in " ".join(words).lower():
        words.append(q.place)
    text = q.raw or " ".join(dict.fromkeys(w for t in words for w in t.split()))
    lo, hi = date_bounds(q)
    years = (int(lo[:4]) if lo else None, int(hi[:4]) if hi else None)
    body = _body(text, years, q.language, q.sort)
    url = PORTAL["manual_url"].format(q=urllib.parse.quote(text))
    if lo or hi:
        url += "&dates=" + f"{years[0] or 1564},{years[1] or 2026}"
    return {"query": text, "body": body, "params": body, "unsupported": sorted(uns, key=FEATURES.index), "url": url}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        text, body = c["query"], c["body"]
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        text = re.sub(r'["()]', " ", text)
        body = _body(" ".join(text.split()), years)
    body = dict(body, limit=min(max(limit, 1), 50), offset=0)
    resp = http.post_json(f"{API}/search/books", body).get("response") or {}
    hits = []
    for it in resp.get("items") or []:
        m = _ID.search(it.get("url") or "")
        if not m:
            continue
        bid, pg = m.group(1), m.group(2) or ""
        crumbs = [c for c in (it.get("breadcrumbs") or []) if c]
        periodical = bool(crumbs and crumbs[0].get("url") == "/editions")
        kind = {"visuals": "photo"}.get(it.get("type"), "newspaper-page" if periodical and pg else "issue"
                                        if periodical else "other")
        ed = it.get("edition") or {}
        title = re.sub(r"\s+", " ", clean_html(it.get("title") or "")).strip()
        hits.append(Hit(
            portal="nekrasovka", query=body["query"], title=title[:200], url=SITE + it["url"],
            date=str(it.get("year") or ""), kind=kind, page=pg,
            image_url=API + it["image"] if it.get("image") else "", holder="Nekrasov Library, Moscow",
            signature=f"books/{bid}" + (f"/pages/{pg}" if pg else ""),
            extra={"book_id": bid, "type": it.get("type"), "edition": ed.get("title", ""), "total": resp.get("items_count"),
                   "section": " / ".join(c.get("title", "") for c in crumbs if c.get("title"))}))
        if len(hits) >= limit:
            break
    return hits


def fetch_text(http, hit):
    """OCR text of the hit page (the API serves it as HTML with <br />)."""
    bid, pg = hit.extra.get("book_id"), hit.page
    if not (bid and pg):
        return ""
    data = http.get_json(f"{API}/books/{bid}/pages", params={"limit": 1, "offset": int(pg) - 1})
    items = (data.get("response") or {}).get("items") or []
    text = items[0].get("text", "") if items else ""
    return re.sub(r"[ \t]+", " ", clean_html(re.sub(r"<br\s*/?>", "\n", text))).strip()
