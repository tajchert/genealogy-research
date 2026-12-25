"""Chronicling America (Library of Congress) — US newspapers 1770-1963, page-level OCR (loc.gov JSON API).

Polish-American press is in here too (e.g. Dziennik Chicagoski, Kuryer Polski, Ameryka-Echo runs).
STATUS (checked Dec 2026): from the machine this was written on, www.loc.gov and chroniclingamerica.loc.gov
answered every automated request (curl, Python, headless Chromium) with a Cloudflare "Just a moment..."
challenge, so the adapter stops with WallError and hands the user the one-click search URL. The
parsing below follows the documented loc.gov collection JSON (`fo=json`, results[] with title / date /
url / description / image_url) and is covered by an offline test on a hand-written fixture only. If the
site lets your connection through, search and fetch_text work as written; if not, nothing is bypassed.

Advanced search (compile_query; NOT PROVEN LIVE - walled, built from the loc.gov API documentation, Dec 2026):
q = words / "phrases" / OR / -NOT (loc.gov search is Solr-like: AND is implicit); dates=lo/hi (ISO days);
fa=language:<name>, fa=location_state:<state>, fa=number_lccn:<sn id> (paper); sb=date | date_desc (sort).
Unsupported: wildcard, fuzzy, proximity, pub_place.
"""
import re
import urllib.parse

from portal_common import Hit, WallError, clean_html, date_bounds, detect_wall, fold

API = "https://www.loc.gov/collections/chronicling-america/"
PORTAL = {
    "id": "chronam", "name": "Chronicling America (LoC)", "kinds": ["newspaper"], "regions": ["us"],
    "needs": "api", "key_env": None,
    "about": "US press 1770-1963",
    "walled": True,
    "status": "checked Dec 2026: Cloudflare challenge on loc.gov for scripts/headless browser -> WallError + manual URL; "
              "parser untested live",
    "manual_url": "https://www.loc.gov/collections/chronicling-america/?q={q}",
    "syntax": {"or": "OR", "wildcard": None, "phrase": True, "max_terms": 4},
    # declared from the documentation only (walled, not proven live)
    "capabilities": {"phrase", "boolean", "group", "not", "date_day", "date_year", "title", "language", "region",
                     "sort"},
    "proven_live": False,
}
LANGNAMES = {"en": "english", "pl": "polish", "de": "german", "fr": "french", "es": "spanish", "it": "italian",
             "yi": "yiddish", "cs": "czech", "sv": "swedish", "nl": "dutch", "ru": "russian", "lt": "lithuanian"}


def _ct(t):
    t = t.strip().replace('"', "")
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> loc.gov collection params: q, dates=lo/hi, fa=language:/location_state:/number_lccn:, sb=sort.
    Wildcards, fuzzy, proximity and place of publication are not applied. Not proven live (walled)."""
    uns = set()
    cl = [_ct(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_ct(t) for t in g) + ")" if len(g) > 1 else _ct(g[0]))
    for terms, _ in q.near:
        cl += [_ct(t) for t in terms]
        uns.add("near")
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_ct(q.place))
    if any(re.search(r"[*?]", t) for t in q.all + [x for g in q.any for x in g]):
        uns.add("wildcard")
    text = q.raw or " ".join(cl) + "".join(f" -{_ct(t)}" for t in q.exclude)
    params = [("q", text.strip()), ("fo", "json")]
    lo, hi = date_bounds(q)
    if lo or hi:
        params.append(("dates", f"{lo or '1770-01-01'}/{hi or '1963-12-31'}"))
    for t in q.titles:
        if re.fullmatch(r"sn\d{8}", t.strip()):
            params.append(("fa", f"number_lccn:{t.strip()}"))
        else:
            uns.add("title")
    if q.language:
        params.append(("fa", f"language:{LANGNAMES.get(q.language.lower(), q.language.lower())}"))
    if q.region:
        params.append(("fa", f"location_state:{q.region.lower()}"))
    if q.sort in ("date_asc", "date_desc"):
        params.append(("sb", "date" if q.sort == "date_asc" else "date_desc"))
    for feat, v in (("fuzzy", q.fuzzy), ("pub_place", q.pub_place)):
        if v:
            uns.add(feat)
    url = API + "?" + urllib.parse.urlencode([p for p in params if p[0] != "fo"])
    return {"query": text.strip(), "params": params, "unsupported": sorted(uns), "url": url}


def _first(v):
    return (v[0] if isinstance(v, list) and v else v) or ""


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params = list(c["params"]) + [("c", max(1, min(limit, 100))), ("at", "results,pagination")]
        query = c["query"]
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        params = {"q": text, "fo": "json", "c": max(1, min(limit, 100)), "at": "results,pagination"}
        if years and (years[0] or years[1]):
            params["dates"] = f"{years[0] or 1770}/{years[1] or 1963}"
    data = http.get_json(API, params=params)
    if not isinstance(data, dict):
        raise WallError(API + "?" + urllib.parse.urlencode(params))
    total = (data.get("pagination") or {}).get("total")
    hits = []
    for r in (data.get("results") or [])[:limit]:
        url = r.get("url") or r.get("id") or ""
        m = re.search(r"/(?:resource|lccn)/(sn\d+)/(\d{4}-\d{2}-\d{2})/ed-(\d+)/(?:seq-(\d+)|\?sp=(\d+))?", url)
        lccn, date, ed, seq = (m.group(1), m.group(2), m.group(3), m.group(4) or m.group(5)) if m else ("", "", "", "")
        desc = r.get("description") or r.get("snippet") or ""
        hits.append(Hit(
            portal="chronam", query=query, kind="newspaper-page", title=_first(r.get("title")) or "(untitled)",
            date=r.get("date") or date, url=url, snippet=clean_html(" ".join(desc) if isinstance(desc, list) else desc),
            image_url=_first(r.get("image_url")), page=seq or "", holder="Library of Congress",
            signature=lccn, rights="public domain",
            extra={"lccn": lccn, "edition": ed, "seq": seq, "date": date, "total": total}))
    return hits


def fetch_text(http, hit):
    """Page OCR via the long-standing ChronAm text URL (redirects to loc.gov)."""
    x = hit.extra
    if not (x.get("lccn") and x.get("date") and x.get("seq")):
        return ""
    url = (f"https://chroniclingamerica.loc.gov/lccn/{x['lccn']}/{x['date']}/ed-{x.get('edition') or 1}"
           f"/seq-{x['seq']}/ocr.txt")
    text = http.get_text(url)
    if detect_wall(text, {}):
        raise WallError(url)
    return text
