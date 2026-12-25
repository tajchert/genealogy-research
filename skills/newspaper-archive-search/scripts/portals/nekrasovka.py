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
No OR, so an any-group of forms with no shared stem is FANNED OUT: one request per form (at most MAX_FANOUT = 4),
results merged round-robin and de-duplicated. A null or missing OCR text is empty text; a response that is not the
documented shape raises FetchError (the runner reports the portal as failed, it never crashes).
"""
import re
import urllib.parse
from itertools import zip_longest

from portal_common import FEATURES, FetchError, Hit, clean_html, common_stem, date_bounds, query_features

SITE = "https://electro.nekrasovka.ru"
API = "https://api.electro.nekrasovka.ru/api"
PORTAL = {
    "id": "nekrasovka", "name": "Elektronekrasovka (Nekrasov Library, Moscow)", "kinds": ["newspaper"],
    "regions": ["ru", "ua", "by", "pl", "lt"], "needs": "api", "key_env": None,
    "about": "Moscow library: Russian and Soviet papers, journals, books 1564-2017",
    "status": "checked Dec 2026: open JSON API, 0.3-1.5 s, OCR full text per page (no snippet); fetch_text works",
    "manual_url": "https://electro.nekrasovka.ru/books?query={q}&order=book_create,desc&page=1",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 3},
    "capabilities": {"wildcard", "date_year", "sort", "language"},
}
ISO3 = {"ru": "rus", "pl": "pol", "uk": "ukr", "en": "eng", "de": "ger", "fr": "fre", "be": "bel", "lt": "lit",
        "la": "lat", "it": "ita", "es": "spa", "cs": "cze", "yi": "yid", "he": "heb"}
MAX_FANOUT = 4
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


def _texts(q):
    """Request texts for q: one, or one per form of the first any-group that has no shared-stem wildcard."""
    if q.raw:
        return [q.raw]
    words = list(q.all) + [w for p in q.phrases for w in p.split()] + [w for ts, _ in q.near for t in ts for w in t.split()]
    slots, fan = list(words), None
    for g in (g for g in q.any if g):
        stem = g[0] if len(g) == 1 else common_stem(g)
        if stem:
            slots.append(stem)
        elif fan is None:
            fan = g[:MAX_FANOUT]
            slots.append(None)
        else:
            slots.append(g[0])
    out = []
    for form in (fan or [None]):
        ws = [form if w is None else w for w in slots]
        if q.place and q.place.lower() not in " ".join(ws + (fan or [])).lower():
            ws.append(q.place)
        out.append(" ".join(dict.fromkeys(w for t in ws for w in t.split())))
    return list(dict.fromkeys(out))


def compile_query(q):
    """Query -> POST body. The engine ANDs words: terms, phrase words, the place and, per any-group, a shared-stem
    wildcard (or the first form); a group without a shared stem is fanned out into one request per form (`variants`,
    at most MAX_FANOUT; `body`/`query` are the first). date_from/date_to (whole years), language and sort go to
    filters. Phrase, OR groups, NOT, near, fuzzy, day dates, title, region are post-filtered."""
    uns = query_features(q) - {"wildcard", "date_year", "sort", "language"}
    variants = _texts(q)
    text = variants[0]
    lo, hi = date_bounds(q)
    years = (int(lo[:4]) if lo else None, int(hi[:4]) if hi else None)
    body = _body(text, years, q.language, q.sort)
    url = PORTAL["manual_url"].format(q=urllib.parse.quote(text))
    if lo or hi:
        url += "&dates=" + f"{years[0] or 1564},{years[1] or 2026}"
    return {"query": text, "body": body, "params": body, "variants": variants,
            "bodies": [_body(t, years, q.language, q.sort) for t in variants],
            "unsupported": sorted(uns, key=FEATURES.index), "url": url}


def _items(resp, url):
    """The documented response['items'] list, or FetchError when the shape is something else."""
    if not isinstance(resp, dict) or not isinstance(resp.get("response"), dict):
        raise FetchError(url, "unexpected response shape (no 'response' object)")
    items = resp["response"].get("items")
    if items is None:
        items = []
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise FetchError(url, "unexpected response shape ('items' is not a list of objects)")
    return resp["response"], items


def _hit(it, body, total):
    m = _ID.search(it.get("url") or "")
    if not m:
        return None
    bid, pg = m.group(1), m.group(2) or ""
    crumbs = [c for c in (it.get("breadcrumbs") or []) if c]
    periodical = bool(crumbs and crumbs[0].get("url") == "/editions")
    kind = {"visuals": "photo"}.get(it.get("type"), "newspaper-page" if periodical and pg else "issue"
                                    if periodical else "other")
    ed = it.get("edition") or {}
    title = re.sub(r"\s+", " ", clean_html(it.get("title") or "")).strip()
    return Hit(
        portal="nekrasovka", query=body["query"], title=title[:200], url=SITE + it["url"],
        date=str(it.get("year") or ""), kind=kind, page=pg,
        image_url=API + it["image"] if it.get("image") else "", holder="Nekrasov Library, Moscow",
        signature=f"books/{bid}" + (f"/pages/{pg}" if pg else ""),
        extra={"book_id": bid, "type": it.get("type"), "edition": ed.get("title", ""), "total": total,
               "section": " / ".join(c.get("title", "") for c in crumbs if c.get("title"))})


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        bodies = compile_query(q)["bodies"]
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        text = re.sub(r'["()]', " ", text)
        bodies = [_body(" ".join(text.split()), years)]
    url, lists = f"{API}/search/books", []
    for body in bodies:
        body = dict(body, limit=min(max(limit, 1), 50), offset=0)
        resp, items = _items(http.post_json(url, body), url)
        try:
            lists.append([h for h in (_hit(it, body, resp.get("items_count")) for it in items) if h])
        except (AttributeError, TypeError, KeyError) as e:
            raise FetchError(url, f"unexpected item shape ({type(e).__name__}: {e})")
    hits, seen = [], set()
    for row in zip_longest(*lists):                       # round-robin: every form is represented
        for h in row:
            if h and h.url not in seen:
                seen.add(h.url)
                hits.append(h)
    return hits[:limit]


def fetch_text(http, hit):
    """OCR text of the hit page (the API serves it as HTML with <br />)."""
    bid, pg = hit.extra.get("book_id"), hit.page
    if not (bid and pg):
        return ""
    url = f"{API}/books/{bid}/pages"
    try:
        offset = int(pg) - 1
    except ValueError:
        return ""
    data = http.get_json(url, params={"limit": 1, "offset": offset})
    _resp, items = _items(data, url)
    text = items[0].get("text") if items else ""
    if text is None:
        text = ""
    if not isinstance(text, str):
        raise FetchError(url, "unexpected response shape ('text' is not a string)")
    return re.sub(r"[ \t]+", " ", clean_html(re.sub(r"<br\s*/?>", "\n", text))).strip()
