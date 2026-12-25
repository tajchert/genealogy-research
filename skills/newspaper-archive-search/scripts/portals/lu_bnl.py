"""eluxemburgensia.lu (National Library of Luxembourg): newspapers and periodicals, viewer JSON search, no key.

German, French and Luxembourgish papers from 1848. One Hit = one article. The server sometimes answers 200
with only {"status": "OK"} or HTTP 400 "Unknown Error": that is reported as an error, never as no hits.

Proved live Dec 2026 (data.numFound): Kowalski 4031; Jan Kowalski = +Jan +Kowalski 180 (words ANDed);
"Jan Kowalski" 11; Wiśniewski = Wisniewski 228 (folded); nonsense 0; startDate/endDate 1920-1939 208, one day
1, open ends work; language=fr 503; collection=obermosel 102 (a title code); sort=date = oldest first.
No stem search for name forms: Kowalsk 32, Kowalskiego 2, Kowalska 129, Kowals 261, so each form is asked for.
TRAPS: contains must be true (false gives 214775); OR, NOT and brackets do not work; Kowal* 261 < Kowalski
4031, ~ is ignored and "..."~5 finds less than the phrase; sort=-date gives HTTP 400.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, date_bounds

BASE = "https://viewer.eluxemburgensia.lu"
API = BASE + "/api/viewer2/search"
PORTAL = {
    "id": "lu_bnl", "name": "eluxemburgensia (Luxembourg)", "kinds": ["newspaper"],
    "regions": ["lu"], "needs": "api", "key_env": None,
    "about": "Luxembourg press, articles",
    "status": "checked Dec 2026: open JSON search, server sometimes fails for minutes",
    "manual_url": "https://eluxemburgensia.lu/search?query={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
    "capabilities": {"phrase", "date_day", "date_year", "title", "language", "sort"},
}
LANGS = {"de", "fr", "lb", "en", "nl", "it", "pt"}


def _t(t):
    t = re.sub(r'["*?~+()]', " ", t).strip()
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> words and phrases (ANDed) with startDate/endDate, language, collection (one title code) and
    sort=date (oldest first only). The first OR group is sent as up to 3 requests, one per form; NOT,
    wildcards, fuzzy, proximity, newest-first,
    place of publication and region are not applied."""
    uns, forms = set(), []
    parts = [_t(t) for t in q.all] + [_t(p) for p in q.phrases]
    if any(re.search(r"[*?]", t) for t in list(q.all) + [x for g in q.any for x in g]):
        uns.add("wildcard")
    for g in (g for g in q.any if g):
        if len(g) > 1 and not forms:
            forms = list(dict.fromkeys(f for f in map(_t, g) if f))
            if len(forms) > 3:
                forms, _ = forms[:3], uns.add("boolean")
        else:
            parts.append(_t(g[0]))
            if len(g) > 1:
                uns.add("boolean")
    for ts, _ in q.near:
        parts += [_t(t) for t in ts]
        uns.add("near")
    if q.place:
        parts.append(_t(q.place))
    base = [p for p in dict.fromkeys(parts) if p]
    queries = [q.raw] if q.raw else [" ".join(base + [f]) for f in forms] or [" ".join(base)]
    queries = [x for x in queries if x.strip()]
    text = queries[0] if queries else ""
    params = {"query": text}
    lo, hi = date_bounds(q)
    if lo:
        params["startDate"] = lo
    if hi:
        params["endDate"] = hi
    if q.language:
        if q.language.lower() in LANGS:
            params["language"] = q.language.lower()
        else:
            uns.add("language")
    if q.titles:
        params["collection"] = q.titles[0]
        if len(q.titles) > 1:
            uns.add("title")
    if q.sort == "date_asc":
        params["sort"] = "date"
    for feat, v in (("not", q.exclude), ("fuzzy", q.fuzzy), ("pub_place", q.pub_place), ("region", q.region),
                    ("sort", q.sort == "date_desc")):
        if v:
            uns.add(feat)
    return {"query": " | ".join(queries), "queries": queries, "params": params, "unsupported": sorted(uns),
            "url": "https://eluxemburgensia.lu/search?" + urllib.parse.urlencode({"query": text})}


def _one(http, params):
    d = http.get_json(API, params=params, headers={"Accept": "application/json"})
    data = d.get("data") if isinstance(d, dict) else None
    if not isinstance(data, dict) or "numFound" not in data:
        if hasattr(http, "forget"):
            http.forget(API, params=params)
        raise FetchError(API, "unexpected response (no data.numFound); the server fails at times, retry later")
    return data


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        query, queries, base = c["query"], c["queries"], dict(c["params"])
    else:
        extra = f" {place}" if place and place.lower() not in query.lower() else ""
        queries = [" ".join(re.sub(r"\bAND\b|[()]", " ", x).split()) for x in re.split(r"\bOR\b", query)]
        queries = [(x + extra).strip() for x in queries if x][:3]
        base = {}
        if years and years[0]:
            base["startDate"] = f"{years[0]}-01-01"
        if years and years[1]:
            base["endDate"] = f"{years[1]}-12-31"
    if not queries:
        raise FetchError(API, "nothing searchable in this query (words or a phrase are needed)")
    found = []
    for words in queries:
        data = _one(http, dict(base, query=words, rows=min(limit, 100), start=0, contains="true", exact="false",
                               fragSize=100, snippets=1, fullText="true"))
        found.append([(a, words, data["numFound"]) for a in data.get("articles", [])])
    merged = {}
    for n in range(max(map(len, found))):
        for row in found:
            if n < len(row):
                merged.setdefault(row[n][0].get("id") or (row[n][0].get("pid"), row[n][0].get("begin")), row[n])
    hits = []
    for a, words, total in list(merged.values())[:limit]:
        frags = [" ".join(w.get("word", "") for w in s.get("coordinates", []))
                 for s in a.get("wordCoordinateSnippets") or []]
        pages = [w.get("page", "") for s in a.get("wordCoordinateSnippets") or [] for w in s.get("coordinates", [])
                 if w.get("hit")]
        page = re.search(r"\d+", pages[0]) if pages else None
        url = f"{BASE}/{a.get('pid', '')}/articles/{a.get('begin', '')}"
        hits.append(Hit(
            portal="lu_bnl", query=query, kind="article", date=a.get("date", ""), url=url,
            title=f"{a.get('title') or '?'} ({a.get('collection', '?')} {a.get('date', '')})",
            snippet=" … ".join(frags[:3]), page=int(page.group(0)) if page else None,
            holder="Bibliothèque nationale du Luxembourg",
            extra={"newspaper": a.get("collection"), "language": a.get("language"), "total": total,
                   "search_url": url + "?" + urllib.parse.urlencode({"search": words})}))
    return hits
