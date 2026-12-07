"""CompGen Adressbücher (adressbuecher.genealogy.net): transcribed German city directories 1800s-1940s. MANUAL ONLY.

Manual since Dec 2026: robots.txt on the site is `User-agent: *` + `Disallow: /`, i.e. it closes the whole site to
automated clients, so search() makes no request: it raises WallError with the one-click search URL for the user's
own browser. compile_query() is kept so --explain still prints the native query and link.

What the user will find there (proved live in Dec 2026, before the robots.txt policy was read): one hit = one
directory entry (family + given name, occupation, place, street address, year, book page). Mostly the German east
and its cities (Danzig, Breslau, Posen, Stettin, Königsberg, Berlin ...): the place to find where a family lived,
what they did and who lived at the same address. The form is
  /search?name=&givenName=&occupation=&placeName=&placeId=&address=&companyName=[&page=N][&sort=year][&bookId=]
Names are folded to ASCII on the site (`Wróbel` -> 0 hits, `Wrobel` works), `Wrob*` is a prefix wildcard,
occupation must be the exact printed word. No year field (the year is in each row), no boolean / phrase / near.
Tell the user to check the "Mehr über das Buch" link on an entry for the book title, page and scan.
"""
import re
import urllib.parse

from portal_common import WallError, fold

BASE = "https://adressbuecher.genealogy.net"
PORTAL = {
    "id": "adressbuecher", "name": "CompGen Adressbücher (German city directories)", "kinds": ["newspaper"],
    "regions": ["de", "pl", "ru", "lt", "cz"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: robots.txt closes the site to automated clients — user link only",
    "manual_url": BASE + "/search?name={q}&givenName=&occupation=&placeName=&placeId=&address=&companyName=",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 2},
    "capabilities": {"wildcard", "pub_place"},
}
MAX_PLACES = 3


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


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        url = compile_query(q)["url"]
    else:
        sur, given = names_from(query)
        pl = _places(None, place)
        url = BASE + "/search?" + urllib.parse.urlencode(_params(sur, given, pl[0] if pl else ""))
    raise WallError(url, "manual portal (robots.txt closes adressbuecher.genealogy.net to automated clients)")
