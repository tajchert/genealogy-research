"""Biblioteka Nauki (ICM) - full-text search in Polish scholarly journals and books, open JSON API without a key.

POST https://bibliotekanauki.pl/api/search (the site's own API; robots.txt closes only the /search pages; checked
Dec 2026, ~0.2 s, 4 simultaneous requests answered normally). Mostly modern scholarship ABOUT the past: local history,
parish, estate and family studies, source editions. Almost nothing published before 1945. Texts are PDFs: extra["pdf"].

Proved live Dec 2026 (totalResults): bare words are ORed and AND / + are ignored, so every term is sent in quotes:
"Siedlce" "Łuków" 333 vs "Siedlce" 8 454; quoted words are still stemmed (genealogią = genealogia); -Łuków 8 146;
accents folded (Lodz = Łódź 73 620); publishedDateFrom/To 1950-1989 158; languages ["POL"] (upper case, else HTTP 500).
No wildcards, no fuzzy, no proximity, no OR group next to other terms.
"""
import re

from portal_common import Hit, date_bounds, fold

SITE = "https://bibliotekanauki.pl"
PORTAL = {
    "id": "bibliotekanauki", "name": "Biblioteka Nauki (Polish scholarly articles, full text)",
    "kinds": ["article", "book"], "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON API, full-text search, ~0.2 s; PDFs open",
    "manual_url": "https://bibliotekanauki.pl/search?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "boolean", "not", "date_year", "language", "sort"},
}
TYPES = {"article": ["ARTICLE", "CHAPTER"], "book": ["SIMPLE_BOOK", "COLLECTIVE_WORK"]}
PATHS = {"ARTICLE": "articles", "CHAPTER": "chapters", "SIMPLE_BOOK": "books", "COLLECTIVE_WORK": "books"}
LANGS = {"pl": "POL", "en": "ENG", "de": "DEU", "fr": "FRA", "ru": "RUS", "uk": "UKR", "es": "SPA", "it": "ITA",
         "cs": "CES", "la": "LAT", "lt": "LIT", "sk": "SLK", "be": "BEL"}


def _quote(t):
    return '"' + re.sub(r'["*?]', " ", t).strip() + '"'


def _body(text, y1, y2, langs, sort, limit, types=None):
    crit = {"generalSearchString": text, "openResources": False, "publicationTypes": types or [],
            "researchDataLink": False}
    if y1:
        crit["publishedDateFrom"] = str(y1)
    if y2:
        crit["publishedDateTo"] = str(y2)
    if langs:
        crit["languages"] = langs
    order = {"date_asc": ("publishedDate", "ASC"), "date_desc": ("publishedDate", "DESC")}.get(sort, ("score", "DESC"))
    return {"searchCriteria": crit, "paginationCriteria": {
        "pageNumber": 1, "pageSize": max(1, min(limit, 100)),
        "sortingCriteria": {"fieldName": order[0], "direction": order[1]}}}


def compile_query(q):
    """Query -> quoted terms (= AND), "phrases", -exclusions; a single OR group is sent as bare words; an OR group next
    to other terms is left to post_filter; years, language and sort are request fields."""
    uns = set()
    terms = q.all + q.phrases + ([q.place] if q.place else [])
    for ts, _ in q.near:
        terms = terms + list(ts)
        uns.add("near")
    groups = [g for g in q.any if g]
    bare = ""
    if len(groups) == 1 and len(groups[0]) > 1 and not terms and not any(" " in t for t in groups[0]):
        bare = " ".join(re.sub(r"[*?]", "", t) for t in groups[0])
    else:
        for g in groups:
            if len(g) == 1:
                terms = terms + g
            else:
                uns.add("group" if len(groups) > 1 or terms else "boolean")
        if not terms and groups:
            terms = [groups[0][0]]
    if any(re.search(r"[*?]", t) for t in terms + [x for g in groups for x in g]):
        uns.add("wildcard")
    text = q.raw or " ".join([bare] * bool(bare) + list(dict.fromkeys(_quote(t) for t in terms))
                             + [f"-{_quote(t) if ' ' in t else t}" for t in q.exclude])
    lo, hi = date_bounds(q)
    if (lo and lo[5:] != "01-01") or (hi and hi[5:] != "12-31"):
        uns.add("date_day")
    lang = LANGS.get(q.language.lower(), "") if q.language else ""
    if q.language and not lang:
        uns.add("language")
    for feat, v in (("fuzzy", q.fuzzy), ("title", q.titles), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    return {"query": text, "params": {}, "unsupported": sorted(uns),
            "body": _body(text, lo[:4], hi[:4], [lang] if lang else [], q.sort, 20)}


def _bold(parts):
    return re.sub(r"\s+", " ", " … ".join(parts).replace("<em>", "**").replace("</em>", "**"))


def _plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def _text(v):
    """Titles and abstracts come as a string, a {lang: text} dict or a list of {"value"/"text"}."""
    if isinstance(v, dict):
        return _text(v.get("text") or v.get("value") or next(iter(v.values()), ""))
    if isinstance(v, list):
        return _text(v[0]) if v else ""
    return _plain(str(v or ""))


def search(http, query, *, years=None, place=None, limit=20, q=None, types=None):
    if q is not None:
        c = compile_query(q)
        query, body = c["query"], c["body"]
        body["paginationCriteria"]["pageSize"] = max(1, min(limit, 100))
    else:
        text = f'{query} {_quote(place)}' if place and fold(place) not in fold(query) else query
        if '"' not in query and not re.search(r"(^|\s)-", query):       # plain words: AND them
            text = " ".join(_quote(w) for w in text.replace('"', "").split())
        query, body = text, _body(text, *(years or (None, None)), [], "relevance", limit)
    if types:
        body["searchCriteria"]["publicationTypes"] = [v for t in types for v in TYPES.get(t, [])]
        if not body["searchCriteria"]["publicationTypes"]:
            return []
    data = http.post_json(f"{SITE}/api/search", body)
    hits = []
    for d in (data.get("documents") or [])[:limit]:
        pid, ptype = d.get("publicationId"), d.get("publicationType")
        full = d.get("fullTextSnippets") or []
        snip = full or d.get("mainAbstractSnippets") or d.get("mainTitleSnippets") or []
        path = PATHS.get(ptype, "articles")
        issue = " ".join(str(x) for x in (d.get("issueYear"), d.get("issueVolume"), d.get("issueNumber")) if x)
        people = [_text(p.get("name") or " ".join(str(p.get(k) or "") for k in ("firstName", "lastName")))
                  if isinstance(p, dict) else str(p) for p in d.get("contributors") or []]
        hits.append(Hit(
            portal="bibliotekanauki", query=query, title=_text(d.get("mainTitle")) or "(untitled)",
            url=f"{SITE}/{path}/{pid}", date=str(d.get("publishedDate") or d.get("issueYear") or ""),
            kind="article" if ptype in TYPES["article"] else "book",
            snippet=_bold(snip[:3]) if snip else _text(d.get("mainAbstract"))[:300],
            holder=_text(d.get("journalTitle")) or _text(d.get("publishingCompanyName")), page=issue,
            rights="restricted" if d.get("accessRestricted") else "open access",
            extra={"id": pid, "type": ptype, "authors": [p.strip() for p in people if p.strip()],
                   "pdf": f"{SITE}/{path}/{pid}.pdf" if path == "articles" and not d.get("accessRestricted") else None,
                   "in_full_text": bool(full), "total": data.get("totalResults")}))
    return hits
