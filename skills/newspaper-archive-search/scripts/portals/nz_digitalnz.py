"""DigitalNZ API (api.digitalnz.org): New Zealand newspaper articles, mostly Papers Past, no key.

Papers Past's own site is behind a bot wall; this public API returns the same articles with the full OCR
text, so fetch_text needs no second request. One Hit = one article; date range up to 1945.
www.digitalnz.org robots.txt only limits Facebook bots.

Proved live Dec 2026 (result_count, category Newspapers): Kowalski 1185; Jan Kowalski 25 (AND);
"Kowalski company" 20 vs unquoted 837 (phrase); Kowalski OR Kowalska 1188; NOT Jan 1160 (= 1185-25);
Kowalsk* 1270; Kowalski~ 1383; "Jan Kowalski"~5 2; groups work; Wiśniewski = Wisniewski 11 (folded);
nonsense 0. and[date]=[1892-02-01 TO 1892-02-10] 32, one day 3; `*` as a bound gives HTTP 500;
and[collection][]=Evening Post 301, two titles need or[collection][] (329; two and[] give 0);
TRAPS: date= is ignored, and[year][]=[..] gives 0; sort=date&direction=asc|desc (first hit 1880-04-10 / 1945-06-29);
per_page max 100.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds, fold

API = "https://api.digitalnz.org/records.json"
PORTAL = {
    "id": "nz_digitalnz", "name": "Papers Past via DigitalNZ (New Zealand)", "kinds": ["newspaper"],
    "regions": ["nz"], "needs": "api", "key_env": None,
    "about": "Papers Past articles",
    "status": "checked Dec 2026: open API with full article text, newest hits 1945",
    "manual_url": "https://paperspast.natlib.govt.nz/newspapers?query={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "sort"},
}
FIELDS = "id,title,date,display_collection,publisher,fulltext,source_url,landing_url,rights"


def _t(t, fuzzy=False):
    t = t.replace('"', " ").strip()
    if " " in t:
        return f'"{t}"'
    return t + "~" if fuzzy and "*" not in t else t


def _group(g, fuzzy):
    return _t(g[0], fuzzy) if len(g) == 1 else "(" + " OR ".join(_t(x, fuzzy) for x in g) + ")"


def compile_query(q):
    """Query -> text (AND, OR groups, NOT, *, ~, "a b"~N), and[date] range, and/or[collection] titles, sort."""
    uns = set()
    if any("?" in t for t in list(q.all) + [x for g in q.any for x in g]):
        uns.add("wildcard")
    parts = [_t(t, q.fuzzy) for t in q.all] + [
        '"{}"'.format(p.replace('"', " ").strip()) for p in q.phrases] + [_group(g, q.fuzzy) for g in q.any if g]
    parts += [f'"{" ".join(ts)}"~{dist}' for ts, dist in q.near]
    if q.place:
        parts.append(_t(q.place))
    text = q.raw or " AND ".join(parts)
    text += "".join(f" NOT {_t(t)}" for t in q.exclude)
    params = [("text", text.strip()), ("and[category][]", "Newspapers")]
    lo, hi = date_bounds(q)
    if lo or hi:
        params.append(("and[date]", f"[{lo or '1800-01-01'} TO {hi or '2100-12-31'}]"))
    key = "or[collection][]" if len(q.titles) > 1 else "and[collection][]"
    params += [(key, t) for t in q.titles]
    for feat, v in (("language", q.language), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    if q.sort in ("date_asc", "date_desc"):
        params += [("sort", "date"), ("direction", "asc" if q.sort == "date_asc" else "desc")]
    return {"query": text.strip(), "params": params, "unsupported": sorted(uns),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text.strip()))}


def _snippet(text, query, width=130):
    """Cut around the first query word found in the article."""
    folded = fold(text)
    words = [w for w in re.findall(r"\w{3,}", fold(query)) if w not in ("and", "not")]
    spots = [folded.find(w) for w in sorted(words, key=len, reverse=True)]
    at = next((i for i in spots if i >= 0), 0)
    return text[max(0, at - width):at + width].strip()


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        query, params = c["query"], list(c["params"])
    else:
        text = query if not place or place.lower() in query.lower() else f"{query} {place}"
        params = [("text", text), ("and[category][]", "Newspapers")]
        if years and (years[0] or years[1]):
            params.append(("and[date]", f"[{years[0] or 1800}-01-01 TO {years[1] or 2100}-12-31]"))
    d = http.get_json(API, params=params + [("per_page", min(limit, 100)), ("fields", FIELDS)])
    s = d.get("search") if isinstance(d, dict) else None
    if not isinstance(s, dict) or "result_count" not in s:
        raise FetchError(API, "unexpected response (no search.result_count)")
    hits = []
    for r in s.get("results", [])[:limit]:
        title = r.get("title") or "?"
        paper = (r.get("publisher") or r.get("display_collection") or [""])
        paper = paper if isinstance(paper, str) else paper[0]
        dates = r.get("date") or [""]
        text = clean_html(r.get("fulltext") or "")
        url = r.get("landing_url") or r.get("source_url") or ""
        page = re.search(r"\.(\d+)\.\d+$", url)
        hits.append(Hit(
            portal="nz_digitalnz", query=query, kind="article", title=title, date=str(dates[0])[:10], url=url,
            snippet=_snippet(text, query), page=int(page.group(1)) if page else None,
            holder="National Library of New Zealand (Papers Past)", rights=str(r.get("rights") or ""),
            extra={"newspaper": paper, "total": s["result_count"], "text": text}))
    return hits


def fetch_text(http, hit):
    return hit.extra.get("text", "")
