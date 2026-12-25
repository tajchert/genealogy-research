"""Internet Archive — full-text (OCR) search inside the `newspapers` collection and other scanned texts.

Good for Polish-American / Polish diaspora papers (e.g. Odsiecz, Dziennik Chicagoski runs, Ameryka-Echo
scans) and any digitised periodical volume. Open API, no key: the search-inside service behind
archive.org's "Search full text" (services/search/beta/page_production, found Dec 2026).
One hit = one page (hit.page = page index in the scan; OCR highlight in `snippet`). fetch_text()
downloads the item's `*_djvu.txt` (can be MBs; cached) and returns the text around the matched phrase.
Query syntax: words ANDed, "phrases"; quotes recommended for names. Polish diacritics: OCR often drops them.

Advanced search (compile_query; proved live Dec 2026, response.body.hits.total in the newspapers collection;
counts without a filter are capped/approximate, so the proofs below use year:1925, 205 hits for Wilhelmina):
  Wilhelmina Emma year:1925 129 (words ANDed); -Emma 76 (= 205 - 129, so NOT works); (Wilhelmina OR Emma)
  year:1925 5 278 (OR needs the capital word and parentheses; a plain OR binds the year to the last clause only);
  "Wilhelmina of queen" 0 vs the same words unquoted 4 (phrase); queen Wilhelm* 828 (wildcard *, not ?);
  Wilhelmina~ year:1925 228 > 205 and Wilhelmin~1 257 (fuzzy); year:[1925 TO 1926] 442, year:[1925 TO *] 10 784
  (year precision only: date: ranges answer HTTP 400); language:Dutch 10 277 vs German 8; title:"Financial
  Times" 14 and identifier:FinancialTimes1992UKEnglish 2 (only that paper); sort=date:asc|desc returns 1900 /
  1990 first. Not applied: proximity ("a b"~N changes nothing reliably), place of publication, region.
"""
import re
import urllib.parse

from portal_common import Hit, date_bounds, fold

LANGS = {"en": "English", "nl": "Dutch", "de": "German", "fr": "French", "pl": "Polish", "ru": "Russian",
         "es": "Spanish", "it": "Italian", "la": "Latin", "yi": "Yiddish", "uk": "Ukrainian", "cs": "Czech",
         "sv": "Swedish", "da": "Danish", "lt": "Lithuanian", "hu": "Hungarian", "he": "Hebrew"}


def _it(t, fuzzy=False):
    t = t.strip().replace('"', "")
    if " " in t:
        return f'"{t}"'
    return t + "~" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_query(q):
    """Query -> user_query text: words ANDed, "phrases", (a OR b) groups, -NOT, Kowal*, term~ fuzzy, then
    year:[a TO b], title:/identifier:, language:Name filters; sort=date:asc|desc. Day dates are checked on
    hit.date afterwards; proximity, place of publication and region are not applied."""
    uns, cl = set(), []
    cl += [_it(t, q.fuzzy) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_it(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _it(g[0], q.fuzzy))
    for terms, _ in q.near:
        cl += [_it(t) for t in terms]
        uns.add("near")
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_it(q.place))
    text = q.raw or " ".join(cl) + "".join(f" -{_it(t)}" for t in q.exclude)
    if any("?" in t for t in q.all + [x for g in q.any for x in g]):
        uns.add("wildcard")
    flt = []
    lo, hi = date_bounds(q)
    if lo or hi:
        flt.append(f"year:[{lo[:4] or 1000} TO {hi[:4] or '*'}]")
        if (lo and lo[5:] != "01-01") or (hi and hi[5:] != "12-31"):
            uns.add("date_day")
    if q.titles:
        ts = [f"identifier:{t}" if re.fullmatch(r"[\w.\-]*\d[\w.\-]*", t.strip()) else
              'title:"' + t.replace('"', "") + '"' for t in q.titles]
        flt.append("(" + " OR ".join(ts) + ")" if len(ts) > 1 else ts[0])
    if q.language:
        lang = LANGS.get(q.language.lower(), q.language if q.language.istitle() else "")
        if lang:
            flt.append(f"language:{lang}")
        else:
            uns.add("language")
    for feat, v in (("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    user_query = " ".join(([f"({text})" if flt and (" " in text) else text] if text else []) + flt)
    params = {"user_query": user_query}
    if q.sort in ("date_asc", "date_desc"):
        params["sort"] = "date:" + ("asc" if q.sort == "date_asc" else "desc")
    url = "https://archive.org/search?" + urllib.parse.urlencode(
        [("query", user_query), ("sin", "TXT"), ("and[]", 'collection:"newspapers"')]
        + ([("sort", "date" if q.sort == "date_asc" else "-date")] if "sort" in params else []))
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}

API = "https://archive.org/services/search/beta/page_production/"
PORTAL = {
    "id": "internet_archive", "name": "Internet Archive (full-text newspapers)", "kinds": ["newspaper"],
    "regions": ["us", "ca", "diaspora", "world"], "needs": "api", "key_env": None,
    "about": "its newspapers collection (Polish-American papers, Odsiecz, Chicago Tribune …), page level",
    "status": "checked Dec 2026: open JSON full-text search, ~1-3 s; djvu.txt per volume",
    "manual_url": "https://archive.org/search?query={q}&sin=TXT&and%5B%5D=collection%3A%22newspapers%22",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "date_year", "title", "language",
                     "sort"},
}


def search(http, query, *, years=None, place=None, limit=20, collection="newspapers", q=None):
    extra = {}
    if q is not None:
        c = compile_query(q)
        text, extra, query = c["params"]["user_query"], {k: v for k, v in c["params"].items() if k != "user_query"}, c["query"]
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        if years and (years[0] or years[1]):
            text += f" AND year:[{years[0] or 1500} TO {years[1] or 2100}]"
    data = http.get_json(API, params={
        "service_backend": "fts", "user_query": text, "page_type": "collection_details",
        "page_target": collection, "hits_per_page": max(1, min(limit, 100)), "page": 1,
        "aggregations": "false", **extra})
    body = data.get("response", {}).get("body", {}).get("hits", {})
    hits = []
    for h in (body.get("hits") or [])[:limit]:
        f = h.get("fields", {})
        ident = f.get("identifier", "")
        pg = f.get("page_num")
        text = " … ".join(h.get("highlight", {}).get("text", [])[:3])
        snippet = re.sub(r"\{\{\{(.*?)\}\}\}", r"**\1**", text)
        date = (f.get("date") or "")[:10] or (str(f.get("year")) if f.get("year") else "")
        url = f"https://archive.org/details/{ident}"
        if pg is not None:
            url += f"/page/n{pg}/mode/2up?q={urllib.parse.quote(query)}"
        hits.append(Hit(
            portal="internet_archive", query=query, kind="newspaper-page", title=f.get("title", ident),
            date=date, url=url, snippet=snippet, page=str(pg) if pg is not None else "",
            holder=", ".join(f.get("creator") or []) if isinstance(f.get("creator"), list) else f.get("creator", ""),
            signature=ident,
            extra={"identifier": ident, "basename": f.get("file_basename"), "filename": f.get("filename"),
                   "total": body.get("total")}))
    return hits


def _windows(text, needles, width=1500, max_win=3):
    spans = []
    for n in needles:
        for m in re.finditer(re.escape(n), text, re.I):
            a, b = max(0, m.start() - width), min(len(text), m.end() + width)
            if not any(a < y and b > x for x, y in spans):
                spans.append((a, b))
            if len(spans) >= max_win:
                break
        if len(spans) >= max_win:
            break
    return [text[a:b] for a, b in sorted(spans)]


def fetch_text(http, hit):
    """OCR text around the matched words, taken from the item's full text file (<basename>_djvu.txt)."""
    ident, base = hit.extra.get("identifier"), hit.extra.get("basename")
    if not (ident and base):
        return ""
    url = f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(base)}_djvu.txt"
    text = http.get_text(url)
    needles = re.findall(r"\*\*(.+?)\*\*", hit.snippet) or [w for w in re.findall(r"\w{4,}", hit.query)]
    wins = _windows(text, list(dict.fromkeys(needles)))
    return "\n\n[…]\n\n".join(wins) if wins else text[:4000]
