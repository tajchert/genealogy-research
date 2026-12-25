"""National Library of Greece newspaper archive, efimeris.nlg.gr (http only, no login). Greek-script OCR index.

POST /ns/search.asp with the hidden form fields of the site; answers paper, date, page and a viewer link, no text.
Proven in the browser and by script, checked Dec 2026: words are ORed ("Βενιζέλος ξζψωξζ" returns pages; AND, &
and + change nothing); accent-insensitive (Βενιζελος works); a quoted phrase finds nothing; Latin "Kowalski" 0;
nonsense 0 ("Δεν βρέθηκαν σελίδες"). Dates d/m/yyyy, day precision (January 1920 gives 25-31/1 first); one bound
alone is HTTP 500, so the other is filled. Cols_Newspapers picks papers (108,124 together works); cur_page pages.
No total is shown. Wildcard is unreliable (Βενιζ* gave 1 page in January 1920). Results come by relevance.
robots.txt: none (404).
"""
import html
import re

import portal_common as pc
from portal_common import FEATURES, FetchError, Hit, date_bounds, query_features

URL = "http://efimeris.nlg.gr/ns/search.asp"
PAPERS = {"126": "ΑΚΡΟΠΟΛΙΣ", "64": "ΕΛΕΥΘΕΡΙΑ", "108": "ΕΜΠΡΟΣ", "124": "ΜΑΚΕΔΟΝΙΑ", "65": "ΡΙΖΟΣΠΑΣΤΗΣ",
          "123": "ΣΚΡΙΠ", "106": "ΤΑΧΥΔΡΟΜΟΣ"}

PORTAL = {
    "id": "efimeris_nlg",
    "name": "National Library of Greece newspaper archive (efimeris, 1883-1983)",
    "kinds": ["newspaper"],
    "regions": ["gr"],
    "needs": "api",
    "key_env": None,
    "about": "7 Greek dailies 1883-1983",
    "status": "checked Dec 2026: scriptable form POST, Greek words only, any-word match, no text in results",
    "manual_url": "http://efimeris.nlg.gr/ns/main.html",
    "syntax": {"or": " ", "wildcard": "", "phrase": "{}", "max_terms": 8},
    "capabilities": {"boolean", "date_day", "date_year", "title"},
}


def compile_query(q):
    used = query_features(q)
    uns = used & {"phrase", "not", "wildcard", "fuzzy", "near", "pub_place", "language", "region", "sort"}
    groups = [g for g in q.any if g]
    must = list(q.all) + [w for p in q.phrases for w in p.split()] + [t for ts, _ in q.near for t in ts]
    must += [q.place] if q.place else []
    notes = []
    if q.raw:
        words = q.raw.replace('"', " ").split()
    elif len(groups) == 1 and not must:
        words = groups[0]
    else:
        # the site cannot require several words, so send the most distinctive one only
        words = must + [g[0] for g in groups]
        if len(words) > 1:
            words = [q.near[0][0][-1] if q.near else max(words, key=len)]  # a name query ends in the surname
            notes.append(f"the site cannot require several words: only '{words[0]}' was searched")
            uns |= used & {"group", "boolean"}
    text = " ".join(dict.fromkeys(w.strip("*?") for w in words if w.strip("*?")))
    if text and not re.search(r"[\u0370-\u03ff\u1f00-\u1fff]", text):
        notes.append("the index is Greek script: write the name in Greek letters")
    cols = []
    for title in q.titles:
        cols += [k for k, v in PAPERS.items() if title == k or title.upper() in v]
    if q.titles and not cols:
        uns.add("title")
    cols = ",".join(dict.fromkeys(cols or PAPERS))
    a, b = date_bounds(q)
    params = {"title": text, "Cols_Newspapers": cols, "date_from": _day(a or "1883-01-01") if a or b else "",
              "date_to": _day(b or "1983-12-31") if a or b else ""}
    return {"query": text, "params": params, "notes": notes, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"]}


def _day(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d}/{m}/{y}"


def _form(params, page, pagelen):
    data = {"efim": "0", "query": "", "cur_page": str(page), "katig": "0", "enot": "0", "croppdf": "0",
            "orderby": "SCORE", "pagelen": str(pagelen), "action_sign": "*", "stemtype": "0", "anyorder": "1",
            "maxresults": "1000", "dist": "3", "ov_dist": "3", "and_grade": "5", "or_grade": "2",
            "cols": params["Cols_Newspapers"], "searchtype": "1", "sign": "", "series": "", "ektasi": ""}
    data.update(params)
    return data


def _parse(body, query):
    rows = re.findall(r"<tr><td align=\"right\">\d+</td>(.*?)</tr>", body, re.S)
    if not rows:
        if "Δεν βρέθηκαν σελίδες" in body:
            return []
        raise FetchError(URL, "efimeris: neither result rows nor the no-pages message")
    hits = []
    for row in rows:
        plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", row)).split())
        m = re.search(r"Έντυπο: (.+?), Φύλλο: (\d+)/(\d+)/(\d{4}), σελ\.: (\d+)", plain)
        link = re.search(r'href="(http[^"]+pdfwin_ftr\.asp[^"]+)"', row)
        if not (m and link):
            raise FetchError(URL, "efimeris: result row not understood (layout changed?)")
        paper, d, mo, y, page = m.groups()
        hits.append(Hit(portal="efimeris_nlg", query=query, title=f"{paper} {d}/{mo}/{y} σελ. {page}",
                        url=html.unescape(link.group(1)), date=f"{y}-{int(mo):02d}-{int(d):02d}",
                        kind="newspaper-page", page=page, holder="National Library of Greece"))
    return hits


def search(http, query, *, years=None, place=None, limit=20, q=None):
    q = q if q is not None else pc.Query(raw=query)
    if place and not q.place:
        q = pc.Query(**dict(vars(q), place=place))
    c = compile_query(q)
    params = dict(c["params"])
    if years and not params["date_from"] and (years[0] or years[1]):
        params["date_from"] = f"1/1/{years[0] or 1883}"
        params["date_to"] = f"31/12/{years[1] or 1983}"
    if not params["title"]:
        return []
    for note in c["notes"]:
        http.note(note)
    hits, pagelen = [], min(limit, 50)
    for page in (1, 2):
        found = _parse(http.post_form(URL, _form(params, page, pagelen)), query)
        hits += found
        if len(hits) >= limit or len(found) < pagelen:
            break
    return hits[:limit]
