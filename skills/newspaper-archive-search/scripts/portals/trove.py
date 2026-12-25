"""Trove (National Library of Australia) — Australian newspapers 1803-1995, article-level OCR.

Needs a free API key in TROVE_API_KEY (register at https://trove.nla.gov.au/about/create-something/using-api);
the portal is skipped with a note when it is missing. API v3: GET /v3/result?category=newspaper, key in
the X-API-KEY header (checked Dec 2026: endpoint answers 401 "No API key found" without one; response
parsing follows the v3 documentation and is covered by an offline test on a hand-written fixture only,
because no key was available when this was written). One hit = one article with headline, paper, date,
page and a snippet; fetch_text() returns the full corrected OCR text of the article.
Query: words ANDed, "phrases", wildcard * allowed.

Advanced search (compile_query; NOT PROVEN LIVE - key-only, no key available; built from the official v3 OpenAPI
spec and docs, checked Dec 2026): q = Lucene-style text (AND / OR / NOT, "phrases", (groups), Kowal*, term~ fuzzy,
"a b"~N proximity) plus q-field `date:[lo TO hi]` (full ISO days); filters are separate params: l-title=<title id>,
l-state=<state>; sortby=dateAsc|dateDesc|relevance. Unsupported: language, pub_place.
"""
import os
import re
import urllib.parse

from portal_common import Hit, clean_html, date_bounds, fold

API = "https://api.trove.nla.gov.au/v3"
PORTAL = {
    "id": "trove", "name": "Trove (NLA, Australia)", "kinds": ["newspaper"], "regions": ["au", "world"],
    "needs": "key", "key_env": "TROVE_API_KEY",
    "about": "Australian articles 1803-1995",
    "status": "checked Dec 2026: v3 API needs a free key (401 without); parser untested live",
    "manual_url": "https://trove.nla.gov.au/search/category/newspapers?keyword={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    # declared from the documentation only (not proven live: key-only portal)
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "region", "sort"},
    "proven_live": False,
}
STATES = {"nsw": "New South Wales", "vic": "Victoria", "qld": "Queensland", "sa": "South Australia",
          "wa": "Western Australia", "tas": "Tasmania", "act": "ACT", "nt": "Northern Territory"}


def _tt(t, fuzzy=False):
    t = t.strip().replace('"', "")
    if " " in t:
        return f'"{t}"'
    return t + "~" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_query(q):
    """Query -> v3 /result params: q (Lucene text + date:[..] range), l-title, l-state, sortby. Not proven live."""
    uns, cl = set(), []
    cl += [_tt(t, q.fuzzy) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_tt(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _tt(g[0], q.fuzzy))
    for terms, dist in q.near:
        cl.append('"' + " ".join(terms) + f'"~{int(dist)}')
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_tt(q.place))
    text = q.raw or (" AND ".join(cl)) + "".join(f" NOT {_tt(t)}" for t in q.exclude)
    lo, hi = date_bounds(q)
    if lo or hi:
        text += f" AND date:[{lo + 'T00:00:00Z' if lo else '*'} TO {hi + 'T23:59:59Z' if hi else '*'}]"
    text = text.strip()
    params = [("q", text), ("category", "newspaper")]
    ids = [t.strip() for t in q.titles if re.fullmatch(r"\d+", t.strip())]
    if q.titles and len(ids) != len(q.titles):
        uns.add("title")
    params += [("l-title", i) for i in ids]
    if q.region:
        params.append(("l-state", STATES.get(q.region.lower(), q.region)))
    if q.sort in ("date_asc", "date_desc"):
        params.append(("sortby", "dateAsc" if q.sort == "date_asc" else "dateDesc"))
    for feat, v in (("language", q.language), ("pub_place", q.pub_place)):
        if v:
            uns.add(feat)
    url = "https://trove.nla.gov.au/search/category/newspapers?" + urllib.parse.urlencode(
        [("keyword", text)] + [(k, v) for k, v in params if k.startswith("l-")])
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def _headers():
    return {"X-API-KEY": os.environ.get("TROVE_API_KEY", "")}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params = list(c["params"])
        query = c["query"]
        if not any(k == "sortby" for k, _ in params):
            params.append(("sortby", "relevance"))
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        if years and (years[0] or years[1]):
            text += f" date:[{years[0] or 1803} TO {years[1] or 1995}]"
        params = {"q": text, "category": "newspaper", "sortby": "relevance"}
    extra = [("n", max(1, min(limit, 100))), ("encoding", "json")]
    params = params + extra if isinstance(params, list) else {**params, **dict(extra)}
    data = http.get_json(f"{API}/result", params=params, headers=_headers())
    hits = []
    for cat in data.get("category") or []:
        recs = cat.get("records") or {}
        total = recs.get("total")
        for a in (recs.get("article") or [])[:limit]:
            aid = str(a.get("id", ""))
            title = a.get("title") or {}
            paper = title.get("title", "") if isinstance(title, dict) else str(title)
            hits.append(Hit(
                portal="trove", query=query, kind="article", title=f"{a.get('heading') or '(no heading)'} — {paper}",
                date=a.get("date", ""), url=a.get("troveUrl") or f"https://nla.gov.au/nla.news-article{aid}",
                snippet=clean_html(a.get("snippet", "")), page=str(a.get("page", "") or ""),
                holder="National Library of Australia", rights="public domain (pre-1955) / see Trove",
                signature=f"nla.news-article{aid}", extra={"article_id": aid, "total": total}))
    return hits[:limit]


def fetch_text(http, hit):
    aid = hit.extra.get("article_id")
    if not aid:
        return ""
    data = http.get_json(f"{API}/newspaper/{aid}", params={"encoding": "json", "include": "articletext"},
                         headers=_headers())
    return clean_html(data.get("articleText") or data.get("text") or "")
