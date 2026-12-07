"""CompGen Verlustlisten 1. Weltkrieg (des.genealogy.net): name index of the Prussian/German casualty lists.

Not a newspaper but the loss lists the German army published in the Verlustlisten (1914-1919), entered by
volunteers; 1,227 Wrobel entries, 28 Schmidt from Kattowitz. One hit = one entry (kind "list-entry"): name,
place of origin (German spelling, often "Dorf, Kreisstadt"), list + unit, status (gefallen, verwundet, vermisst),
page + issue + date, and a scan of the printed page. Austro-Hungarian lists are NOT here: they are in ANNO
(`--portals anno --title Verlustliste`).

Search (plain GET, no key, no wall, 0.1-0.2 s, checked Dec 2026):
  GET /eingabe-verlustlisten/search/index?lastname=&firstname=&value01=<Ort>&value02=<Liste>&value03=<Reg>
      &value04=<Status>&value05=<GOV-Id>&value06=&value08=&value09=&pageValue01=&pageValue02=<Datum>
      &pageName=&search=Search[&page=N]        (50 rows per page, page is 0-based)
  ALL parameters must be present, blank or not: leaving blank ones out returns no result table.
Proved live: Wrobel 1 227; Wrob* 1 230 (a trailing * is a wildcard); Wrobel + Ort Kattowitz 87 (Ort matches whole
words: "Neudorf, Kattowitz" matches Kattowitz, "Katto" does not, "Katto*" does); Wrobel + firstname Johann 157;
pageValue02=1915 -> 319 (year), 191* -> 1 224 (decade). Not usable: firstname Jan (0: the lists give the German
form Johann), a day (1915-03* gave no count). Diacritics do not match: Wróbel -> 0, so names are folded to ASCII
(ł -> l, ó -> o); the place must be the German name of the time (Kattowitz, Lemberg, Posen), see --place-forms.
Detail page /search/show/<id> carries the entry; the scan is files.genealogy.net/verlustlisten/<page>.jpeg.
"""
import re
import urllib.parse

from portal_common import Hit, clean_html, fold

BASE = "https://des.genealogy.net/eingabe-verlustlisten/search/index"
SHOW = "https://des.genealogy.net/search/show/"
SCAN = "https://files.genealogy.net/verlustlisten/{page}.jpeg"
PORTAL = {
    "id": "compgen_verlustlisten", "name": "CompGen Verlustlisten 1914-1919 (German army casualty lists)",
    "kinds": ["newspaper"], "regions": ["de", "pl", "fr"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: plain GET HTML table, no wall, 0.1-0.2 s; German spellings only, no diacritics",
    "manual_url": BASE + "?lastname={q}&firstname=&value01=&value02=&value03=&value04=&value05=&value06="
                         "&value08=&value09=&pageValue01=&pageValue02=&pageName=&search=Search",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 2},
    "capabilities": {"wildcard", "pub_place", "date_year"},
}
FIELDS = ("lastname", "firstname", "value01", "value02", "value03", "value04", "value05", "value06", "value08",
          "value09", "pageValue01", "pageValue02", "pageName")
MAX_PLACES = 3


def _ascii(s):
    return re.sub(r"[^\w*?\- ]", "", fold(s or "")).strip()


def names_from(query=None, q=None):
    """(surname, given) from an advanced Query (near / any / all) or a legacy '"Given Surname"' string."""
    if q is not None:
        for terms, _d in q.near:
            if len(terms) >= 2:
                return terms[-1], terms[0]
        place = fold(q.place or "")
        for g in q.any:
            if g and not (place and any(fold(t) == place for t in g)):    # skip the place-forms group
                return g[0], ""
        if q.all:
            return q.all[-1], (q.all[0] if len(q.all) > 1 else "")
        if q.phrases:
            query = q.phrases[0]
        elif q.raw:
            query = q.raw
    parts = re.sub(r'["()]', " ", query or "").replace(" OR ", " ").split()
    return (parts[-1], parts[0]) if len(parts) > 1 else ((parts[0], "") if parts else ("", ""))


def _places(q, place):
    """German place candidates: the --place-forms group first non-first forms (GOV lists pol first), else place."""
    out = []
    if q is not None:
        for g in q.any:
            if q.place and any(fold(t) == fold(q.place) for t in g):
                out = [t for t in g if t.isascii()] or list(g)
        place = q.place or place
    return list(dict.fromkeys(out + ([place] if place else [])))[:MAX_PLACES + 1]


def _year_arg(q, years):
    """pageValue02: one year, a decade as 191*, else "" (a wider range cannot be expressed)."""
    lo = hi = None
    if q is not None:
        lo, hi = (int(q.date_from[:4]) if q.date_from else None), (int(q.date_to[:4]) if q.date_to else None)
    elif years:
        lo, hi = years
    if lo and hi and lo == hi:
        return str(lo), False
    if lo and hi and lo // 10 == hi // 10 and lo % 10 == 0 and hi % 10 == 9:
        return f"{lo // 10}*", False
    return "", bool(lo or hi)


def _params(sur, given, place, year, page=0):
    p = [("lastname", _ascii(sur)), ("firstname", _ascii(given)), ("value01", _ascii(place) if place else ""),
         ("value02", ""), ("value03", ""), ("value04", ""), ("value05", ""), ("value06", ""), ("value08", ""),
         ("value09", ""), ("pageValue01", ""), ("pageValue02", year or ""), ("pageName", ""), ("search", "Search")]
    return p + ([("page", page)] if page else [])


def compile_query(q):
    """Query -> index form: surname (and given name), German place, year / decade. Boolean text, phrases, NOT,
    near and title cannot be applied (it is a name index); a date range wider than a year or decade is post-filtered."""
    sur, given = names_from(q=q)
    places = _places(q, "")
    year, wide = _year_arg(q, None)
    uns = set()
    if wide:
        uns.add("date_year")
    for feat, bad in (("not", q.exclude), ("title", q.titles), ("language", q.language), ("region", q.region)):
        if bad:
            uns.add(feat)
    params = _params(sur, given, places[0] if places else "", year)
    url = BASE + "?" + urllib.parse.urlencode(params)
    return {"query": " ".join(x for x in (given, sur) if x), "params": params, "unsupported": sorted(uns),
            "url": url, "places": places}


def _num(html):
    m = re.search(r"Es wurden <span>([^<]*)</span>", html)
    return int(re.sub(r"\D", "", m.group(1)) or 0) if m else 0


def parse_rows(html):
    rows = []
    for tr in re.findall(r"<tr>\s*<td>\s*<a href=\"/search/show/\d+\".*?</tr>", html, re.S):
        eid = re.search(r"/search/show/(\d+)", tr).group(1)
        cells = [clean_html(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)][1:]
        if len(cells) < 14:
            continue
        keys = ("lastname", "firstname", "place", "list", "regiment", "status", "gov_id", "rank", "note1", "note2",
                "born", "issue", "date", "page")
        rows.append(dict(zip(keys, cells), id=eid))
    return rows


def _get(http, params):
    return http.get_text(BASE, params=params)


def search(http, query, *, years=None, place=None, limit=20, q=None):
    sur, given = names_from(query, q)
    if not sur:
        return []
    year, _wide = _year_arg(q, years)
    places = _places(q, place) or [""]
    seen, hits, total = set(), [], 0
    for pl in places:
        html = _get(http, _params(sur, given, pl, year)) if given else ""
        if given and not _num(html):          # the lists use German first names (Jan -> Johann): retry without
            html = ""
        if not html:
            html = _get(http, _params(sur, "", pl, year))
        total += _num(html)
        for r in parse_rows(html):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            full = " ".join(x for x in (r["firstname"], r["lastname"]) if x)
            where = r["place"] + (f" [{r['regiment']}]" if r["regiment"] else "")
            bits = [b for b in (r["status"], r["list"], r["rank"], r["note1"], r["note2"], f"b. {r['born']}" if r["born"] else "") if b]
            hits.append(Hit(
                portal="compgen_verlustlisten", query=f"{given} {sur}".strip(), title=f"{full}, {where}",
                url=SHOW + r["id"], date=r["date"], kind="list-entry", snippet="; ".join(bits),
                image_url=SCAN.format(page=r["page"]) if r["page"] else "", holder="CompGen / DES",
                signature=r["gov_id"], page=r["page"],
                extra={"name": full, "lastname": r["lastname"], "firstname": r["firstname"], "place": r["place"],
                       "regiment": r["regiment"], "list": r["list"], "status": r["status"], "year": r["date"][:4],
                       "page": r["page"], "issue": r["issue"], "gov_id": r["gov_id"], "total": total,
                       "query_place": pl}))
        if len(hits) >= limit:
            break
    return hits[:limit]


def fetch_text(http, hit):
    """The entry page as plain text (the page number, issue, date and every field of the row)."""
    html = http.get_text(hit.url)
    m = re.search(r"Page Number.*?(?=Report a transcription)", clean_html(html), re.S)
    return (m.group(0) if m else clean_html(html)[:800]).strip() + f"\nScan: {hit.image_url}"
