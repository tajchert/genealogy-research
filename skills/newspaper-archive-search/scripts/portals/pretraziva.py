"""Pretraživa digitalna biblioteka (University Library "Svetozar Marković", Belgrade): Serbian newspapers,
magazines and books from the early 19th century on, over 1.7 million OCR pages (pretraziva.rs).

Open HTML search, no key (checked Dec 2026), 0.2-1 s; robots.txt closes only /download/ (not used here):
  GET /pretraga?search=&results=10|100&sort=score|date_asc|date_desc&path=<slug|*>&dateFrom=&dateTo=[&fuzzy=on]
One hit = one page with a snippet; fetch_text() reads the page text at /prikaz/<title>/<date>/<page>.
Pages of in-copyright items appear in the results with no text and no link.

Proved live by hit counts: Kovačević = kovacevic = Ковачевић 35 261 (Latin and Cyrillic are one search,
diacritics folded); two words are ANDed 9 556 = `Petar AND Kovačević`; phrase "Petar Kovačević" 182;
OR 137 518; NOT / -word 25 705; "A B" OR "A C" 1 207 (OR of phrases works); nonsense 0.
Dates dd.mm.yyyy or a bare year: 1900-1918 2 443, March 1914 4; path=branik 532; sort=date_asc starts 1852;
fuzzy=on 35 490 (7 s). Traps: brackets do not group (`Petar AND (A OR B)` = the count of `Petar`); wildcards are
unreliable (Kovačev* 1 251, far fewer than Kovačević); "a b"~5 gave fewer hits than the phrase (not proximity).
Not supported: place of publication, language, region.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds

BASE = "https://pretraziva.rs"
PORTAL = {
    "id": "pretraziva", "name": "Pretraživa digitalna biblioteka (Serbia)", "kinds": ["newspaper"],
    "regions": ["rs", "ba", "me", "hr", "mk"], "needs": "api", "key_env": None,
    "about": "Serbian press",
    "status": "checked Dec 2026: open HTML search, full-text snippets and page text, 0.2-1 s",
    "manual_url": BASE + "/pretraga?search={q}&results=100&sort=score&path=%2A&dateFrom=&dateTo=",
    "syntax": {"or": "OR", "wildcard": None, "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "boolean", "not", "fuzzy", "date_day", "date_year", "title", "sort"},
}


def _term(t):
    t = re.sub(r'["()*?~]', " ", t).strip()
    return f'"{t}"' if " " in t else t


def _day(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}."


def _params(text, lo="", hi="", path="*", sort="score", fuzzy=False):
    p = {"search": text, "results": 10, "sort": sort, "path": path, "dateFrom": lo, "dateTo": hi}
    if fuzzy:
        p["fuzzy"] = "on"
    return p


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
    """Query -> form fields. One OR group is applied only when it is the whole query (brackets do not group);
    otherwise its first form is sent and `group` reported. Wildcard stems: see _stems()."""
    uns = set()
    plain = list(q.all) + list(q.phrases) + [t for terms, _ in q.near for t in terms]
    if q.near:
        uns.add("near")
    if q.place:
        plain.append(q.place)
    plain, groups, note = _stems(plain, [list(g) for g in q.any if g])
    if note:
        uns.add("wildcard")
    words = [_term(t) for t in plain]
    if len(groups) == 1 and len(groups[0]) > 1 and not words and not q.exclude:
        words = [" OR ".join(_term(t) for t in groups[0])]
    else:
        for g in groups:
            words.append(_term(g[0]))
            if len(g) > 1:
                uns.add("group")
    text = q.raw or " ".join(dict.fromkeys(w for w in words if w))
    text += "".join(f" NOT {_term(t)}" for t in q.exclude)
    lo, hi = date_bounds(q)
    path = "*"
    if q.titles:
        if len(q.titles) == 1 and re.fullmatch(r"[a-z0-9-]+", q.titles[0].strip()):
            path = q.titles[0].strip()
        else:
            uns.add("title")
    for feat, v in (("language", q.language), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    sort = q.sort if q.sort in ("date_asc", "date_desc") else "score"
    params = _params(text, _day(lo) if lo else "", _day(hi) if hi else "", path, sort, q.fuzzy)
    return {"query": text, "params": params, "unsupported": sorted(uns), "notes": [note] if note else [],
            "url": BASE + "/pretraga?" + urllib.parse.urlencode(params)}


def _parse(html, query, url):
    if "ništa nije pronađeno" in html or "ништа није пронађено" in html:
        return []
    total = re.search(r"od ([\d.]+) pronađen", html)
    block = re.search(r'<ul[^>]*id="results-list">(.*?)</ul>', html, re.S)
    if not total or not block:
        raise FetchError(url, "unexpected response (no result list and no 'nothing found' message)")
    hits = []
    for item in block.group(1).split("<li>")[1:]:
        h3 = re.search(r"<h3[^>]*>(.*?)</h3>", item, re.S)
        if not h3:
            continue
        head = h3.group(1)
        title = re.search(r"<span>(?:<span>)?([^<]+)</span>", head)
        date = re.search(r'<time datetime="([^"]+)"', head)
        page = re.search(r"strana (\d+)", head)
        viewer = re.search(r'href="([^"]+)"', head)
        text = re.search(r'href="(https://pretraziva\.rs/prikaz/[^"]+)"', item)
        snippet = clean_html((re.search(r"<p>(.*?)</p>", item, re.S) or [None, ""])[1])
        hidden = "autorskih prava" in snippet
        if hidden:
            snippet = "text hidden (in copyright); ask the library for the physical copy"
        name = clean_html(title.group(1)) if title else "?"
        day = date.group(1) if date else ""
        link = (text.group(1) if text else viewer.group(1) if viewer else url).replace("&amp;", "&")
        hits.append(Hit(
            portal="pretraziva", query=query, kind="newspaper-page", title=f"{name} {day}".strip(), date=day,
            url=link, snippet=snippet, page=page.group(1) if page else "",
            holder="Univerzitetska biblioteka „Svetozar Marković“",
            extra={"total": int(total.group(1).replace(".", "")), "hidden": hidden, "search_url": url,
                   "viewer": viewer.group(1).replace("&amp;", "&") if viewer else ""}))
    return hits


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params, query = c["params"], c["query"]
        for note in c["notes"]:
            http.note(note)
    else:
        text = query.strip()
        if _wild(text):
            words = text.split()
            real = [w for w in words if not _wild(w) and w not in ("AND", "OR", "NOT")]
            text = " ".join(real) if real else re.sub(r"[*?]", "", text)
            http.note("no wildcards here: " + ("stems left out of the query" if real else
                                               "only the literal stem was searched; give real forms"))
        if place and place.lower() not in text.lower():
            text += f" {_term(place)}"
        lo, hi = years or (None, None)
        params = _params(text, str(lo or ""), str(hi or ""))
    params = dict(params, results=10 if limit <= 10 else 100)
    url = BASE + "/pretraga?" + urllib.parse.urlencode(params)
    return _parse(http.get_text(BASE + "/pretraga", params=params), query, url)[:limit]


def fetch_text(http, hit):
    if "/prikaz/" not in hit.url:
        return ""
    html = http.get_text(hit.url)
    m = re.search(r'<div id="text"[^>]*>(.*?)</div>', html, re.S)
    if not m:
        raise FetchError(hit.url, "no text block on the page")
    return clean_html(m.group(1).replace("</p>", "\n"))
