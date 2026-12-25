"""UNT Aubrey newspaper collections: Texas Digital Newspaper Program and Oklahoma Digital Newspaper Program.

GET https://texashistory.unt.edu/explore/collections/TDNP/opensearch/?q=..&format=json[&pw=N]  (100 per page)
GET https://gateway.okhistory.org/explore/collections/ODNP/opensearch/?q=..&format=json
Documented OpenSearch feed, no key. Hits are issues (title, date, link), no page number, no OCR excerpt.

Measured on TX (checked Dec 2026): Kowalski 14197, "Kowalski Nowak" 77 (AND), "John Kowalski" in quotes 404,
NOT Nowak 14120 (= 14197 - 77), Kowalsk* 15045, Kowalsk? 14830, nonsense 0, "Kowalski date:1925" 199, diacritics folded.
Traps: the word OR is ignored (77, an AND) and "|" is unreliable; sort=, date=, start=, sdate=, fq= are all
silently ignored (14197); date ranges inside q give HTTP 400; ~ does nothing. Results are not in date order.
robots.txt: ClaudeBot is banned (training crawler); "*" has only path rules, Crawl-delay 3.
The HTML search and the OCR pages sit behind an Altcha challenge: no fetch_text, never bypass it.
"""
import re
import urllib.parse

from portal_common import FEATURES, FetchError, Hit, WallError, common_stem, date_bounds, query_features

# host: (region, collection)
HOSTS = {"texashistory.unt.edu": ("us-tx", "TDNP"), "gateway.okhistory.org": ("us-ok", "ODNP")}
STATE_NAMES = {"texas": "us-tx", "oklahoma": "us-ok"}
MAX_REQUESTS = 3
PORTAL = {
    "id": "unt_newspapers", "name": "Texas and Oklahoma Digital Newspaper Programs", "kinds": ["newspaper"],
    "regions": ["us-tx", "us-ok"], "needs": "api", "key_env": None,
    "about": "Texas and Oklahoma press",
    "status": "checked Dec 2026: open OpenSearch feed, issue hits without excerpts; manual URL not seen working",
    "manual_url": "https://texashistory.unt.edu/explore/collections/TDNP/browse/?q={q}&t=fulltext",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "not", "wildcard", "date_year", "region"},
}


def _region(value):
    v = (value or "").strip().lower()
    v = STATE_NAMES.get(v, v if v.startswith("us-") else f"us-{v}")
    return v if v in PORTAL["regions"] else ""


def _term(t):
    t = re.sub(r'["():|]', " ", t).strip().lstrip("-")
    return f'"{t}"' if " " in t else t


def _manual(text, region):
    url = PORTAL["manual_url"].format(q=urllib.parse.quote(text))
    if region == "us-ok":
        url = url.replace("texashistory.unt.edu", "gateway.okhistory.org").replace("/TDNP/", "/ODNP/")
    return url


def compile_query(q):
    """Words are ANDed, phrases quoted, NOT x, wildcards kept. An OR group becomes its common stem with * (or its
    first form) and is reported. Years go into search() as date:YYYY (up to 3 years) or are filtered locally."""
    uns = set()
    parts = [_term(t) for t in q.all] + [_term(p) for p in q.phrases]
    for g in [g for g in q.any if g]:
        if len(g) > 1:
            stem = common_stem(g)
            parts.append(stem or _term(g[0]))
            uns.update({"boolean"} | ({"group"} if "group" in query_features(q) else set()))
        else:
            parts.append(_term(g[0]))
    for terms, _ in q.near:
        parts += [_term(t) for t in terms]
        uns.add("near")
    if q.place:
        parts.append(_term(q.place))
    if q.raw:
        parts = [q.raw]
    text = " ".join(dict.fromkeys(p for p in parts if p))
    text += "".join(f" NOT {_term(t)}" for t in q.exclude)
    lo, hi = date_bounds(q)
    if (lo and lo[5:] != "01-01") or (hi and hi[5:] != "12-31"):
        uns.add("date_day")
    if q.region and not _region(q.region):
        uns.add("region")
    for feat, v in (("fuzzy", q.fuzzy), ("title", q.titles), ("pub_place", q.pub_place),
                    ("language", q.language), ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    params = {"q": text.strip()}
    years = [int(lo[:4]) if lo else None, int(hi[:4]) if hi else None]
    if any(years):
        params["years"] = years
    return {"query": text.strip(), "params": params, "unsupported": sorted(uns, key=FEATURES.index),
            "url": _manual(text.strip(), _region(q.region))}


def _page(http, host, text, pw):
    url = f"https://{host}/explore/collections/{HOSTS[host][1]}/opensearch/"
    params = {"q": text, "format": "json"}
    if pw > 1:
        params["pw"] = pw
    data = http.get_json(url, params)
    try:
        feed = data["feed"]
        entries = feed.get("entry", [])
        total = next((int(v) for k, v in feed.items() if k.lower().endswith("totalresults")), None)
    except (KeyError, TypeError, AttributeError, ValueError):
        raise FetchError(url, "unexpected response (no feed)")
    if not entries and total:
        raise FetchError(url, f"{total} results announced but no entries")
    return (entries if isinstance(entries, list) else [entries]), total


def _host_search(http, host, text, lo, hi, limit):
    """Entries inside lo..hi. Short ranges: one date:YYYY query per year; long ones: first pages, filtered."""
    years = list(range(lo, hi + 1)) if lo and hi and hi - lo < MAX_REQUESTS else []
    plan = [(f"{text} date:{y}", 1) for y in years] or [(text, n) for n in range(1, MAX_REQUESTS + 1)]
    found, lists, seen = [], 0, 0
    for words, pw in plan:
        entries, total = _page(http, host, words, pw)
        seen += len(entries)
        good = [e for e in entries
                if (not lo or str(e.get("dc:date", ""))[:4] >= str(lo))
                and (not hi or "" < str(e.get("dc:date", ""))[:4] <= str(hi))]
        found.append(good)
        if not years:
            last = len(entries) < 100 or (total is not None and seen >= total)
            if sum(map(len, found)) >= limit or last:
                break
    else:
        last = bool(years)
    flat = [f[i] for i in range(limit) for f in found if i < len(f)] if years else [e for f in found for e in f]
    if not years and (lo or hi) and not last and len(flat) < limit:
        if not flat:
            raise FetchError(f"https://{host}/", f"none of the first {seen} results is in {lo or ''}-{hi or ''}; "
                                                 "narrow --years to 3 years or fewer")
        http.note(f"{host}: years checked only on the first {seen} results")
    return flat[:limit]


def search(http, query, *, years=None, place=None, limit=20, q=None):
    only = ""
    if q is not None:
        c = compile_query(q)
        text, only = c["query"], _region(q.region)
        years, query = c["params"].get("years"), c["query"]
    else:
        text = query if not place or place.lower() in query.lower() else f"{query} {_term(place)}"
    lo, hi = (years or (None, None))
    if not text.strip():
        return []
    per_host, failed = [], []
    for host, (region, _) in HOSTS.items():
        if only and region != only:
            continue
        try:
            entries = _host_search(http, host, text, lo, hi, limit)
        except (WallError, FetchError) as e:
            failed.append(e)
            continue
        hits = []
        for e in entries:
            link = e.get("link") or ""
            if isinstance(link, dict):
                link = link.get("@href") or link.get("href") or ""
            if isinstance(link, list):
                link = link[0].get("@href", "") if link and isinstance(link[0], dict) else ""
            hits.append(Hit(portal=PORTAL["id"], query=query, title=str(e.get("title", "")), url=link,
                            date=str(e.get("dc:date", "")), kind="issue", holder=host,
                            extra={"ark": e.get("id", ""), "about": str(e.get("dc:description", ""))[:200]}))
        per_host.append(hits)
    out = [h[i] for i in range(limit) for h in per_host if i < len(h)][:limit]
    if failed:
        if not out:
            raise failed[0]
        http.note("not fully searched: " + "; ".join(str(e) for e in failed))
    return out
