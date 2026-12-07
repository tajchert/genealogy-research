"""Delpher (Koninklijke Bibliotheek, NL) — Dutch newspapers 1618-1995, article-level OCR search. MANUAL ONLY.

Manual since Dec 2026: robots.txt on jsru.kb.nl and resolver.kb.nl closes both hosts to automated clients (the SRU
endpoint this adapter used to call), so search() makes no request: it raises WallError with the one-click
delpher.nl results URL for the user's own browser. compile_query() is kept so --explain still prints the native
query and link. The CQL notes below were proved live before the robots.txt policy was read and are kept as the
syntax reference for the user's own search form.

Advanced search (compile_query = CQL; proved live Dec 2026, numberOfRecords, collection DDD_artikel):
  Wilhelmina 1 345 033; "Koningin Wilhelmina" 249 961 < Koningin AND Wilhelmina 362 193; Wilhelm* 3 467 250;
  Wilhelmina OR Emma 1 839 952; Wilhelmina NOT Emma 1 237 983 ("AND NOT" and a bare "a b" are syntax errors);
  (Wilhelmina OR Emma) AND Koningin 475 847; dc.date>=1925-03-10 AND dc.date<=1925-03-12 -> 141 (the single
  day =1925-03-10 -> 47; a month-only value "1925-03" is ignored, so dates are always sent as full days);
  dcx.spatialCreation=Semarang (place of publication) 9 253; ppn=424436442 (paper id; all 10 sampled hits are
  "Algemeen handelsblad voor Nederlandsch-Indie") 1 623; "sortby dc.date/sort.ascending|descending" reorders
  (1698 first / 1926 first). Not supported: proximity (prox/distance<=N returns the same count for every N),
  fuzzy (~ is a syntax error), paper title by name (no paper-title index; only numeric PPN ids), dc.language
  (unreliable), region.
"""
import re
import urllib.parse

from portal_common import WallError, date_bounds, fold

PORTAL = {
    "id": "delpher", "name": "Delpher (KB, NL)", "kinds": ["newspaper"], "regions": ["nl", "be", "world"],
    "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: robots.txt closes the site to automated clients — user link only",
    "manual_url": "https://www.delpher.nl/nl/kranten/results?query={q}&coll=ddd",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "date_day", "date_year", "title",
                     "pub_place", "sort"},
}


def _cql(query, years, place):
    q = query if '"' in query or "*" in query or " " not in query else f'"{query}"'
    parts = [q]
    if place and place.lower() not in query.lower():
        parts.append(place)
    cql = " AND ".join(parts)
    if years and (years[0] or years[1]):
        # `dc.date within "..."` silently returns 0; year comparisons work (inclusive, year granularity)
        cql += f" AND dc.date>={years[0] or 1618} AND dc.date<={years[1] or 1995}"
    return cql


def _t(t):
    """One CQL term: a bare word / wildcard word, otherwise a quoted string."""
    t = t.strip().replace('"', "")
    return t if re.fullmatch(r"[\w*?\-]+", t) else f'"{t}"'


def compile_query(q):
    """Query -> CQL for jsru.kb.nl: AND / OR / (groups) / NOT / "phrases" / wildcards, day-precision dc.date,
    ppn= paper ids, dcx.spatialCreation= place of publication, `sortby dc.date`. Proximity, fuzzy, language,
    region and paper titles by name are not applied (listed in "unsupported")."""
    uns = set()
    parts = [_t(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        parts.append("(" + " OR ".join(_t(t) for t in g) + ")" if len(g) > 1 else _t(g[0]))
    for terms, _ in q.near:
        parts += [_t(t) for t in terms]
        uns.add("near")
    if q.place and fold(q.place) not in fold(" ".join(parts)):
        parts.append(_t(q.place))
    text = q.raw or " AND ".join(parts)
    if text and not q.raw:
        text += "".join(f" NOT {_t(t)}" for t in q.exclude)
    flt = []
    lo, hi = date_bounds(q)
    flt += [f"dc.date>={lo}"] * bool(lo) + [f"dc.date<={hi}"] * bool(hi)
    if q.titles:
        ids = [t.strip() for t in q.titles]
        if all(re.fullmatch(r"\d{6,}", t) for t in ids):
            flt.append("(" + " OR ".join(f"ppn={t}" for t in ids) + ")" if len(ids) > 1 else f"ppn={ids[0]}")
        else:
            uns.add("title")
    if q.pub_place:
        flt.append(f'dcx.spatialCreation="{q.pub_place.replace(chr(34), "")}"')
    if q.fuzzy:
        uns.add("fuzzy")
    for feat, v in (("language", q.language), ("region", q.region)):
        if v:
            uns.add(feat)
    cql = (f"({text})" if flt and text else text)
    cql = " AND ".join(x for x in [cql] + flt if x) or "*"
    if q.sort in ("date_asc", "date_desc"):
        cql += " sortby dc.date/sort." + ("ascending" if q.sort == "date_asc" else "descending")
    url = "https://www.delpher.nl/nl/kranten/results?" + urllib.parse.urlencode({"query": text, "coll": "ddd"})
    return {"query": text, "params": {"query": cql}, "unsupported": sorted(uns), "url": url}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = (compile_query(q)["url"] if q is not None
           else PORTAL["manual_url"].format(q=urllib.parse.quote(query)))
    raise WallError(url, "manual portal (robots.txt closes jsru.kb.nl / resolver.kb.nl to automated clients)")
