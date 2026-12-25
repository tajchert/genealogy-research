"""Utah Digital Newspapers (University of Utah): open Solr JSON API, no key (checked Dec 2026).

GET https://api.lib.utah.edu/udn/v1/docs/search/{query}?limit=1..100&start=N&sort=date|asc
Spec: https://api.lib.utah.edu/udn/v1/udn-v1.yaml. The query is a path segment and must be URL-encoded TWICE
(spaces give HTTP 500 otherwise). Docs are pages and indexed articles (type: article, birth, death, wedding,
advertisement ...) with OCR text.

Measured: Kowalski 2555, Nowak 4195, "Kowalski Nowak" 6742, AND 8, NOT 2547, (Kowalski OR Nowak) AND John 4130,
phrase "John Kowalski" 28, phrase~5 65, Kowalsk* 3071, Kowalski~1 2829 (21 s), nonsense 0.
Traps: the default operator is OR (John Kowalski unquoted: 4.9 million); Łukasiewicz 0 vs Lukasiewicz 253
(always strip diacritics); any "field:" syntax gives HTTP 500; fq= and year= are silently ignored.
There is no date filter: results are sorted by date and the first one in range is found by bisection on start.
The website itself shows a bot check (Anubis); the API host has no robots.txt. Never touch the website from here.
"""
import re
import urllib.parse

from portal_common import FEATURES, FetchError, Hit, date_bounds, fold, query_features

API = "https://api.lib.utah.edu/udn/v1/docs/"
PORTAL = {
    "id": "udn", "name": "Utah Digital Newspapers", "kinds": ["newspaper"], "regions": ["us-ut"],
    "needs": "api", "key_env": None,
    "about": "Utah press, pages and articles",
    "status": "checked Dec 2026: open JSON API with OCR text; dates by bisection; manual URL not seen working",
    "manual_url": "https://newspapers.lib.utah.edu/search?q={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "near", "fuzzy", "date_year", "date_day",
                     "sort"},
}
_TEXT = {}


def _term(t):
    t = fold_keep(t)
    t = re.sub(r'["():~\[\]{}\\/^!]', " ", t).strip().lstrip("-+")
    return f'"{t}"' if " " in t else t


def fold_keep(t):
    """ASCII spelling (the index stores no diacritics), keeping case and wildcards."""
    return "".join(c.upper() if o.isupper() else c for o, c in zip(t, fold(t))) if len(fold(t)) == len(t) else fold(t)


def compile_query(q):
    """Explicit AND everywhere; OR groups in parentheses, phrases quoted, NOT, "a b"~N, word~1 for fuzzy.
    Diacritics are stripped. Dates and newest/oldest order are applied by search(). "fuzzy" is reported when some
    term cannot take ~1 (phrase, proximity, wildcard, raw). Exclusions alone give an empty query (refused)."""
    uns = set()

    def fz(t):
        word = _term(t)
        if not q.fuzzy:
            return word
        if re.search(r'[*?" ]', word):
            uns.add("fuzzy")
            return word
        return f"{word}~1"

    parts = [fz(t) for t in q.all]
    parts += [fz(p) for p in q.phrases]
    for g in [g for g in q.any if g]:
        forms = list(dict.fromkeys(fz(t) for t in g))
        parts.append(f"({' OR '.join(forms)})" if len(forms) > 1 else forms[0])
    for terms, dist in q.near:
        words = " ".join(_term(t).strip('"') for t in terms)
        parts.append(f'"{words}"~{dist}')
        if q.fuzzy:
            uns.add("fuzzy")
    if q.place:
        parts.append(fz(q.place))
    if q.raw:
        parts = [q.raw]
        if q.fuzzy:
            uns.add("fuzzy")
    text = " AND ".join(p for p in parts if p)
    if text:
        text += "".join(f" AND NOT {_term(t)}" for t in q.exclude)
    elif q.exclude:
        uns.add("not")
    for feat, v in (("title", q.titles), ("pub_place", q.pub_place), ("language", q.language),
                    ("region", q.region)):
        if v:
            uns.add(feat)
    lo, hi = date_bounds(q)
    params = {"query": text}
    if lo or hi:
        params["dates"] = [lo, hi]
    if q.sort in ("date_asc", "date_desc"):
        params["sort"] = q.sort
    return {"query": text, "params": params, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def _get(http, text, limit, start=0, sort=""):
    url = API + "search/" + urllib.parse.quote(urllib.parse.quote(text, safe=""), safe="") + f"?limit={limit}"
    if start:
        url += f"&start={start}"
    if sort:
        url += f"&sort={sort}"
    data = http.get_json(url)
    try:
        return data["docs"], int(data["numFound"])
    except (KeyError, TypeError, ValueError):
        raise FetchError(url, "unexpected response (no numFound/docs)")


def _day(doc):
    return str(doc.get("date", ""))[:10]


def _from_string(query):
    """Plain query text -> the API's syntax: AND unless the text has operators, -word is AND NOT word."""
    tokens = re.findall(r'-?"[^"]+"|[^\s"]+', query)
    if any(t in ("AND", "OR", "NOT") for t in tokens):
        text = re.sub(r'(?:\s+AND)?(^|\s+)-(?=[\w"])', r"\1AND NOT ", fold_keep(query))
        text = re.sub(r"\bNOT AND NOT\b", "NOT", text)
        return "" if text.startswith("AND NOT") else text
    words = [_term(t.strip('"')) for t in tokens if not t.startswith("-")]
    excluded = [_term(t[1:].strip('"')) for t in tokens if t.startswith("-") and len(t) > 1]
    text = " AND ".join(words)
    return text + "".join(f" AND NOT {t}" for t in excluded) if text else ""


def search(http, query, *, years=None, place=None, limit=20, q=None):
    lo = hi = order = ""
    if q is not None:
        c = compile_query(q)
        text = query = c["query"]
        lo, hi = c["params"].get("dates", ["", ""])
        order = c["params"].get("sort", "")
    else:
        text = _from_string(query)
        if text and place and fold(place) not in fold(text):
            text += f" AND {_term(place)}"
        if years:
            lo = f"{years[0]}-01-01" if years[0] else ""
            hi = f"{years[1]}-12-31" if years[1] else ""
    if not text:
        raise FetchError(API, "no search word left (excluded words alone cannot be searched)")
    n = min(max(limit, 1), 100)
    desc = order == "date_desc"
    sort = "date|desc" if desc else "date|asc" if (order or lo or hi) else ""
    bound = (hi if desc else lo)                        # first day wanted, in sort order

    def before(doc):                                    # doc still comes before the wanted range
        return bool(bound) and (_day(doc) > bound if desc else _day(doc) < bound)

    def past(doc):                                      # doc is already beyond the wanted range
        if desc:
            return bool(lo) and _day(doc) < lo
        return bool(sort and hi) and _day(doc) > hi

    page, total = _get(http, text, n, 0, sort)
    if total and not page:
        raise FetchError(API, f"numFound={total} but no docs")
    offset = 0
    if page and before(page[-1]):                       # range starts further on: bisect on start
        low, high = len(page), total                    # docs[<low] are before; answer is in [low, high]
        while high - low > n:
            mid = (low + high) // 2
            probe, _ = _get(http, text, 1, mid, sort)
            if not probe:
                raise FetchError(API, f"empty page at start={mid} of {total}")
            low, high = (mid + 1, high) if before(probe[0]) else (low, mid)
        offset, page = low, []
        if offset < total:
            page, _ = _get(http, text, n, offset, sort)
            if not page:
                raise FetchError(API, f"empty page at start={offset} of {total}")
    docs, extra_pages = [], limit // n + 3
    while page:
        docs += [d for d in page if not before(d) and not past(d)]
        offset += len(page)
        if len(docs) >= limit or past(page[-1]) or offset >= total:
            break
        if not extra_pages:
            if not docs:
                raise FetchError(API, f"date range not reached after {offset} of {total} results")
            http.note(f"stopped at result {offset} of {total}: more may be in the date range")
            break
        extra_pages -= 1
        page, _ = _get(http, text, n, offset, sort)
        if not page:
            raise FetchError(API, f"empty page at start={offset} of {total}")
    hits = []
    terms = [t.strip('"') for t in re.findall(r'"[^"]+"|[\w*?]+', text) if t not in ("AND", "OR", "NOT")]
    for d in docs:
        day = _day(d)
        url = f"https://newspapers.lib.utah.edu/details?id={d.get('id')}"
        ocr = d.get("ocr") or ""
        if isinstance(ocr, list):
            ocr = " ".join(ocr)
        _TEXT[url] = ocr
        flat = re.sub(r"\s+", " ", ocr)
        low = flat.lower()
        at = next((low.find(t.rstrip("*?").lower()) for t in sorted(terms, key=len, reverse=True)
                   if t.rstrip("*?") and t.rstrip("*?").lower() in low), 0)
        head = d.get("articleTitle") or d.get("type") or ""
        paper = d.get("paper") or ""
        hits.append(Hit(portal=PORTAL["id"], query=query, title=f"{paper}: {head}" if head else paper, url=url,
                        date=day, kind="article" if d.get("type") != "page" else "newspaper-page",
                        snippet=flat[max(0, at - 130):at + 160].strip(), page=str(d.get("page") or ""),
                        image_url=d.get("thumbnail") or "",
                        extra={"id": d.get("id"), "type": d.get("type", ""), "total_all_years": total}))
        if len(hits) >= limit:
            break
    return hits


def fetch_text(http, hit):
    """OCR of the page or article (kept from the search, else /docs/id/{id})."""
    if _TEXT.get(hit.url):
        return _TEXT[hit.url]
    data = http.get_json(f"{API}id/{hit.extra['id']}")
    docs = data.get("docs") or [data]
    ocr = docs[0].get("ocr") or ""
    return " ".join(ocr) if isinstance(ocr, list) else ocr
