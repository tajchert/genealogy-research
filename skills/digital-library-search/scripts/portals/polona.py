"""Polona (Biblioteka Narodowa) — reference adapter, shared by the side skills (keep copies identical).

photo mode:     metadata search (POST /api/search-service/search/simple) limited to postcards,
                photographs and graphics that are online (copyright=false).
newspaper mode: full-text (OCR) search inside periodicals
                (POST /api/search-service/fulltext/polona/fulltext/{page}/{size}); one hit = one page,
                with OCR context; fetch_text() returns the page's OCR text
                (GET /api/search-service/fulltext/polona/fulltext/content/single/{objectId}/{contentId}).
library mode:   the same full-text search over books ("Książki"), periodicals, leaflets, articles and manuscripts,
                or only the categories of `types` (shared vocabulary: book, periodical, newspaper, article,
                manuscript, map, photo, archive, other). Checked Dec 2026: "Kowalski" 35 994 pages in books,
                297 997 in periodicals. extra["type"] is the vocabulary word, extra["category"] Polona's own.
Found by logging the SPA's XHR and its API client (checked Dec 2026). Full-text query syntax: words are
ANDed (searchOperator), "quoted phrases" and trailing wildcards (Kowalsk*) work, no OR operator;
matching is stemmed (Kowalskiego also finds Kowalski/Kowalska).

Advanced search (newspaper mode, compile_query; proved live Dec 2026, totals of the full-text API):
  "Stanisław Wróbel" phrase 401 vs words ANDed 247 388; Wróbel -Stanisław 32 045 vs Wróbel 46 822;
  Wróbl* 167 672; Wróbel Siedlce (AND) 18 266; searchOperator=OR "Wróbel Wróblewski" 113 751 (one OR
  group of bare words only: OR of phrases, "|" and parentheses return 0); dates 1925-03-01..31 -> 30,
  1925-03-10..12 -> 2 (day precision); fieldQueries title "Gazeta Świąteczna" -> 185 (only that title;
  two titles are ORed: + "Nowa Reforma" 610 -> 795); publishPlace Siedlce -> 72; language niemiecki
  -> 1 331; sort OLDEST / NEWEST reorder (1743 first / 2026 first). Not supported: "a b"~5 proximity
  (~5 is read as a word: 312 < 401), fuzzy (Wróbel~ = Wróbel), +required, region.
Field names come from GET /api/search-service/search/advanced-form (fulltextSearchAdditionalCriteria).
"""
import urllib.parse

from portal_common import Hit, clean_html, common_stem, date_bounds, fold

API = "https://polona.pl/api/search-service"
PORTAL = {
    "id": "polona", "name": "Polona (Biblioteka Narodowa)", "kinds": ["photo", "newspaper", "library"],
    "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON API (metadata + full-text OCR search, page text), ~1 s per call",
    "manual_url": "https://polona.pl/objects?searchLike={q}&copyright=false",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "not", "wildcard", "date_day", "date_year", "title", "pub_place", "language",
                     "sort"},
}
PHOTO_CATEGORIES = ["Pocztówki", "Fotografia", "Grafika i Rysunek"]
NEWS_CATEGORIES = ["Czasopisma", "Prasa"]
LIBRARY_CATEGORIES = ["Książki", "Czasopisma", "Prasa", "Druki ulotne", "Artykuły", "Rękopisy"]
TYPE_CATEGORIES = {"book": ["Książki"], "newspaper": NEWS_CATEGORIES, "periodical": NEWS_CATEGORIES,
                   "article": ["Artykuły"], "manuscript": ["Rękopisy"], "map": ["Mapy i Atlasy"],
                   "photo": ["Fotografia", "Pocztówki", "Grafika i Rysunek"], "archive": ["Druki ulotne"],
                   "other": ["Druki ulotne"]}
CATEGORY_TYPE = {"Książki": "book", "Czasopisma": "periodical", "Prasa": "newspaper", "Artykuły": "article",
                 "Rękopisy": "manuscript", "Mapy i Atlasy": "map", "Fotografia": "photo", "Pocztówki": "photo",
                 "Grafika i Rysunek": "photo", "Druki ulotne": "other"}


def _filters(categories, years):
    f = {"keywordFilters": {"copyright": ["false"], "category": categories}, "temporalFilters": None}
    if years and (years[0] or years[1]):
        f["temporalFilters"] = {"dates": {"startRange": f"{years[0] or 1000}-01-01",
                                          "endRange": f"{years[1] or 2100}-12-31"}}
    return f


SORTS = {"relevance": "RELEVANCE", "date_asc": "OLDEST", "date_desc": "NEWEST"}
LANGS = {"pl": "polski", "de": "niemiecki", "en": "angielski", "fr": "francuski", "ru": "rosyjski",
         "la": "łaciński", "yi": "jidysz", "uk": "ukraiński", "it": "włoski", "cs": "czeski", "es": "hiszpański",
         "he": "hebrajski", "lt": "litewski", "be": "białoruski", "el": "grecki", "sk": "słowacki",
         "sv": "szwedzki", "nl": "niderlandzki", "pt": "portugalski", "hu": "węgierski"}


def _categories(mode, types=None):
    """Polona categories of a full-text search: the types asked for, else what the mode covers."""
    types = [t.strip() for t in types.split(",")] if isinstance(types, str) else list(types or [])
    unknown = [t for t in types if t and t not in TYPE_CATEGORIES]
    if unknown:
        raise ValueError(f"unknown type(s): {', '.join(unknown)}; use {', '.join(TYPE_CATEGORIES)}")
    cats = list(dict.fromkeys(c for t in types if t for c in TYPE_CATEGORIES[t]))
    return cats or (LIBRARY_CATEGORIES if mode == "library" else NEWS_CATEGORIES)


def compile_query(q, mode="newspaper", types=None):
    """Query -> full-text search request (newspaper and library mode): words ANDed, "phrases", -exclusions, Kowalsk*
    wildcards; one any-group alone -> searchOperator OR; any-group next to other terms -> shared-stem
    wildcard (Wrób*) and post-filtered; near -> words ANDed and post-filtered; titles / place of
    publication -> fieldQueries; dates (day precision), language -> filters; sort RELEVANCE/OLDEST/NEWEST."""
    uns, words, op = set(), list(q.all), "AND"
    for terms, _ in q.near:
        words += terms
        uns.add("near")
    if q.fuzzy:
        uns.add("fuzzy")
    if q.region:
        uns.add("region")
    groups = [g for g in q.any if g]
    if len(groups) == 1 and not (words or q.phrases or q.place):
        words, op = list(groups[0]), "OR" if len(groups[0]) > 1 else "AND"
    else:
        for g in groups:
            stem = common_stem(g)
            if stem:
                words.append(stem)
            if len(g) > 1:
                uns.add("group")
    if q.place and fold(q.place) not in fold(" ".join(words + q.phrases)):
        words.append(q.place)
    parts = [f'"{p}"' for p in q.phrases] + [f'"{w}"' if " " in w else w for w in words]
    text = q.raw or " ".join(list(dict.fromkeys(parts)) + [f"-{x}" for x in q.exclude])
    cats = _categories(mode, types)
    kf = {"copyright": ["false"], "category": cats}
    if q.language:
        lang = LANGS.get(q.language.lower(), q.language if q.language in LANGS.values() else "")
        if lang:
            kf["language"] = [lang]
        else:
            uns.add("language")
    lo, hi = date_bounds(q)
    body = {"searchOperator": op, "filters": {"keywordFilters": kf, "temporalFilters": {
        "dates": {"startRange": lo or "1000-01-01", "endRange": hi or "2100-12-31"}} if lo or hi else None}}
    fields = {}
    if q.titles:
        fields["title"] = [{"mode": "AND", "query": t} for t in q.titles]
    if q.pub_place:
        fields["publishPlace"] = [{"mode": "AND", "query": q.pub_place}]
    if fields:
        body["fieldQueries"] = fields
    sort = SORTS.get(q.sort, "RELEVANCE")
    url = [("searchTab", "fulltext"), ("fulltextQuery", text), ("fulltextMode", op), ("copyright", "false"),
           ("sort", sort)] + [("dates.startRange", lo)] * bool(lo) + [("dates.endRange", hi)] * bool(hi)
    url += [("language", v) for v in kf.get("language", [])] + [("category", c) for c in cats]
    return {"query": text, "params": {"query": text, "sort": sort}, "body": body,
            "unsupported": sorted(uns), "url": "https://polona.pl/objects?" + urllib.parse.urlencode(url)}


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


def search(http, query, *, years=None, place=None, limit=20, mode="photo", q=None, types=None):
    """mode "photo" (metadata), "newspaper" or "library" (full text); types (shared vocabulary) means full text."""
    size = max(1, min(limit, 100))
    if mode in ("newspaper", "library") or types:
        if q is not None:       # advanced Query: send exactly what compile_query says
            c = compile_query(q, mode=mode, types=types)
            body, params = c["body"], c["params"]
        else:
            text = f"{query} {place}" if place and place.lower() not in query.lower() else query
            body = {"searchOperator": "AND", "filters": _filters(_categories(mode, types), years)}
            params = {"query": text, "sort": "RELEVANCE"}
        q = params["query"]
        data = http.post_json(f"{API}/fulltext/polona/fulltext/0/{size}", body, params=params)
        hits = []
        for h in data.get("hits", [])[:limit]:
            c = _common(h, q)
            pn = int(h.get("pageNumber") or 0)
            kind, more = "newspaper-page", {}
            if mode != "newspaper" or types:       # several categories: say what each hit is
                cat = ((h.get("attributes", {}).get("documentTypes") or {}).get("stringArrValues") or [""])[0]
                dt = CATEGORY_TYPE.get(cat, "other")
                kind = {"newspaper": "newspaper-page", "periodical": "newspaper-page", "article": "article",
                        "photo": "photo"}.get(dt, "other")
                more = {"type": dt, "category": cat}
            hits.append(Hit(
                url=f"https://polona.pl/item-view/{h['objectId']}?page={pn}", kind=kind,
                snippet=" … ".join(clean_html(x) for x in (h.get("highlights") or [])[:3]),
                page=f"scan {pn + 1}",
                extra={"objectId": h["objectId"], "contentId": h.get("contentId"), "pageIndex": pn,
                       "total": data.get("totalElements"), **more}, **c))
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
    """OCR text of the hit page (full-text hits only: newspaper and library mode)."""
    oid, cid = hit.extra.get("objectId"), hit.extra.get("contentId")
    if not (oid and cid):
        return ""
    return http.get_text(f"{API}/fulltext/polona/fulltext/content/single/"
                         f"{urllib.parse.quote(oid)}/{urllib.parse.quote(cid)}")
