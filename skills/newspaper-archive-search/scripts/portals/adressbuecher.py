"""CompGen Adressbücher (adressbuecher.genealogy.net): transcribed German city directories 1800s-1940s.

One hit = one directory entry (kind "list-entry"): family + given name, occupation, place, street address, year,
and (when a scan exists) the book page. Mostly the German east and its cities (Danzig, Breslau, Posen, Stettin,
Königsberg, Berlin ...): the place to find where a family lived, what they did and who lived at the same address.

Search (plain GET, no key, no wall, 0.2-0.3 s, checked Dec 2026):
  GET /search?name=&givenName=&occupation=&placeName=&placeId=&address=&companyName=[&page=N][&sort=year][&bookId=]
  (rows: /entry/<uuid>, 50 per page; a header line "Es wurden <span>1.050</span> Einträge gefunden.")
Proved live: Wrobel 1 050; Wrobel + placeName Danzig 46; Wrob* 1 505 (prefix wildcard; a trailing * on a whole
word adds nothing); Wrobel + givenName Adalbert 2; occupation must be the exact printed word (Fleischer -> none,
"Elektromonteur" works); `Wróbel` -> 0, so names are folded to ASCII (ł -> l). Anubis: default "Mozilla" UAs get a proof-of-work page, so requests send an honest tool UA. Not supported: dates (the form has
no year field; the year is in the hit and --years is post-filtered), boolean / phrase / near.
Entry page /entry/<uuid>: book title, page ("Einw-416"), GOV id of the place, scan link; its error form holds a
captcha, which this adapter never touches.
"""
import re
import urllib.parse

from portal_common import Hit, WallError, clean_html, fold

BASE = "https://adressbuecher.genealogy.net"
PORTAL = {
    "id": "adressbuecher", "name": "CompGen Adressbücher (German city directories)", "kinds": ["newspaper"],
    "regions": ["de", "pl", "ru", "lt", "cz"], "needs": "api", "robots": "closed", "key_env": None,
    "about": "transcribed city directories (Danzig, Breslau, Posen, Stettin, Königsberg, Berlin …): occupation, street, year, book page",
    "status": "robots.txt closes the site (checked Dec 2026): manual unless --robots ignore. checked Dec 2026: plain GET HTML table, no wall, 0.2-0.3 s; ASCII names, German place names",
    "manual_url": BASE + "/search?name={q}&givenName=&occupation=&placeName=&placeId=&address=&companyName=",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 2},
    "capabilities": {"wildcard", "pub_place"},
}
MAX_PLACES = 3
# The site's Anubis filter challenges every "Mozilla/..." user agent (the runner's default) with a proof-of-work
# page and lets plain API-style agents through: identify honestly as a tool instead.
UA = {"User-Agent": "genealogy-research-skill/1.0 (polite research tool)"}


def _get(http, url, params=None):
    body = http.get_text(url, params=params, headers=UA)
    if "Making sure you" in body[:3000] and "not a bot" in body[:3000]:     # Anubis still challenges: a real wall
        raise WallError(url, "Anubis proof-of-work challenge")
    return body


def _ascii(s):
    return re.sub(r"[^\w*?\- ]", "", fold(s or "")).strip()


def names_from(query=None, q=None):
    """(surname, given) from a Query (near / any / all) or a legacy '"Given Surname"' string."""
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
        query = (q.phrases[0] if q.phrases else q.raw) or ""
    parts = re.sub(r'["()]', " ", query or "").replace(" OR ", " ").split()
    return (parts[-1], parts[0]) if len(parts) > 1 else ((parts[0], "") if parts else ("", ""))


def _places(q, place):
    out = []
    if q is not None:
        for g in q.any:
            if q.place and any(fold(t) == fold(q.place) for t in g):
                out = [t for t in g if t.isascii()] or list(g)
        place = q.place or place
    return list(dict.fromkeys(out + ([place] if place else [])))[:MAX_PLACES + 1]


def _params(sur, given, place, occupation="", page=0):
    p = [("name", _ascii(sur)), ("givenName", _ascii(given)), ("occupation", occupation),
         ("placeName", _ascii(place) if place else ""), ("placeId", ""), ("address", ""), ("companyName", "")]
    return p + ([("page", page)] if page else [])


def compile_query(q):
    """Query -> name + given name + place (German form). No dates, booleans or phrases: those are post-filtered."""
    sur, given = names_from(q=q)
    places = _places(q, "")
    uns = {f for f, v in (("date_year", q.date_from or q.date_to), ("not", q.exclude), ("title", q.titles),
                          ("language", q.language), ("region", q.region)) if v}
    params = _params(sur, given, places[0] if places else "")
    return {"query": " ".join(x for x in (given, sur) if x), "params": params, "unsupported": sorted(uns),
            "url": BASE + "/search?" + urllib.parse.urlencode(params), "places": places}


def _num(html):
    m = re.search(r"Es wurden <span>([^<]*)</span>", html)
    return int(re.sub(r"\D", "", m.group(1)) or 0) if m else 0


def parse_rows(html):
    rows = []
    for tr in re.findall(r'<tr[^>]*data-id="[0-9a-f-]+".*?</tr>', html, re.S):
        eid = re.search(r'data-id="([0-9a-f-]+)"', tr).group(1)
        cells = [clean_html(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(cells) < 7:
            continue
        rows.append({"id": eid, "scan": "📘" in tr, "lastname": cells[1], "firstname": cells[2],
                     "occupation": cells[3], "place": cells[4], "address": cells[5], "year": cells[6]})
    return rows


def search(http, query, *, years=None, place=None, limit=20, q=None):
    sur, given = names_from(query, q)
    if not sur:
        return []
    lo, hi = years if years else (None, None)
    if q is not None:
        lo = int(q.date_from[:4]) if q.date_from else lo
        hi = int(q.date_to[:4]) if q.date_to else hi
    seen, hits, total = set(), [], 0
    for pl in _places(q, place) or [""]:
        html = _get(http, BASE + "/search", _params(sur, given, pl)) if given else ""
        if not _num(html):                        # the given name may be spelled differently: retry on the surname
            html = _get(http, BASE + "/search", _params(sur, "", pl))
        total += _num(html)
        for r in parse_rows(html):
            y = int(r["year"]) if r["year"].isdigit() else None
            if r["id"] in seen or (y and ((lo and y < lo) or (hi and y > hi))):
                continue
            seen.add(r["id"])
            full = " ".join(x for x in (r["firstname"], r["lastname"]) if x)
            hits.append(Hit(
                portal="adressbuecher", query=f"{given} {sur}".strip(),
                title=f"{full}, {r['occupation'] or '-'}, {r['address'] or '-'}, {r['place']} {r['year']}".strip(),
                url=f"{BASE}/entry/{r['id']}", date=r["year"], kind="list-entry",
                snippet="; ".join(x for x in (r["occupation"], r["address"]) if x), holder="CompGen Adressbücher",
                signature=r["id"],
                extra={"name": full, "lastname": r["lastname"], "firstname": r["firstname"],
                       "occupation": r["occupation"], "place": r["place"], "address": r["address"],
                       "year": r["year"], "scan": r["scan"], "total": total, "query_place": pl}))
        if len(hits) >= limit:
            break
    return hits[:limit]


def fetch_text(http, hit):
    """Entry fields: book, page, GOV id, scan link."""
    raw = _get(http, hit.url)
    t = clean_html(raw)
    m = re.search(r"Given name.*?(?=Mehr über das Buch|Report an error)", t, re.S)
    scan = re.search(r'href="([^"]*files\.genealogy\.net[^"]*)"', raw)
    return (m.group(0).strip() if m else t[:600]) + (f"\nScan: {scan.group(1)}" if scan else "")
