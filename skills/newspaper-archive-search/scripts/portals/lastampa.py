"""Archivio storico La Stampa (Turin), 1867-2006, full-text OCR, Italian only. http only, no login.

One stateless GET: /?option=com_lastampa&task=search&mod=libera&Itemid=3&q_l=all&keywords=...
Without q_l the keywords are silently ignored (12,771,821 results).
Counts, checked Dec 2026: Kowalski 634; words are ANDed (Jan Kowalski 14); quotes = phrase ("Giuseppe Verdi" 22017
against 64894 for the words); NOT works (Kowalski NOT Jan 620 = 634 - 14); -Jan is ignored; OR works only in a pure
OR list (Kowalski OR Lewandowski 686), mixed with other words the whole query turns into OR; parentheses give the
whole archive; no wildcard; nonsense word 0. Accents count: Walesa 4084, Wałęsa 0, so Polish letters are folded to
ASCII (Italian grave accents kept). Dates: datePickerFrom + datePickerTo, day precision (09/11/1915 gives 1); one bound
alone gives 0, so the other is filled. q_h filters by paper (StampaSera 224), q_o sorts. 10 results per page.
"""
import html
import re
import urllib.parse

import portal_common as pc
from portal_common import FEATURES, FetchError, Hit, date_bounds, query_features

BASE = "http://www.archiviolastampa.it/"
PAPERS = ("LaStampa", "StampaSera", "Europa", "TuttoLibri", "TuttoScienze", "TorinoSette", "TuttoSoldi")

PORTAL = {
    "id": "lastampa",
    "name": "Archivio storico La Stampa (Italy, 1867-2006)",
    "kinds": ["newspaper"],
    "regions": ["it"],
    "needs": "api",
    "key_env": None,
    "about": "La Stampa 1867-2006",
    "status": "checked Dec 2026: scriptable GET, full-text OCR, free, no login",
    "manual_url": BASE + "?option=com_lastampa&task=search&mod=libera&Itemid=3&q_l=all&keywords={q}",
    "syntax": {"or": " OR ", "wildcard": "", "phrase": '"{}"', "max_terms": 12},
    "capabilities": {"phrase", "boolean", "not", "date_day", "date_year", "title", "sort"},
}

_FOLD = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def _term(t):
    t = t.translate(_FOLD).replace("*", "").replace("?", "").replace("(", " ").replace(")", " ")
    t = " ".join(t.replace('"', "").split())
    return f'"{t}"' if " " in t else t


def _it_day(iso):
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def _unwild(words, notes):
    """AND-ed words: the engine has no wildcard, so drop Kowal* when other words remain (a bare stem would
    narrow the search); alone, search the literal stem and say so."""
    wild = [w for w in words if "*" in w or "?" in w]
    rest = [w for w in words if w not in wild]
    if not wild:
        return words
    if rest:
        notes.append(f"no wildcard: {', '.join(wild)} left out")
        return rest
    notes.append(f"no wildcard: only the literal stem of {', '.join(wild)} was searched")
    return [w.replace("*", "").replace("?", "") for w in wild]


def _raw(raw, notes):
    """--query text: fold Polish letters and handle wildcards like the structured path."""
    tokens = re.findall(r'"[^"]*"|[^\s]+', raw.translate(_FOLD))
    ops = [t for t in tokens if t in ("AND", "OR", "NOT")]
    if not ops:
        return " ".join(_unwild(tokens, notes))
    text = " ".join(tokens)
    if "*" in text or "?" in text:
        notes.append("no wildcard: only the literal stem was searched")
    return text.replace("*", "").replace("?", "")


def compile_query(q):
    uns = query_features(q) & {"wildcard", "fuzzy", "near", "pub_place", "language", "region"}
    words = list(q.all) + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else [])
    groups = [g for g in q.any if g]
    ored, notes = "", []
    if len(groups) == 1 and len(groups[0]) > 1 and not (words or q.phrases):
        ored = " OR ".join(dict.fromkeys(_term(t) for t in groups[0]))
        if any("*" in t or "?" in t for t in groups[0]):
            notes.append("no wildcard: only literal stems were searched")
    else:
        words += [g[0] for g in groups]
        if any(len(g) > 1 for g in groups):
            uns |= {f for f in ("boolean", "group") if f in query_features(q)}
    if q.raw:
        text = _raw(q.raw, notes)
    else:
        text = " ".join([ored] if ored else [_term(t) for t in _unwild(words, notes)]
                        + [f'"{p.translate(_FOLD)}"' for p in q.phrases])
        text += "".join(f" NOT {_term(t)}" for t in q.exclude)
    params = {"option": "com_lastampa", "task": "search", "mod": "libera", "Itemid": "3", "q_l": "all",
              "keywords": text.strip()}
    a, b = date_bounds(q)
    if a or b:
        params["datePickerFrom"] = _it_day(a or "1867-01-01")
        params["datePickerTo"] = _it_day(b or "2006-12-31")
    if q.titles:
        match = [p for p in PAPERS if p.lower() == q.titles[0].replace(" ", "").lower()]
        if match:
            params["q_h"] = match[0]
        if not match or len(q.titles) > 1:
            uns.add("title")
    if q.sort in ("date_asc", "date_desc"):
        params["q_o"] = q.sort.replace("_", " ")
    return {"query": text.strip(), "params": params, "notes": notes, "unsupported": sorted(uns, key=FEATURES.index),
            "url": BASE + "?" + urllib.parse.urlencode(params)}


def _clean(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def _parse(body, query, url):
    """(total, hits); raises when the page is neither a result list nor the no-result page."""
    m = re.search(r"Risultati\s*(?:<[^>]+>\s*)*\d+\s*-\s*\d+\s*(?:<[^>]+>\s*)*di\s*(?:<[^>]+>\s*)*([\d.]+)",
                  body)
    if not m:
        if "Nessun risultato" in body:
            return 0, []
        raise FetchError(url, "La Stampa: page has no result count and no 'Nessun risultato'")
    total = int(m.group(1).replace(".", ""))
    hits = []
    # the last item of a page has class "search_item search_item_last"; short untitled items ("Notizia a pagina 1")
    # have a plain link in <dt> instead of article_link
    for block in re.split(r'<li class="search_item[^"]*">', body)[1:]:
        a = (re.search(r'<a href="([^"]+)"[^>]*class="article_link">(.*?)</a>', block, re.S)
             or re.search(r'<dt>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', block, re.S))
        if not a:
            continue
        foot = re.search(r'<dd class="footer">\s*<span>(.*?)</span>', block, re.S)
        foot = _clean(foot.group(1)) if foot else ""
        snip = re.search(r'<dd class="abstract">(.*?)</dd>', block, re.S)
        day = re.search(r"(\d\d)/(\d\d)/(\d{4})", foot)
        page = re.search(r"pagina (\d+)", foot)
        aid = re.search(r"articleid,([^/]+)", a.group(1))
        hits.append(Hit(portal="lastampa", query=query, title=f"{_clean(a.group(2))} ({foot.split(' ')[0]})",
                        url=html.unescape(a.group(1)),
                        date=f"{day.group(3)}-{day.group(2)}-{day.group(1)}" if day else "",
                        kind="article", snippet=_clean(snip.group(1)) if snip else "",
                        page=page.group(1) if page else "", holder="La Stampa",
                        extra={"total": total, "article_id": aid.group(1) if aid else ""}))
    if total and not hits:
        raise FetchError(url, "La Stampa: results counted but none parsed (page layout changed?)")
    return total, hits


def search(http, query, *, years=None, place=None, limit=20, q=None):
    q = q if q is not None else pc.Query(raw=query)
    c = compile_query(q)
    params = dict(c["params"])
    if years and "datePickerFrom" not in params and (years[0] or years[1]):
        params["datePickerFrom"] = f"01/01/{years[0] or 1867}"
        params["datePickerTo"] = f"31/12/{years[1] or 2006}"
    if place and not q.place:
        params["keywords"] += f" {_term(place)}"
    if not params["keywords"]:
        return []
    for note in c["notes"]:
        http.note(note)
    hits = []
    for n in range(min(3, (limit + 9) // 10)):
        p = dict(params, limit="10", limitstart=str(n * 10)) if n else params
        url = BASE + "?" + urllib.parse.urlencode(p)
        total, found = _parse(http.get_text(url), query, url)
        if total > 10_000_000:
            raise FetchError(url, "La Stampa ignored the keywords (whole archive returned)")
        hits += found
        if len(hits) >= min(total, limit):
            break
    return hits[:limit]


def fetch_text(http, hit):
    aid = hit.extra.get("article_id")
    if not aid:
        return ""
    url = f"{BASE}component/option,com_lastampa/task,search/Itemid,3/action,detail/id,{aid}/"
    body = http.get_text(url)
    start = body.find('<div class="body"')
    m = re.search(r'<p class="abstract">(.*?)</p>', body[max(start, 0):], re.S)
    if start < 0 or not m:
        raise FetchError(url, "La Stampa: article page without text block")
    return _clean(m.group(1))
