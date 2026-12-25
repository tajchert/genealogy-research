"""Nasjonalbiblioteket (nb.no): Norwegian newspapers, open JSON API api.nb.no/catalog/v1, no key.

Includes some Norwegian-American papers (Norgesposten, Brooklyn). www.nb.no robots.txt is open (Crawl-delay 4),
api.nb.no has none. One Hit = one issue; the page number and a short snippet come from contentfragments for
the first two hits (so at most 3 requests). About half the issues are open online (extra.viewability "ALL"),
the rest need an on-site or Norwegian access ("NONE"). fetch_text = ALTO page text of an open issue.

Proved live Dec 2026 (page.totalElements): Kowalski 8083; "Jan Kowalski" 38; Jan Kowalski 7585 (AND);
Kowalski OR Kowalska 8795; Kowalski -Jan 498 (= 8083-7585); TRAP: the word NOT is broken (2661), use -term;
Kowalsk* 9459; `?` is not a wildcard; Kowalski~ 13255; "Jan Kowalski"~5 86; 
"Jan Wiśniewski"~3 0, "Jan Wisniewski"~3 138, both ORed 138; (Kowalski OR Kowalska) AND Oslo 8690,
AND nonsense 0; nonsense 0. Polish letters are NOT folded (Wiśniewski 1, Wisniewski 1415), so both are searched.
filter=date:[YYYYMMDD TO YYYYMMDD] 1920-1939 342, one day 1 (a year-0000 lower bound gives HTTP 400);
filter=title:"Aftenposten" 421 (quotes needed:
Bergens Tidende unquoted 2646, quoted 228; two titles give 0); filter=languages:nob 7826, pol 0; filter=county:"Oslo"
1464; only known fylke names are sent
(others give 0, e.g. Hedmark, Aust-Agder) (city/municipality filters give 0); sort=date,asc / date,desc; size max 100.
"""
import re
import unicodedata
import urllib.parse

from portal_common import LANG3, FetchError, Hit, clean_html, date_bounds

API = "https://api.nb.no/catalog/v1"
PORTAL = {
    "id": "no_nb", "name": "Nasjonalbiblioteket newspapers (Norway)", "kinds": ["newspaper"],
    "regions": ["no"], "needs": "api", "key_env": None,
    "about": "Norwegian press",
    "status": "checked Dec 2026: open JSON API; about half the issues readable outside Norwegian libraries",
    "manual_url": "https://www.nb.no/search?q={q}&mediatype=aviser",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "language", "region", "sort"},
}
COUNTIES = {c.lower(): c for c in (
    "Oslo", "Akershus", "Østfold", "Buskerud", "Vestfold", "Telemark", "Agder", "Rogaland", "Vestland", "Hordaland",
    "Møre og Romsdal", "Trøndelag", "Nordland", "Troms", "Finnmark", "Innlandet", "Svalbard")}
LANGS = dict(LANG3, no="nob", nb="nob", nn="nno", de="ger", en="eng")


def _fold_pl(t):
    """Polish letters only: the Norwegian æ ø å must stay."""
    t = t.translate(str.maketrans("łŁ", "lL"))
    return "".join(c if c in "åÅ" else unicodedata.normalize("NFD", c)[0] for c in t)


def _forms(t):
    """A term as the site's forms: quoted if it has spaces, plus the unaccented spelling."""
    q = lambda s: f'"{s}"' if " " in s else s
    t = t.replace('"', " ").strip()
    out = [q(t)]
    if re.search("[ąćęłńóśźż]", t, re.I):
        out.append(q(_fold_pl(t)))
    return out


def _or(terms, fuzzy=False):
    out = []
    for t in terms:
        for f in _forms(t):
            out.append(f + "~" if fuzzy and " " not in f and not re.search(r"[*?]", f) else f)
    out = list(dict.fromkeys(out))
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def _near(terms, dist):
    """Proximity with both spellings when there are Polish letters."""
    text = " ".join(terms).replace('"', " ")
    out = [f'"{f.strip(chr(34))}"~{dist}' for f in _forms(text)]
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def compile_query(q):
    """Query -> q text (AND, OR groups, -term, *, ~, "a b"~N) plus filter=date/title/languages/county and sort."""
    uns = set()
    terms = list(q.all) + [t for g in q.any for t in g] + list(q.exclude)
    if any("?" in t for t in terms):
        uns.add("wildcard")
    parts = [_or([t], q.fuzzy) for t in q.all] + [_or([p]) for p in q.phrases] + [_or(g, q.fuzzy) for g in q.any if g]
    parts += [_near(ts, dist) for ts, dist in q.near]
    if q.place:
        parts.append(_or([q.place]))
    text = q.raw or " AND ".join(parts)
    for t in q.exclude:
        text += "".join(f" -{f}" for f in _forms(t))
    params = [("searchType", "FULL_TEXT_SEARCH"), ("filter", "mediatype:aviser"), ("q", text.strip())]
    lo, hi = date_bounds(q)
    if lo or hi:
        params.append(("filter", "date:[{} TO {}]".format(lo.replace("-", "") or "16000101",
                                                          hi.replace("-", "") or "99991231")))
    if q.titles:
        params.append(("filter", 'title:"{}"'.format(q.titles[0].replace('"', " ").strip())))
        if len(q.titles) > 1:
            uns.add("title")
    if q.language:
        if q.language.lower() in LANGS:
            params.append(("filter", "languages:" + LANGS[q.language.lower()]))
        else:
            uns.add("language")
    if q.region:
        county = COUNTIES.get(q.region.strip().lower())
        if county:
            params.append(("filter", f'county:"{county}"'))
        else:
            uns.add("region")
    if q.pub_place:
        uns.add("pub_place")
    if q.sort in ("date_asc", "date_desc"):
        params.append(("sort", "date,asc" if q.sort == "date_asc" else "date,desc"))
    web = {"q": text.strip(), "mediatype": "aviser"}
    if lo:
        web["fromDate"] = lo.replace("-", "")
    if hi:
        web["toDate"] = hi.replace("-", "")
    return {"query": text.strip(), "params": params, "unsupported": sorted(uns),
            "url": "https://www.nb.no/search?" + urllib.parse.urlencode(web)}


def _iso(s):
    s = s or ""
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if re.fullmatch(r"\d{8}", s) else s[:4]


def _fragments(http, item, text):
    d = http.get_json(f"{API}/items/{item}/contentfragments", params={"q": text})
    if not isinstance(d, dict) or "contentFragments" not in d:
        raise FetchError(f"{API}/items/{item}/contentfragments", "unexpected response")
    return d["contentFragments"] or []


def _plain(text):
    """Plain --query: add the unaccented spelling of every Polish word or phrase; NOT x -> -x."""
    def one(m):
        no, tok = m.group(1), m.group(2)
        if tok in ("OR", "AND", "NOT"):
            return m.group(0)
        tail = re.search(r"(~\d*)?$", tok).group(0)
        forms = [f + tail for f in _forms(tok[:len(tok) - len(tail)])]
        if tok.startswith('"'):
            forms = [f if f.startswith('"') else f'"{f[:len(f) - len(tail)]}"{tail}' for f in forms]
        if no:
            return " ".join("-" + f for f in forms)
        return forms[0] if len(forms) == 1 else "(" + " OR ".join(forms) + ")"
    return re.sub(r'(?<![^\s(])(NOT\s+|-)?("[^"]*"(?:~\d+)?|[^\s()"]+)', one, text) if re.search(
        "[ąćęłńóśźż]", text, re.I) or "NOT " in text else text


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is None:
        lo, hi = (years or (None, None))
        text = _plain(query if not place or place.lower() in query.lower() else f"{query} {place}")
        params = [("searchType", "FULL_TEXT_SEARCH"), ("filter", "mediatype:aviser"), ("q", text)]
        if lo or hi:
            params.append(("filter", f"date:[{lo or 1600}0101 TO {hi or 9999}1231]"))
    else:
        c = compile_query(q)
        query, params = c["query"], list(c["params"])
        text = query
    d = http.get_json(f"{API}/items", params=params + [("size", min(limit, 100)), ("page", 0)])
    if not isinstance(d, dict) or "totalElements" not in (d.get("page") or {}):
        raise FetchError(API + "/items", "unexpected response (no page.totalElements)")
    total = d["page"]["totalElements"]
    hits = []
    for n, it in enumerate((d.get("_embedded") or {}).get("items", [])[:limit]):
        md, access, links = it.get("metadata") or {}, it.get("accessInfo") or {}, it.get("_links") or {}
        date = _iso((md.get("originInfo") or {}).get("issued"))
        url = f"https://www.nb.no/items/{it['id']}"
        snippet, page, pageid = "", None, ""
        if n < 2:
            try:
                fr = _fragments(http, it["id"], text)
            except FetchError as e:
                http.note(f"no_nb: snippet not fetched ({e})")
                fr = []
            if fr:
                page, pageid = fr[0].get("pageNumber"), fr[0].get("pageid", "")
                snippet = " … ".join(clean_html(f.get("text", "")) for f in fr[:3])
        hits.append(Hit(
            portal="no_nb", query=query, kind="issue", title=f"{md.get('title', '?')} {date}", date=date, url=url,
            snippet=snippet, page=page, holder="Nasjonalbiblioteket",
            image_url=(links.get("thumbnail_medium") or {}).get("href", ""),
            rights="open online" if access.get("viewability") == "ALL" else "restricted access",
            extra={"search_url": f"{url}?searchText={urllib.parse.quote(text)}", "id": it["id"],
                   "pageid": pageid, "viewability": access.get("viewability"), "total": total,
                   "county": (md.get("geographic") or {}).get("county", "")}))
    return hits


def fetch_text(http, hit):
    """Plain OCR text of the first matching page (open issues only; restricted ones answer 401/403)."""
    item, pageid = hit.extra.get("id"), hit.extra.get("pageid")
    if not item:
        return ""
    if hit.extra.get("viewability") != "ALL":
        return ""
    if not pageid:
        fr = _fragments(http, item, hit.query)
        if not fr:
            return ""
        pageid = fr[0].get("pageid", "")
    xml = http.get_text(f"{API}/metadata/{item}/altos/{pageid}")
    lines = [" ".join(re.findall(r'<String\b[^>]*?\sCONTENT="([^"]*)"', ln))
             for ln in re.findall(r"<TextLine\b.*?</TextLine>", xml, re.S)]
    return clean_html("\n".join(lines))
