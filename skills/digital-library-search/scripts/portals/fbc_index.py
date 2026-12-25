"""FBC (Federacja Bibliotek Cyfrowych) - the whole index: 8.69 M objects of 160 Polish digital libraries.

One open Solr JSON endpoint, https://fbc.pionier.net.pl/index/select (checked Dec 2026, mostly 0.1-2 s, no key,
4 simultaneous requests answered normally). It holds METADATA ONLY, no OCR text: a person's name is found only when
it stands in a title or description. Use it to learn which libraries and titles cover a place, then search the OCR in
the host library (extra["library_url"], extra["edition_id"]) or in Polona / CRISPA.
The FBC web pages (and /index/schema) show a "High Load - Verifying Browser" proof-of-work browser check; the Solr
endpoint answers without one. The check is never solved here: such a page raises WallError. /robots.txt is served on some requests and
replaced by the check on others (both seen 25 Dec 2026); it closes /dlibra/ paths and downloads, not /index/. With
--robots strict a request that gets the check means FBC is not queried in that run.

Proved live Dec 2026 (numFound):
  default operator AND: Gazeta Świąteczna 30 343; OR 1 955 671; "Gazeta Świąteczna" 12 736; parentheses, NOT and - work;
  an OR anywhere switches the default off ("księga adresowa" (Siedlce OR Lublin) 245 335 instead of 6): once a query has
  OR, write every AND (compile_query does);
  "Świąteczna Gazeta" 1, ~3 12 737 (slop); Siedl* 26 567; S?edlce 9 007; Kowalsky~1 95 973; accents and case are folded
  (Łódź = Lodz); surnames are stemmed (Kowalskiego = Kowalski 95 959) but place names only partly (Siedlce 9 007,
  Siedlcach 7 385): give place forms as an OR group.
  single_date ranges have day precision, but year-only objects are stored as 1 January and 2.2 M objects have no date
  (most Polona periodicals): any date filter drops the undated ones.
  rows is honoured up to 99 (100 or more silently becomes 20); cursorMark is ignored, start works.
The index is stale: nothing newer than May 2025, several libraries stopped in 2018-2023 (Jagiellońska 2021).
"""
import json
import re

from portal_common import FetchError, Hit, WallError, date_bounds, date_precision, fold

SOLR = "https://fbc.pionier.net.pl/index/select"
PORTAL = {
    "id": "fbc_index", "name": "FBC (index of 160 Polish digital libraries)",
    "kinds": ["newspaper", "periodical", "book", "article", "map", "photo", "manuscript", "archive", "other"],
    "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open Solr JSON, metadata only (no OCR), index stops at May 2025; web UI has a PoW wall",
    "manual_url": "https://fbc.pionier.net.pl/search#/results?q={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 20},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "pub_place", "language", "sort"},
}
FIELDS = ("score,id,dc_title,dc_creator,dc_type,dc_date,dcterms_issued,single_date,dc_description,dc_subject,"
          "dc_publisher,dc_language,dc_rights,dcterms_license,dcterms_accessRights,plmet_callNumber,"
          "plmet_placeOfPublishing,tech_type,tech_url,tech_objectId,tech_newspaperTitle,europeana_dataProvider,"
          "europeana_object")
# tech_type (FBC's own normalised type, 35 values, case-sensitive) per type of the shared vocabulary.
# Newspapers cannot be told from other periodicals here (most libraries say "czasopismo" for both).
TYPES = {
    "newspaper": ["czasopismo"], "periodical": ["czasopismo"], "article": ["artykuł"],
    "book": ["książka", "starodruk"], "map": ["mapy, atlasy i plany", "mapa"],
    "photo": ["zdjęcie", "fotografia", "pocztówka", "obraz"], "manuscript": ["rękopis"],
    "archive": ["archiwalia i dokumenty urzędowe", "dokument archiwalny", "dokument urzędowy", "kartoteka"],
}
KIND = {v: k for k, vs in TYPES.items() if k != "newspaper" for v in vs}
_NEWS_RE = re.compile(r"^(gazet|newspaper|zeitung|prasa|dziennik|tygodnik)", re.I)
LANGS = {"pl": "pol", "de": "deu", "en": "eng", "ru": "rus", "la": "lat", "fr": "fra", "yi": "yid", "uk": "ukr",
         "it": "ita", "cs": "ces", "es": "spa", "he": "heb", "lt": "lit", "sk": "slk", "be": "bel"}
SORTS = {"date_asc": "single_date asc", "date_desc": "single_date desc"}
MAX_ROWS = 99


def _esc(t):
    """Escape Solr syntax, keep the wildcards * and ?."""
    return re.sub(r'([+\-!(){}\[\]^"~:\\/&|])', r"\\\1", t.strip())


def _term(t, fuzzy=False):
    t = t.strip()
    if re.search(r"\s", t):
        return '"' + t.replace("\\", " ").replace('"', " ").strip() + '"'
    if t in ("AND", "OR", "NOT"):
        t = t.lower()
    return _esc(t) + ("~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else "")


def _str(v):
    return '"' + v.replace("\\", " ").replace('"', " ").strip() + '"'


def _date_fq(lo, hi):
    return f"single_date:[{(lo or '1000-01-01')}T00:00:00Z TO {(hi or '2100-12-31')}T23:59:59Z]"


def _filters(types=None, providers=None, open_access=False):
    fq = []
    vals = []
    for t in types or []:
        if t == "other":
            continue
        if t not in TYPES:
            raise ValueError(f"unknown type {t!r}; use {', '.join(TYPES)}, other")
        vals += [v for v in TYPES[t] if v not in vals]
    known = " OR ".join(_str(v) for v in KIND)
    if types and "other" in types:
        rest = " OR ".join(_str(v) for v in KIND if v not in vals)
        if rest:
            fq.append(f"-tech_type:({rest})")
    elif vals and len(vals) < len(KIND):
        fq.append("tech_type:(" + " OR ".join(map(_str, vals)) + ")")
    elif vals:
        fq.append(f"tech_type:({known})")
    if providers:
        fq.append("europeana_dataProvider:(" + " OR ".join(map(_str, providers)) + ")")
    if open_access:
        fq.append('dcterms_accessRights:"Dostęp otwarty"')
    return fq


def compile_query(q):
    """Query -> Solr: q = terms ANDed, "phrases", (a OR b), "a b"~N, -x, term~1; fq = single_date range, title
    (tech_newspaperTitle / dc_title), place of publication, language. region is not available."""
    uns = set()
    cl = [_term(t, q.fuzzy) for t in q.all] + [_term(f"{p} ") if " " not in p.strip() else _term(p) for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_term(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _term(g[0], q.fuzzy))
    for terms, dist in q.near:
        cl.append(_str(" ".join(terms)) + f"~{int(dist)}")
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_term(q.place))
    text = q.raw or " AND ".join(dict.fromkeys(cl))
    if q.exclude and not q.raw:
        text = (text or "*:*") + "".join(f" AND NOT {_term(t)}" for t in q.exclude)
    fq = []
    lo, hi = date_bounds(q)
    if lo or hi:
        fq.append(_date_fq(lo, hi))
    if q.titles:
        fq.append(" OR ".join(f"tech_newspaperTitle:{_str(t)} OR dc_title:{_str(t)}" for t in q.titles))
    if q.pub_place:
        fq.append(f"plmet_placeOfPublishing:*{_esc(q.pub_place)}*" if " " not in q.pub_place.strip()
                  else f"plmet_placeOfPublishing:{_str(q.pub_place)}")
    if q.language:
        code = LANGS.get(q.language.lower(), q.language.lower() if len(q.language) == 3 else "")
        if code:
            fq.append(f"dc_language:{code}")
        else:
            uns.add("language")
    if q.region:
        uns.add("region")
    params = [("q", text or "*:*")] + [("fq", f) for f in fq]
    if q.sort in SORTS:
        params.append(("sort", SORTS[q.sort]))
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": ""}


def _simple(query, years, place):
    """Compiled form of a plain query string (native Solr syntax is passed through)."""
    text = query
    if place and fold(place) not in fold(query):
        text = (f"({query})" if " " in query else query) + f" AND {_term(place)}" if query else _term(place)
    params = [("q", text)]
    if years and (years[0] or years[1]):
        params.append(("fq", _date_fq(f"{years[0]:04d}-01-01" if years[0] else "", f"{years[1]:04d}-12-31" if years[1] else "")))
    return text, params


def _solr(http, params):
    params = [("wt", "json")] + params
    body = http.get_text(SOLR, params=params)
    if re.search(r"<title>[^<]*(High Load|Verifying Browser)", body[:3000]):
        http.forget(SOLR, params=params)            # don't replay the wall from the cache for a week
        raise WallError(SOLR, "proof-of-work wall (High Load - Verifying Browser)")
    try:
        data = json.loads(body)
    except ValueError:
        raise FetchError(SOLR, "response is not JSON")
    if data.get("error"):
        raise FetchError(SOLR, "Solr error: " + str(data["error"].get("msg"))[:200], status=data["error"].get("code"))
    return data


def _first(v):
    if isinstance(v, list):
        return str(v[0]) if v else ""
    return str(v or "")


def _kind(d):
    kind = KIND.get(_first(d.get("tech_type")), "other")
    if kind == "periodical" and any(_NEWS_RE.match(str(t)) for t in d.get("dc_type") or []):
        return "newspaper"
    return kind


def _date(d):
    return (_first(d.get("dc_date")) or _first(d.get("dcterms_issued")) or _first(d.get("single_date"))[:10]).strip()


def series_title(title):
    """'Gazeta Siedlecka. R. 3, 1925, nr 12 (5 marca)' -> 'gazeta siedlecka': same key for every issue."""
    t = fold(re.sub(r"\s+", " ", title or ""))
    cut = re.search(r"[\s.,:;(\[-]+(?:(?:r|t|z|nr|no|num|numer|jg|bd|nro|rok|tom|zesz|zeszyt|nummer|jahrgang|vol|cz|№)"
                    r"\.?\s*[\divxlc]+|1[5-9]\d\d|20\d\d)\b", t)
    t = t[:cut.start()] if cut and cut.start() > 3 else t
    return re.sub(r"[\W_]+", " ", t).strip()


def _hit(d, query, total, issues=1, group=""):
    url = _first(d.get("tech_url")) or "https://fbc.pionier.net.pl/id/" + _first(d.get("tech_objectId"))
    ed = re.search(r"/dlibra/.*?(?:[?&]id=|/edition/|/publication/)(\d+)", url)
    lic = _first(d.get("dcterms_license"))
    rights = "public domain" if "publicdomain" in lic else lic or _first(d.get("dc_rights"))[:80]
    title = re.sub(r"\s+", " ", _first(d.get("dc_title"))).strip() or "(untitled)"
    desc = [_first(d.get("dc_creator")), _first(d.get("dc_description"))[:300],
            ", ".join(map(str, (d.get("dc_subject") or [])[:5]))]
    extra = {"provider": _first(d.get("europeana_dataProvider")), "objectId": _first(d.get("tech_objectId")),
             "library_url": url, "edition_id": ed.group(1) if ed else None, "type": _first(d.get("dc_type")),
             "open_access": _first(d.get("dcterms_accessRights")) == "Dostęp otwarty",
             "language": _first(d.get("dc_language")), "pub_place": _first(d.get("plmet_placeOfPublishing")),
             "series": group or _first(d.get("tech_newspaperTitle")), "issues": issues, "total": total}
    return Hit(portal="fbc_index", query=query, title=title, url=url, date=_date(d), kind=_kind(d),
               snippet=" · ".join(x for x in desc if x), image_url=_first(d.get("europeana_object")),
               holder=extra["provider"], signature=_first(d.get("plmet_callNumber")), rights=rights, extra=extra)


def search(http, query, *, years=None, place=None, limit=20, q=None, types=None, providers=None, open_access=False,
           collapse=True):
    """types: list from the shared vocabulary; providers: exact europeana_dataProvider names (facet_providers()).
    collapse=True returns one hit per newspaper / periodical title and library: extra["issues"] = matching issues
    (exact for grouped titles, counted within the fetched page otherwise). open_access=True leaves out restricted objects."""
    if q is not None:
        c = compile_query(q)
        query, params = c["query"], list(c["params"])
    else:
        query, params = _simple(query, years, place)
    params += [("fq", f) for f in _filters(types, providers, open_access)]
    if any(k == "fq" and v.startswith("single_date") for k, v in params):
        http.note("date filter: undated objects are left out (most Polona periodicals), year-only objects count as 1 January")
        if q is not None and {date_precision(q.date_from), date_precision(q.date_to)} & {"month", "day"}:
            http.note("month/day filter misses issues dated by year only")
    params.append(("fl", FIELDS))
    rows = max(1, min(limit, MAX_ROWS))
    if not collapse:
        docs, total = [], 0
        while len(docs) < limit:
            r = _solr(http, params + [("rows", rows), ("start", len(docs))])["response"]
            docs, total = docs + r["docs"], r["numFound"]
            if not r["docs"] or len(docs) >= total:
                break
        return [_hit(d, query, total) for d in docs[:limit]]
    g = _solr(http, params + [("fq", "tech_newspaperTitle:*"), ("rows", rows), ("group", "true"),
                              ("group.field", "tech_newspaperTitle"), ("group.limit", 1), ("group.ngroups", "true")]
              )["grouped"]["tech_newspaperTitle"]
    r = _solr(http, params + [("fq", "-tech_newspaperTitle:*"), ("rows", min(MAX_ROWS, max(rows * 3, 30)))])["response"]
    total = g["matches"] + r["numFound"]
    found = [(x["doclist"]["docs"][0], x["doclist"]["numFound"], x["groupValue"] or "") for x in g["groups"]
             if x["doclist"]["docs"]]
    found += [(d, 1, "") for d in r["docs"]]
    merged = {}                    # the same title spelled differently in one library = one hit
    for d, n, t in found:
        key = d["id"]
        if t or _kind(d) in ("newspaper", "periodical"):
            key = (_first(d.get("europeana_dataProvider")), series_title(t or _first(d.get("dc_title"))))
        if key in merged:
            merged[key][1] += n
        else:
            merged[key] = [d, n, t]
    found = [tuple(v) for v in merged.values()]
    order = dict(params).get("sort", "")
    if order:
        dated = [x for x in found if x[0].get("single_date")]
        dated.sort(key=lambda x: _first(x[0]["single_date"]), reverse=order.endswith("desc"))
        found = dated + [x for x in found if not x[0].get("single_date")]
    else:
        found.sort(key=lambda x: -(x[0].get("score") or 0))
    return [_hit(d, query, total, n, t) for d, n, t in found[:limit]]


def facet_providers(http, query, years=None, *, q=None, types=None, open_access=False):
    """{library name: number of matching objects}, largest first: which host libraries are worth searching."""
    params = list(compile_query(q)["params"]) if q is not None else _simple(query, years, None)[1]
    params = [(k, v) for k, v in params if k != "sort"] + [("fq", f) for f in _filters(types, None, open_access)]
    data = _solr(http, params + [("rows", 0), ("facet", "true"), ("facet.field", "europeana_dataProvider"),
                                 ("facet.limit", -1), ("facet.mincount", 1)])
    flat = data["facet_counts"]["facet_fields"]["europeana_dataProvider"]
    return dict(sorted(zip(flat[::2], flat[1::2]), key=lambda x: -x[1]))
