"""NLR (Russian National Library, St Petersburg): union catalogue of Russian-empire periodicals, gubernia vedomosti,
pamyatnye knizhki and adres-kalendari (Primo, primo.nlr.ru). CATALOGUE records, not OCR text: use it to find out
which titles and years exist and where (call number, digitised or not), then open them on the holding portal.

Open JSON API behind the Primo UI (found by logging its XHR, checked Dec 2026), two plain GETs, no cookie needed:
  1. GET /primo_library/libweb/webservices/rest/v1/guestJwt/07NLR?isGuest=true&lang=ru_RU&viewId=07NLR_VU1
     -> an anonymous guest token (the same one the site gives every visitor; valid ~24 h, refreshed per run)
  2. GET /primo_library/libweb/webservices/rest/primo-explore/v1/pnxs?q=any,contains,<text>&qInclude=<facets>&sort=...
     with  Authorization: Bearer <token>  -> {"info": {"total": N}, "docs": [{"pnx": {"display": {...}}}]}
Proved live Dec 2026 on "Седлец" (496 records): phrase ("Седлец Варшава" 86 -> 1), boolean OR (Седлец OR Люблин 2163),
group ((Седлец OR Люблин) AND Варшава 416), NOT (Седлец NOT Варшава 410 = 496-86; "AND NOT" gives 0), wildcard
(Седлецк* 3707, Седле?ц 468), date_year (facet_searchcreationdate [1900 TO 1917]: 142; sorted, all inside),
title (;title,contains,календарь: 32), language (facet_lang pol/rus), sort (date desc / dateAsc asc).
Not supported: near, fuzzy. PRE-1918 ORTHOGRAPHY: catalogue titles are modern, but descriptions may not be:
"Сѣдлецъ" 238 vs "Седлец" 496 records.
"""
import re
import time
import urllib.parse

from portal_common import FEATURES, Hit, date_bounds, query_features

SITE = "https://primo.nlr.ru"
REST = SITE + "/primo_library/libweb/webservices/rest"
VID = "07NLR_VU1"
PORTAL = {
    "id": "nlr", "name": "NLR catalogue (Russian National Library, Primo)", "kinds": ["newspaper"],
    "regions": ["ru", "pl", "ua", "by", "lt", "lv", "ee"], "needs": "api", "key_env": None,
    "about": "St Petersburg catalogue: which titles and years exist, call numbers",
    "status": "checked Dec 2026: open JSON API with anonymous guest token, 0.3-1 s; catalogue records only (no OCR)",
    "manual_url": SITE + "/primo-explore/search?query=any,contains,{q}&tab=default_tab&search_scope=default_scope"
                         "&vid=" + VID + "&lang=ru_RU",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "date_year", "title", "language", "sort"},
}
ISO3 = {"ru": "rus", "pl": "pol", "uk": "ukr", "en": "eng", "de": "ger", "fr": "fre", "be": "bel", "lt": "lit",
        "la": "lat", "it": "ita", "yi": "yid", "he": "heb", "cs": "cze", "lv": "lav", "et": "est"}
SORTS = {"date_desc": "date", "date_asc": "dateAsc"}


def _bucket(http=None):
    """Token cache key: the guest token lives ~24 h and responses are cached 7 days, so ask anew every 12 h.
    Offline replay and --record use the fixed key 0, so a recorded fixture can be replayed on any later day."""
    if http is not None and (getattr(http, "offline", False) or getattr(http, "record_dir", None)):
        return 0
    return int(time.time() // 43200)


def _t(t):
    t = re.sub(r"[,;]", " ", t).strip()
    return f'"{t}"' if " " in t else t


def _facets(lo, hi, language):
    f = []
    if lo or hi:
        f.append(f"facet_searchcreationdate,exact,[{(lo or '1000')[:4]} TO {(hi or '2100')[:4]}]")
    if language:
        f.append(f"facet_lang,exact,{ISO3.get(language.lower(), language.lower())}")
    return "|,|".join(f)


def compile_query(q):
    """Query -> pnxs params: q = `any,contains,<AND/OR/NOT text>[;title,contains,"<title>"]...`, qInclude facets for the
    year range and language, sort (date desc / dateAsc). near, fuzzy, day dates, pub_place and region are post-filtered."""
    uns = query_features(q) - set(PORTAL["capabilities"])
    cl = [_t(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_t(t) for t in g) + ")" if len(g) > 1 else _t(g[0]))
    for terms, _ in q.near:
        cl.extend(_t(t) for t in terms)
    if q.place and q.place.lower() not in " ".join(cl).lower():
        cl.append(_t(q.place))
    text = q.raw or (" AND ".join(dict.fromkeys(cl)) + "".join(f" NOT {_t(t)}" for t in q.exclude)).strip()
    if text.startswith("NOT ") or not text:
        text = text or "*"
    qs = "any,contains," + text + "".join(f';title,contains,"{t}"' for t in q.titles)
    lo, hi = date_bounds(q)
    params = {"q": qs, "qInclude": _facets(lo, hi, q.language), "sort": SORTS.get(q.sort, "rank")}
    url = PORTAL["manual_url"].format(q=urllib.parse.quote(text))
    return {"query": text, "params": params, "unsupported": sorted(uns, key=FEATURES.index), "url": url}


def _token(http):
    tok = http.get_json(f"{REST}/v1/guestJwt/07NLR", params={"isGuest": "true", "lang": "ru_RU", "viewId": VID,
                                                             "t": _bucket(http)})
    return tok if isinstance(tok, str) else ""


def _first(d, key):
    v = d.get(key)
    return (v[0] if isinstance(v, list) and v else v) or ""


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        text, params = c["query"], dict(c["params"])
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        text = re.sub(r"[,;]", " ", text)
        params = {"q": "any,contains," + text, "sort": "rank",
                  "qInclude": _facets(str(years[0] or "") if years else "", str(years[1] or "") if years else "", "")}
    tok = _token(http)
    params.update(blendFacetsSeparately="false", getMore=0, inst="07NLR", lang="ru_RU", limit=min(max(limit, 1), 50),
                  newspapersActive="true", newspapersSearch="false", offset=0, pcAvailability="true", qExclude="",
                  refEntryActive="false", rtaLinks="true", scope="default_scope", skipDelivery="Y",
                  tab="default_tab", vid=VID)
    data = http.get_json(f"{REST}/primo-explore/v1/pnxs", params=params,
                         headers={"Authorization": f"Bearer {tok}"})
    total = (data.get("info") or {}).get("total")
    hits = []
    for doc in data.get("docs") or []:
        pnx = doc.get("pnx") or {}
        d, ctl = pnx.get("display") or {}, pnx.get("control") or {}
        rid = _first(ctl, "recordid")
        if not rid:
            continue
        avail = _first(pnx.get("display") or {}, "availlibrary") or _first(pnx.get("display") or {}, "lds02")
        snippet = "; ".join(x for x in (_first(d, "creator"), _first(d, "publisher"), _first(d, "description"),
                                        _first(d, "lds02") and "call no. " + _first(d, "lds02")) if x)
        hits.append(Hit(
            portal="nlr", query=text, title=re.sub(r"\s+", " ", _first(d, "title")).strip()[:200],
            url=f"{SITE}/primo-explore/fulldisplay?docid={rid}&context=L&vid={VID}&lang=ru_RU",
            date=_first(d, "creationdate"), kind="other", snippet=snippet[:300],
            holder="Russian National Library (NLR), St Petersburg", signature=_first(d, "lds02") or rid,
            extra={"record_id": rid, "type": _first(d, "type"), "language": _first(d, "language"), "total": total,
                   "available": bool(avail)}))
        if len(hits) >= limit:
            break
    return hits
