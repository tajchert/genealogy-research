"""Delpher (Koninklijke Bibliotheek, NL) — Dutch newspapers 1618-1995, article-level OCR search.

Open SRU endpoint (jsru.kb.nl), no key: one hit = one OCR'd article with paper, date, page. fetch_text()
resolves the article's `...:ocr` identifier to plain text. Fast (~1 s). Checked Dec 2026.
Query syntax: CQL words ANDed, "quoted phrases", trailing wildcard (Kowalsk*); no OR in our adapter.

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
import xml.etree.ElementTree as ET

from portal_common import Hit, date_bounds, fold

SRU = "https://jsru.kb.nl/sru/sru"
PORTAL = {
    "id": "delpher", "name": "Delpher (KB, NL)", "kinds": ["newspaper"], "regions": ["nl", "be", "world"],
    "needs": "api", "robots": "closed", "key_env": None,
    "about": "Dutch press",
    "status": "robots.txt closes the site (checked Dec 2026): manual unless --robots ignore. checked Dec 2026: open SRU (jsru.kb.nl), article-level OCR hits, ~1 s per call",
    "manual_url": "https://www.delpher.nl/nl/kranten/results?query={q}&coll=ddd",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "date_day", "date_year", "title",
                     "pub_place", "sort"},
}
NS = {"srw": "http://www.loc.gov/zing/srw/", "dc": "http://purl.org/dc/elements/1.1/",
      "ddd": "http://www.kb.nl/ddd"}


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
    cql = compile_query(q)["params"]["query"] if q is not None else _cql(query, years, place)
    text = http.get_text(SRU, params={
        "version": "1.2", "operation": "searchRetrieve", "x-collection": "DDD_artikel",
        "recordSchema": "ddd", "maximumRecords": max(1, min(limit, 50)), "query": cql})
    root = ET.fromstring(text)
    total = (root.findtext("srw:numberOfRecords", "", NS) or "").strip()
    hits = []
    for rec in root.findall(".//srw:recordData", NS)[:limit]:
        g = lambda tag: (rec.findtext(tag, "", NS) or "").strip()  # noqa: E731
        ident = g("dc:identifier")                       # http://resolver.kb.nl/resolve?urn=ddd:...:ocr
        urn = re.search(r"urn=(ddd:[^&]+?)(?::ocr)?$", ident)
        article = urn.group(1) if urn else ""
        date = g("dc:date")[:10].replace("/", "-")
        paper = g("ddd:papertitle")
        page = g("ddd:page")
        hits.append(Hit(
            portal="delpher", query=query, kind="article",
            title=f"{g('dc:title') or '(no title)'} — {paper}".strip(" —"),
            url=f"https://www.delpher.nl/nl/kranten/view?coll=ddd&identifier={article}" if article else ident,
            date=date, page=page, holder=g("dc:source"), rights=g("ddd:rights"),
            signature=g("ddd:metadataKey"),
            extra={"ocr_url": ident, "paper": paper, "place": g("ddd:spatialCreation"), "total": total}))
    return hits


def fetch_text(http, hit):
    """OCR of the whole article (the `:ocr` resolver URL returns <text><title/><p>…</p></text>)."""
    url = hit.extra.get("ocr_url")
    if not url:
        return ""
    body = http.get_text(url.replace("http://", "https://", 1))
    try:
        root = ET.fromstring(body)
        return "\n\n".join(" ".join("".join(p.itertext()).split()) for p in root.iter("p"))
    except ET.ParseError:
        return re.sub(r"<[^>]+>", " ", body)
