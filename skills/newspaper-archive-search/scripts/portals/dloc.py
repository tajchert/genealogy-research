"""Digital Library of the Caribbean (dloc.com): OCR search of Caribbean and Panama Canal newspapers.

GET https://api.dloc.patron.uflib.ufl.edu/exactsearch (the call made by dloc.com/results; no key, robots 404).
Every query is an exact phrase on the OCR text. Checked Dec 2026, hit counts (all media types):
  Kowalski 325 (mediatype=Newspaper 235); "John Smith" 2602, same without quotes; "Smith John" 932;
  Jan Kowalski 0, John Kowalski 4 (adjacent words only, order matters). "John AND Smith" 3,
  "Kowalski OR Nowak" 0, NOT / -word 0: no operators. Kowal* 183 and Kowalsk? 5: no real wildcards.
  Dates datelo/datehi: 1900..1939 33, datehi=1950 80, one full day 1; a bare year in both gives 0, so
  full ISO days are sent. language=Spanish 111, title=Panama 52, nonsense 0, Muller = Müller.
  sort is silently ignored. Unknown parameters return an error. 24 hits per request at most; start is an offset.
  hit_count stops at 10000.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds

ENDPOINT = "https://api.dloc.patron.uflib.ufl.edu/exactsearch"
CAP = 24
MAX_VARIANTS = 3

PORTAL = {
    "id": "dloc",
    "name": "Digital Library of the Caribbean (dLOC)",
    "kinds": ["newspaper"],
    "regions": ["cu", "do", "pr", "pa", "bs", "bb", "vi", "tt", "jm", "ht", "diaspora"],
    "needs": "api",
    "key_env": None,
    "about": "Caribbean press",
    "status": "checked Dec 2026: full-text phrase search works from scripts, date, title and language filters ok",
    "manual_url": "https://dloc.com/results?fulltext={q}",
    "syntax": {"or": False, "wildcard": False, "phrase": True, "max_terms": 1},
    "capabilities": {"phrase", "date_day", "date_year", "title", "language"},
}
LANGS = {"en": "English", "es": "Spanish", "fr": "French", "pt": "Portuguese", "nl": "Dutch",
         "pl": "Polish", "yi": "Yiddish", "de": "German"}


def _clean(t):
    return " ".join(t.replace('"', " ").replace("*", "").replace("?", "").split())


def _wild(t):
    return "*" in t or "?" in t


def compile_query(q):
    """Query -> {"params": {...}, "phrases": [one per request], "dropped": [terms not sent]}.

    Only the most selective item is sent: a phrase, else the surname of a near pair, else a multi-word
    required term, else an OR group (one request per variant), else the longest required word, else the place.
    """
    uns = set()
    groups = [] if q.raw else [list(g) for g in q.any if g]
    near = [terms[-1] for terms, _ in q.near if terms]
    alls = [] if q.raw else list(q.all)
    if q.near:
        uns.add("near")
    if any(_wild(t) for t in alls + [x for g in groups for x in g]):
        uns.add("wildcard")
    exact = lambda ts: sorted((t for t in ts if not _wild(t)), key=len, reverse=True)
    group = next((g for g in ([[t for t in g if not _wild(t)] for g in groups]) if g), [])
    multi = [t for t in exact(alls) if " " in t.strip()]
    if q.raw:
        variants = [q.raw]
    elif q.phrases:
        variants = exact(q.phrases)[:1] or list(q.phrases[:1])
    elif near:
        variants = near[:1]
    elif multi:
        variants = multi[:1]
    elif group:
        variants = group
    else:
        variants = exact(alls)[:1] or ([q.place] if q.place else [])
    if not variants:                  # only wildcard terms: send the stem, search() says so
        variants = (alls + [g[0] for g in groups])[:1]
    phrases = list(dict.fromkeys(p for p in map(_clean, variants) if p))
    if len(phrases) > MAX_VARIANTS:
        phrases = phrases[:MAX_VARIANTS]
    if any(len(g) > 1 for g in groups):
        uns.add("boolean")            # no OR on the server: variants are separate requests or post-checked
    sent = {p.lower() for p in phrases}
    others = list(q.phrases) + alls + [t for g in groups if not sent & {_clean(x).lower() for x in g} for t in g[:1]]
    dropped = [t for t in dict.fromkeys(others + ([q.place] if q.place else [])) if _clean(t).lower() not in sent]
    if any(t in q.phrases for t in dropped):
        uns.add("phrase")
    if any(t != q.place for t in dropped):
        uns.add("group")
    params = {"mediatype": "Newspaper"}
    lo, hi = date_bounds(q)
    if lo:
        params["datelo"] = lo
    if hi:
        params["datehi"] = hi
    if q.titles:
        params["title"] = q.titles[0]
        if len(q.titles) > 1:
            uns.add("title")
    if q.language:
        if q.language.lower()[:2] in LANGS:
            params["language"] = LANGS[q.language.lower()[:2]]
        else:
            uns.add("language")
    for feat, v in (("not", q.exclude), ("fuzzy", q.fuzzy), ("pub_place", q.pub_place),
                    ("region", q.region), ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    first = phrases[0] if phrases else ""
    url = PORTAL["manual_url"].format(q=urllib.parse.quote(first))
    return {"query": " | ".join(phrases), "phrases": phrases, "params": params, "dropped": dropped,
            "unsupported": sorted(uns), "url": url}


def _hit(row, query, total):
    bib, vid = row.get("bibid", ""), row.get("vid", "")
    pub = str(row.get("publication_date") or "")
    date = pub[:4] if re.fullmatch(r"\d{4}-?", pub) else str(row.get("conv_date") or "")[:10]
    group = row.get("group_title") or row.get("title", "")
    place = row.get("publication_place") or []
    return Hit(
        portal="dloc", query=query, kind="newspaper", title=f"{group} {pub}".strip(), date=date,
        url=f"https://dloc.com/{bib}/{vid}",
        snippet=" … ".join(clean_html(h) for h in (row.get("highlights") or [])[:2]),
        holder=str(row.get("source_institution") or "dLOC"),
        extra={"paper": group, "total": total, "pages": row.get("pagecount"),
               "published_in": "; ".join(place) if isinstance(place, list) else str(place),
               "language": row.get("language") or []})


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        phrases, params, query, dropped = c["phrases"], dict(c["params"]), c["query"], c["dropped"]
        stems = [t for t in list(q.all) + [x for g in q.any for x in g] if _wild(t) and _clean(t) in phrases]
    else:
        quoted = re.findall(r'"([^"]+)"', query)
        words = [w for w in re.sub(r'"[^"]*"', " ", query).split() if w not in ("AND", "OR")]
        pick = max(quoted or words or [query], key=len)
        phrases, params = [_clean(pick)], {"mediatype": "Newspaper"}
        dropped = [t for t in quoted + words + ([place] if place else []) if t != pick]
        stems = [pick] if _wild(pick) else []
        if years and years[0]:
            params["datelo"] = f"{years[0]}-01-01"
        if years and years[1]:
            params["datehi"] = f"{years[1]}-12-31"
    if stems:
        http.note(f"dLOC has no wildcards: searched the exact word without '*' ({', '.join(stems)})")
    if dropped:
        http.note(f"dLOC takes one exact phrase: searched {' | '.join(phrases)}; not sent: {', '.join(dropped)}")
    hits, seen = [], set()
    for phrase in phrases:
        if len(hits) >= limit:
            break
        args = {"fulltext": phrase, **params, "size": min(CAP, limit), "start": 0}
        data = http.get_json(ENDPOINT, args)
        if not isinstance(data, dict) or "hits" not in data or "hit_count" not in data:
            raise FetchError(ENDPOINT, f"unexpected search response: {str(data)[:200]}")
        for row in data["hits"]:
            key = row.get("did") or f"{row.get('bibid')}:{row.get('vid')}"
            if key not in seen:
                seen.add(key)
                hits.append(_hit(row, query, data["hit_count"]))
    return hits[:limit]
