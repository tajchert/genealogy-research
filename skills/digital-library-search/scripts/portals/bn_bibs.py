"""data.bn.org.pl - open catalogue of the National Library of Poland (bibliographic records, CC0, no key).

Answers "what was ever published about this place or family": its bibliography indexes articles in journals and books by
subject place and by family ("Kowalscy (rodzina)"). Records only, no scans: look the title up in fbc_index, Polona or a
library. GET https://data.bn.org.pl/api/institutions/bibs.json (own holdings) or /api/networks/bibs.json (with partner
libraries); checked Dec 2026: 0.1-2 s, 4 simultaneous requests answered normally, no robots.txt rules.

Proved live Dec 2026: parameters are ANDed (title, subject, subjectPlace, author, kind, language, placeOfPublication,
publicationYear); words inside a parameter are ANDed too; boolean=true enables | - ( ) and * ;
a range of years is sent as publicationYear=1900|1901|...; | does not work in kind; words are matched
as written (Łuków and Lukow differ, Siedlcach is not Siedlce). limit is at most 100, records come by id (no relevance), no
total is given. title=Siedlecki kind=czasopismo 12; subjectPlace=Siedlce with title parafi*|kościół 36; title=Siedlce
publicationYear=1929 4.
"""
import re

from portal_common import Hit, date_bounds, fold, query_years

API = "https://data.bn.org.pl/api/institutions/bibs.json"
PORTAL = {
    "id": "bn_bibs", "name": "Biblioteka Narodowa catalogue (data.bn.org.pl)",
    "kinds": ["book", "article", "periodical", "map", "manuscript", "photo", "other"], "regions": ["pl"], "needs": "api",
    "key_env": None, "status": "checked Dec 2026: open JSON, bibliographic records only (no scans, no text)",
    "manual_url": "https://katalogi.bn.org.pl/",
    "syntax": {"or": "|", "wildcard": "*", "phrase": False, "max_terms": 6},
    "capabilities": {"boolean", "group", "not", "wildcard", "date_year", "pub_place", "language", "sort"},
}
KINDS = {"book": "książka", "article": "artykuł", "periodical": "czasopismo", "newspaper": "czasopismo", "map": "mapa",
         "manuscript": "rękopis", "photo": "fotografia"}
LANGS = {"pl": "polski", "de": "niemiecki", "en": "angielski", "ru": "rosyjski", "fr": "francuski", "la": "łaciński",
         "uk": "ukraiński", "lt": "litewski", "cs": "czeski", "yi": "jidysz", "he": "hebrajski"}


def _years(years):
    """(1900, 1902) -> '1900|1901|1902': publicationYear takes alternatives, not ranges."""
    return "|".join(map(str, range(years[0] or 1500, (years[1] or 2030) + 1)))


def _clean(t):
    return re.sub(r'[|()"]|(?<!\w)-', " ", t).strip()


def compile_query(q):
    """Query -> boolean text for the title and the subject field, place -> subjectPlace. search() asks both fields."""
    uns = set()
    parts = [_clean(t) for t in q.all]
    for p in q.phrases:
        parts.append(_clean(p))
        uns.add("phrase")
    for ts, _ in q.near:
        parts += [_clean(t) for t in ts]
        uns.add("near")
    for g in (g for g in q.any if g):
        if any(" " in t for t in g):
            uns.add("phrase")
        parts.append("(" + "|".join(_clean(t) for t in g) + ")" if len(g) > 1 else _clean(g[0]))
    if not q.raw and any(" " in t.strip() for t in q.exclude):
        uns.add("not")              # the server cannot exclude several words together: post_filter() does
    text = q.raw or " ".join(p for p in parts if p) + "".join(f" -{_clean(t)}" for t in q.exclude if " " not in t)
    params = {"boolean": "true"}
    if q.place:
        params["subjectPlace"] = q.place
    if q.pub_place:
        params["placeOfPublication"] = q.pub_place
    lang = LANGS.get(q.language.lower(), "") if q.language else ""
    if lang:
        params["language"] = lang
    elif q.language:
        uns.add("language")
    years = query_years(q)
    if years:
        params["publicationYear"] = _years(years)
    lo, hi = date_bounds(q)
    if (lo and lo[5:] != "01-01") or (hi and hi[5:] != "12-31"):
        uns.add("date_day")
    for feat, v in (("fuzzy", q.fuzzy), ("title", q.titles), ("region", q.region)):
        if v:
            uns.add(feat)
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": PORTAL["manual_url"]}


def _year(b):
    m = re.match(r"\d{4}", str(b.get("publicationYear") or ""))
    return int(m.group(0)) if m else None


def _title(t):
    return re.sub(r"\s+", " ", t or "").strip(" /:")


def search(http, query, *, years=None, place=None, limit=20, q=None, types=None):
    """Records whose title or subject matches the query and whose subject place is `place`. A query that is only a place
    name is also asked as subjectPlace. types: list from the shared vocabulary."""
    if q is not None:
        c = compile_query(q)
        query, base, place = c["query"], c["params"], q.place
    else:
        base = {"boolean": "true", **({"subjectPlace": place} if place else {})}
        query = query.replace('"', " ").strip()
        if years and (years[0] or years[1]):
            base["publicationYear"] = _years(years)
    if types:
        kinds = list(dict.fromkeys(KINDS[t] for t in types if t in KINDS))
        if not kinds:
            return []
    else:
        kinds = [None]
    if place and fold(query) in ("", fold(place)):
        asks = [{}]
    elif place or " " in query or "|" in query:
        asks = [{"title": query}, {"subject": query}]
    else:
        asks = [{"subjectPlace": query}, {"title": query}, {"subject": query}]
    want = 100                      # no relevance order on the server: read a full page, rank here
    found, more = {}, False
    for kind in kinds:
        for ask in asks:
            data = http.get_json(API, params={**base, **ask, "limit": want, **({"kind": kind} if kind else {})})
            bibs = data.get("bibs") or []
            for b in bibs:
                found.setdefault(b["id"], b)
            more = more or len(bibs) >= want
    if more:
        http.note("National Library catalogue: more records than read (it sorts by id, not relevance); narrow the query")
    rows = list(found.values())
    if q is not None and q.sort in ("date_asc", "date_desc"):
        rows.sort(key=lambda b: _year(b) or 9999, reverse=q.sort == "date_desc")
    words = [fold(w) for w in re.findall(r"\w{3,}", query)]
    if q is None or q.sort == "relevance":       # no server ranking: titles holding the most query words first
        rows.sort(key=lambda b: -sum(w in fold(b.get("title")) for w in words))
    kind_of = {v: k for k, v in KINDS.items() if k != "newspaper"}
    hits = []
    for b in rows[:limit]:
        subj = [b.get("author"), b.get("subject"), b.get("subjectPlace"), b.get("subjectTime"), b.get("genre")]
        host = _host(b)
        hits.append(Hit(
            portal="bn_bibs", query=query, title=_title(b.get("title")) or "(untitled)",
            url=f"{API}?id={b['id']}", date=str(b.get("publicationYear") or ""), kind=kind_of.get(b.get("kind"), "other"),
            snippet=" · ".join(x.strip() for x in subj if x and x.strip()), page=host,
            holder="Biblioteka Narodowa (record only)", rights="record CC0",
            extra={"id": b["id"], "type": b.get("kind"), "publisher": b.get("publisher"),
                   "pub_place": b.get("placeOfPublication"), "language": b.get("language"), "in": host}))
    return hits


def _host(b):
    """MARC 773: the journal or book an article was printed in."""
    for f in (b.get("marc") or {}).get("fields") or []:
        if "773" in f:
            sub = {}
            for s in f["773"].get("subfields") or []:
                sub.update(s)
            return " ".join(sub[k] for k in ("t", "g") if sub.get(k)).strip()
    return ""
