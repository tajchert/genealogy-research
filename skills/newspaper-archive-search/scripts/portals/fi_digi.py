"""digi.kansalliskirjasto.fi (National Library of Finland): newspapers, JSON search, no key.

Finnish, Swedish, Russian and German papers, plus Finnish-American ones. Newer issues are locked. The search
is the page's own POST /rest/binding-search/search/binding. robots.txt disallows *search* and *page-*.txt for
all agents (not for ours by name). One Hit = one matching page; fetch_text = that page's OCR .txt.

Proved live Dec 2026 (totalResults): Kowalski 841; Jan Kowalski 112 (AND); "Jan Kowalski" 5; Kowalski OR
Kowalska 856; NOT Jan 729 (= 841-112); Kowalsk* 847; Kowalski~ 2459; "Jan Kowalski"~5 11; group + nonsense 0;
nonsense 0; Wiśniewski 0 vs Wisniewski 17 (both searched). startDate/endDate 1920-1939 481, one day 2;
languages are upper-case 3-letter (SWE 280, FIN 559); publications=[ID or ISSN] 9 (paper names do not work);
publicationPlaces=["Helsinki"] 320 (case matters); orderBy DATE | DATE_DESC; count=200 works.
TRAP: a wrong value (lower-case language, unknown orderBy) returns an HTML page, not an error code.
"""
import re
import unicodedata
import urllib.parse

from portal_common import LANG3, FetchError, Hit, clean_html, date_bounds

BASE = "https://digi.kansalliskirjasto.fi"
PORTAL = {
    "id": "fi_digi", "name": "Digi (National Library of Finland)", "kinds": ["newspaper"],
    "regions": ["fi"], "needs": "api", "key_env": None,
    "about": "Finnish press, pages with snippets",
    "status": "checked Dec 2026: open JSON search and page text; recent decades locked",
    "manual_url": BASE + "/search?query={q}&formats=NEWSPAPER",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "pub_place", "language", "sort"},
}
LANGS = dict(LANG3, fi="fin", sv="swe", de="ger", en="eng", et="est")


def _forms(t):
    t = t.replace('"', " ").strip()
    q = lambda s: f'"{s}"' if " " in s else s
    out = [q(t)]
    if re.search("[ąćęłńóśźż]", t, re.I):
        plain = unicodedata.normalize("NFD", t.translate(str.maketrans("łŁóÓ", "lLoO")))
        out.append(q("".join(c for c in plain if not unicodedata.combining(c))))
    return out


def _or(terms, fuzzy=False):
    out = list(dict.fromkeys(f + "~" if fuzzy and " " not in f and "*" not in f else f
                             for t in terms for f in _forms(t)))
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def _body(text):
    return {"archiveCollections": [], "authors": [], "collections": [], "districts": [], "endDate": None,
            "exactCollectionMaterialType": False, "formats": ["NEWSPAPER"], "fuzzy": False,
            "hasIllustrations": False, "importStartDate": None, "importTime": "ANY",
            "includeUnauthorizedResults": False, "languages": [], "orderBy": "RELEVANCE", "pages": "",
            "publicationPlaces": [], "publications": [], "publishers": [], "query": text,
            "queryTargetsMetadata": False, "queryTargetsOcrText": True, "requireAllKeywords": True,
            "searchForBindings": False, "showLastPage": False, "startDate": None, "tags": []}


def _near(terms, dist):
    """Proximity with both spellings when there are Polish letters."""
    text = " ".join(terms).replace('"', " ")
    out = [f'"{f.strip(chr(34))}"~{dist}' for f in _forms(text)]
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def compile_query(q):
    """Query -> POST body: query text (AND, OR groups, NOT, *, ~, "a b"~N), startDate/endDate, languages,
    publications (ID or ISSN only), publicationPlaces, orderBy. Region and `?` are not applied."""
    uns = set()
    if any("?" in t for t in list(q.all) + [x for g in q.any for x in g]):
        uns.add("wildcard")
    parts = [_or([t], q.fuzzy) for t in q.all] + [_or([p]) for p in q.phrases] + [_or(g, q.fuzzy) for g in q.any if g]
    parts += [_near(ts, dist) for ts, dist in q.near]
    if q.place:
        parts.append(_or([q.place]))
    text = q.raw or " AND ".join(parts)
    text += "".join(f" NOT {f}" for t in q.exclude for f in _forms(t))
    body = _body(text.strip())
    lo, hi = date_bounds(q)
    body["startDate"], body["endDate"] = lo or None, hi or None
    if q.language:
        if q.language.lower() in LANGS:
            body["languages"] = [LANGS[q.language.lower()].upper()]
        else:
            uns.add("language")
    ids = [t for t in q.titles if re.fullmatch(r"fk\d+|\d{4}-\d{3}[\dXx]", t)]
    body["publications"] = ids
    if len(ids) < len(q.titles):
        uns.add("title")
    if q.pub_place:
        body["publicationPlaces"] = [q.pub_place[:1].upper() + q.pub_place[1:]]
    if q.region:
        uns.add("region")
    if q.sort in ("date_asc", "date_desc"):
        body["orderBy"] = "DATE" if q.sort == "date_asc" else "DATE_DESC"
    web = {"query": text.strip(), "formats": "NEWSPAPER"}
    web.update({k: body[k] for k in ("startDate", "endDate") if body[k]})
    return {"query": text.strip(), "body": body, "unsupported": sorted(uns),
            "url": BASE + "/search?" + urllib.parse.urlencode(web)}


def _plain(text):
    """Plain --query: add the unaccented spelling of every Polish word or phrase; NOT x -> NOTx."""
    def one(m):
        no, tok = m.group(1), m.group(2)
        if tok in ("OR", "AND", "NOT"):
            return m.group(0)
        tail = re.search(r"(~\d*)?$", tok).group(0)
        forms = [f + tail for f in _forms(tok[:len(tok) - len(tail)])]
        if tok.startswith('"'):
            forms = [f if f.startswith('"') else f'"{f[:len(f) - len(tail)]}"{tail}' for f in forms]
        if no:
            return " ".join("NOT " + f for f in forms)
        return forms[0] if len(forms) == 1 else "(" + " OR ".join(forms) + ")"
    return re.sub(r'(?<![^\s(])(NOT\s+|-)?("[^"]*"(?:~\d+)?|[^\s()"]+)', one, text) if re.search(
        "[ąćęłńóśźż]", text, re.I) or "NOT " in text else text


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        query, body = c["query"], dict(c["body"])
    else:
        body = _body(_plain(query if not place or place.lower() in query.lower() else f"{query} {place}"))
    if q is None and years:
        body["startDate"] = f"{years[0]}-01-01" if years[0] else None
        body["endDate"] = f"{years[1]}-12-31" if years[1] else None
    url = BASE + "/rest/binding-search/search/binding"
    d = http.post_json(url, body, params={"offset": 0, "count": min(limit, 200)},
                       headers={"Content-Type": "application/json", "Accept": "application/json"})
    if not isinstance(d, dict) or "totalResults" not in d or d.get("rows") is None:
        raise FetchError(url, "unexpected response (no totalResults/rows)")
    hits = []
    for r in d["rows"][:limit]:
        date = r.get("date") or ""
        snippets = (r.get("textHighlights") or {}).get("text") or []
        hits.append(Hit(
            portal="fi_digi", query=query, kind="newspaper-page", date=date, page=r.get("pageNumber"),
            title=f"{r.get('bindingTitle', '?')} {date} no. {r.get('issue') or '?'}",
            url=urllib.parse.urljoin(BASE, r.get("url", "")),
            snippet=" … ".join(clean_html(s) for s in snippets[:3]), holder="National Library of Finland",
            image_url=urllib.parse.urljoin(BASE, r.get("thumbnailUrl") or ""),
            rights="open" if r.get("authorized") else "restricted",
            extra={"binding": r.get("bindingId"), "place": r.get("placeOfPublication"),
                   "language": r.get("language"), "total": d["totalResults"]}))
    return hits


def fetch_text(http, hit):
    if not hit.extra.get("binding") or not hit.page or hit.rights != "open":
        return ""
    return http.get_text(f"{BASE}/sanomalehti/binding/{hit.extra['binding']}/page-{hit.page}.txt").strip()
