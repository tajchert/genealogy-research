"""Europeana Newspapers — full-text (OCR) search across national libraries' newspaper collections.

The photo skill's `europeana` adapter searches metadata only. Full text lives on a separate host
(newspapers.eanadev.org, same API shape as api.europeana.eu, profile=hits returns OCR selectors with
prefix / exact / suffix context). Demo key `api2demo` works (rate-limited); set EUROPEANA_API_KEY to use
your own free key. One hit = one issue (or page) with the matched OCR context; the hit's `url` is the
holder's viewer (ANNO, Delpher, digar, periodika.lv, ...). fetch_text() returns the OCR contexts of all
selectors the index returned for that issue (not the full page) — follow the link for the scan.
Checked Dec 2026. Query syntax: Lucene (AND/OR/NOT, "phrases", "a b"~N, Kowal*, term~1).

Advanced search (compile_query; proved live Dec 2026, totalResults with the demo key, rows=1):
  Wilhelmina 66 057; "Koningin Wilhelmina" 295 < Koningin AND Wilhelmina 29 470; Wilhelmina OR Emma 192 030;
  Wilhelmina NOT Emma 49 044; (Wilhelmina OR Emma) AND Koningin 35 572; Wilhelm* 482 400; "Koningin
  Wilhelmina"~0 295 < ~1 298 < ~10 520; Wilhelmin~1 90 905 > exact 66 057 (fuzzy; ~ on other words can answer
  504, so --fuzzy may need a retry); qf=proxy_dcterms_issued:[1925-01-01 TO 1925-12-31] 71, [1925-03-01 TO
  1925-03-31] 1, [1916-03-30 TO 1916-03-30] 4 (day precision; the YEAR/when fields still match nothing);
  qf=title:"Bozner Nachrichten" 72, title:"Volkszeitung" 107, title:("Bozner Nachrichten" OR "Volkszeitung") 179;
  qf=LANGUAGE:de 11 031 (nl 44 624); qf=COUNTRY:Germany 10 472 (Netherlands 44 624); sort=proxy_dcterms_issued
  asc|desc gives 1705 first / 1945 first. Not supported: place of publication.
"""
import os
import re
import urllib.parse

from portal_common import Hit, date_bounds, fold

API = "https://newspapers.eanadev.org/api/v2/search.json"
PORTAL = {
    "id": "europeana_news", "name": "Europeana Newspapers (full text)", "kinds": ["newspaper"],
    "regions": ["eu", "at", "de", "lv", "ee", "fi", "pl", "cz", "nl", "fr"], "needs": "api",
    "key_env": "EUROPEANA_API_KEY",
    "about": "national libraries of Europe (Austria, Netherlands, Latvia, Estonia, Finland …), issue level",
    "status": "checked Dec 2026: open API with demo key api2demo; OCR hit contexts via profile=hits",
    "manual_url": "https://www.europeana.eu/en/search?query={q}&qf=collection%3Anewspaper&api=fulltext",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "language", "region", "sort"},
}


def _contexts(sel_list):
    out = []
    for s in sel_list or []:
        pre, ex, suf = s.get("prefix", ""), s.get("exact", ""), s.get("suffix", "")
        out.append(re.sub(r"\s+", " ", f"{pre}**{ex}**{suf}").strip())
    return out


COUNTRIES = {"nl": "Netherlands", "de": "Germany", "fi": "Finland", "lv": "Latvia", "at": "Austria",
             "pl": "Poland", "ee": "Estonia", "lu": "Luxembourg", "fr": "France", "cz": "Czechia"}


def _lt(t, fuzzy=False):
    """One Lucene term: phrase quotes if it has spaces, ~1 when fuzzy (not on wildcards / short words)."""
    t = t.strip().replace('"', "")
    if " " in t:
        return f'"{t}"'
    return t + "~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_query(q):
    """Query -> Lucene `query` plus `qf` filters: LANGUAGE:xx, COUNTRY:Name, title:(...), proxy_dcterms_issued
    day range, `sort=proxy_dcterms_issued asc|desc`. Place of publication is not indexed (not applied)."""
    uns, cl = set(), []
    cl += [_lt(t, q.fuzzy) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_lt(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _lt(g[0], q.fuzzy))
    for terms, dist in q.near:
        if any(re.search(r"[*?]", t) for t in terms):
            cl.append("(" + " AND ".join(terms) + ")")
            uns.add("near")
        else:
            cl.append('"' + " ".join(terms) + f'"~{int(dist)}')
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_lt(q.place))
    text = q.raw or (" AND ".join(cl) or "*") + "".join(f" NOT {_lt(t)}" for t in q.exclude)
    qf = []
    lo, hi = date_bounds(q)
    if lo or hi:
        qf.append(f"proxy_dcterms_issued:[{lo or '*'} TO {hi or '*'}]")
    if q.titles:
        ts = " OR ".join('"' + t.replace('"', "") + '"' for t in q.titles)
        qf.append(f"title:({ts})")
    if q.language:
        qf.append(f"LANGUAGE:{q.language.lower()}")
    if q.region:
        qf.append(f"COUNTRY:{COUNTRIES.get(q.region.lower(), q.region)}")
    if q.pub_place:
        uns.add("pub_place")
    params = [("query", text)] + [("qf", f) for f in qf]
    if q.sort in ("date_asc", "date_desc"):
        params.append(("sort", "proxy_dcterms_issued " + ("asc" if q.sort == "date_asc" else "desc")))
    url = "https://www.europeana.eu/en/search?" + urllib.parse.urlencode(
        [("query", text), ("qf", "collection:newspaper"), ("api", "fulltext")] + [("qf", f) for f in qf])
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    adv = compile_query(q) if q is not None else None
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    filt = bool(years and (years[0] or years[1])) and adv is None
    # no date field on this host (YEAR/when filters match nothing): over-fetch, filter on the date in the title
    params = [("wskey", os.environ.get("EUROPEANA_API_KEY") or "api2demo")] + (
        adv["params"] if adv else [("query", q)]) + [
        ("rows", 100 if filt else max(1, min(limit, 100))), ("profile", "hits")]
    if adv:
        query = adv["query"]
    data = http.get_json(API, params=params)
    by_id = {h.get("scope"): _contexts(h.get("selectors")) for h in data.get("hits") or []}
    hits = []
    for it in data.get("items") or []:
        if len(hits) >= limit:
            break
        title = (it.get("title") or ["(untitled)"])[0]
        ctx = by_id.get(it.get("id"), [])
        date = ""
        m = re.search(r"(\d{4}-\d{2}-\d{2})", title)
        if m:
            date = m.group(1)
        if filt and date and not ((years[0] or 0) <= int(date[:4]) <= (years[1] or 9999)):
            continue
        shown = (it.get("edmIsShownAt") or [""])[0] or (it.get("guid") or "")
        hits.append(Hit(
            portal="europeana_news", query=query, kind="issue", title=title, date=date, url=shown,
            snippet=" … ".join(ctx[:3]), image_url=(it.get("edmPreview") or [""])[0],
            holder=", ".join(it.get("dataProvider") or []), rights=", ".join(it.get("rights") or []),
            extra={"europeana_id": it.get("id"), "europeana_url": (it.get("guid") or "").split("?")[0],
                   "contexts": ctx, "country": it.get("country"), "total": data.get("totalResults")}))
    return hits


def fetch_text(http, hit):
    """OCR contexts returned by the full-text index for this issue (no extra request)."""
    return "\n\n".join(hit.extra.get("contexts") or [])
