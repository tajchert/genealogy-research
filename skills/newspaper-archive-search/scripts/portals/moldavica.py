"""Moldavica, digital library of the National Library of the Republic of Moldova: old Bessarabian and Moldovan
periodicals (19th century - 1940s), Greenstone full-text index.

Open HTML search, no key (checked Dec 2026), 0.3 s; plain http (the https certificate does not match):
  GET /biblielmo?site=localhost&a=q&c=periodice&q=...&t=0|1&m=-1&o=<hits>&l=en&w=utf-8
One hit = one issue (title, year-month, number) with NO snippet and no downloadable text: open it and read the
page images. So there is no fetch_text.

Proved live by document counts: t=1 (any word) Ion Popescu 268, t=0 (all words) 63, Popescu 156; nonsense 0.
Traps: a quoted phrase gives 0; diacritics are exact (Chisinau and Chişinău differ: 2 197 and 823 word
occurrences; "Chisinău" 0), and the index uses cedilla ş ţ; no Cyrillic name was found (Попов 0); no date
filter (dates are checked here on the result list); NOT, wildcard, proximity not used.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds

BASE = "http://www.moldavica.bnrm.md/biblielmo"
PORTAL = {
    "id": "moldavica", "name": "Moldavica periodicals (National Library of Moldova)", "kinds": ["newspaper"],
    "regions": ["md", "ro"], "needs": "api", "key_env": None,
    "about": "Moldovan and Bessarabian titles",
    "status": "checked Dec 2026: open full-text search over old periodicals, issue-level hits without snippets",
    "manual_url": BASE + "?site=localhost&a=q&c=periodice&q={q}&t=0&l=en&w=utf-8",
    "syntax": {"or": "OR", "wildcard": None, "phrase": False, "max_terms": 4},
    "capabilities": {"boolean"},
}
_CEDILLA = str.maketrans("șȘțȚ", "şŞţŢ")


def _params(text, all_words=True, count=20):
    return {"site": "localhost", "a": "q", "c": "periodice", "q": text.translate(_CEDILLA),
            "t": "0" if all_words else "1", "m": "-1", "o": count, "l": "en", "w": "utf-8"}


def _words(t):
    return re.sub(r'["*?()]', " ", t).split()


def _wild(t):
    return bool(re.search(r"[*?]", t))


def _stems(plain, groups):
    """No usable wildcards: a stem is a different, narrower word. Drop stems when other terms remain (a group keeps
    its real forms); if only stems are left, search them literally. Returns (plain, groups, note)."""
    stems = [t for t in plain + [x for g in groups for x in g] if _wild(t)]
    if not stems:
        return plain, groups, ""
    real_plain = [t for t in plain if not _wild(t)]
    real_groups = [g for g in ([t for t in g if not _wild(t)] for g in groups) if g]
    named = ", ".join(dict.fromkeys(stems))
    if real_plain or real_groups:
        return real_plain, real_groups, f"no wildcards here: {named} left out of the query"
    return plain, groups, f"no wildcards here: only the literal stem of {named} was searched; give real forms"


def compile_query(q):
    """Query -> words; t=0 (all words) or, when the query is one OR group, t=1 (any word). Phrases become words."""
    uns = set()
    plain = list(q.all) + list(q.phrases) + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else [])
    plain, groups, note = _stems(plain, [list(g) for g in q.any if g])
    if note:
        uns.add("wildcard")
    if q.phrases or any(" " in t for t in plain):
        uns.add("phrase")
    any_mode = len(groups) == 1 and len(groups[0]) > 1 and not plain and all(" " not in t for t in groups[0])
    if any_mode:
        plain = groups[0]
    else:
        for g in groups:
            plain.append(g[0])
            if len(g) > 1:
                uns.add("group")
    text = q.raw or " ".join(dict.fromkeys(w for t in plain for w in _words(t)))
    lo, hi = date_bounds(q)
    if lo or hi:
        uns.add("date_day" if lo[5:] not in ("", "01-01") or hi[5:] not in ("", "12-31") else "date_year")
    for feat, v in (("not", q.exclude), ("near", q.near), ("fuzzy", q.fuzzy), ("title", q.titles),
                    ("language", q.language), ("pub_place", q.pub_place), ("region", q.region),
                    ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    params = _params(text, not any_mode)
    return {"query": text, "params": params, "unsupported": sorted(uns), "notes": [note] if note else [],
            "url": BASE + "?" + urllib.parse.urlencode(params)}


def _parse(html, query, url):
    if re.search(r"No matches for query", html):
        return []
    count = re.search(r"(\d+) documents? matched", html)
    rows = re.findall(r'alt="open this document.*?<a href="([^"]+)">(.*?)</a>(.*?)</tr>', html, re.S)
    if "Word count" not in html or not rows:
        raise FetchError(url, "unexpected response (no result list and no 'No matches')")
    hits = []
    for _, title, rest in rows:
        href = re.search(r"d=([A-Za-z]+[\d.]+)", _)
        if not href:
            continue
        date = re.search(r"document\.write\('(\d{4})(?:-(\d\d))?", rest)
        iso = "-".join(x for x in date.groups() if x) if date else ""
        number = clean_html(re.sub(r"<script.*?</script>", "", rest, flags=re.S)).strip(" -")
        name = clean_html(title)
        hits.append(Hit(
            portal="moldavica", query=query, kind="issue", title=f"{name} {iso} {number}".strip(), date=iso,
            url=f"{BASE}?site=localhost&a=d&c=periodice&d={href.group(1)}&l=en&w=utf-8", page="",
            snippet="words found somewhere in this issue (no text preview); read the page images",
            holder="Biblioteca Naţională a Republicii Moldova", signature=href.group(1),
            extra={"total": int(count.group(1)) if count else len(rows), "search_url": url}))
    return hits


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params, query = c["params"], c["query"]
        lo, hi = date_bounds(q)
        years = (int(lo[:4]) if lo else None, int(hi[:4]) if hi else None)
        notes = c["notes"]
    else:
        words = [w for w in query.split() if w != "AND"] + (place.split() if place and place.lower() not in
                                                          query.lower() else [])
        words, _, note = _stems(words, [])
        notes = [note] if note else []
        params = _params(" ".join(w for t in words for w in _words(t)))
    for note in notes:
        http.note(note)
    lo, hi = years or (None, None)
    params = dict(params, o=200 if (lo or hi or q is not None) else limit)
    url = BASE + "?" + urllib.parse.urlencode(params)
    hits = _parse(http.get_text(BASE, params=params), query, url)
    if lo or hi:
        total = hits[0].extra["total"] if hits else 0
        if total > len(hits):
            http.note(f"Moldavica: only {len(hits)} of {total} matching issues read before filtering by year")
        hits = [h for h in hits if not h.date or (lo or 0) <= int(h.date[:4]) <= (hi or 9999)]
    return hits[:limit]
