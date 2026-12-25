"""US state newspaper sites running Open ONI (the old Chronicling America software and JSON API).

One host table: Nebraska (Nebraska Newspapers), North Carolina (DigitalNC), Georgia (Georgia Historic
Newspapers), South Carolina (Historic Newspapers of SC). All checked Dec 2026, no key.

GET https://HOST/search/pages/results/?format=json&andtext=..&ortext=..&phrasetext=..&rows=20
Hits are pages with full OCR (ocr_eng), city, title, date YYYYMMDD.

Measured on nebnewspapers.unl.edu: Kowalski 701, Nowak 532, andtext "Kowalski Nowak" 38 (AND), ortext 1195,
phrasetext "John Kowalski" 29, proxtext + proxdistance=5 53, nonsense 0, date1/date2 ISO: 1925 33, 1925-03 4,
lccn=sn83045201 430 (Gwiazda Zachodu, Polish, Omaha), city=Omaha 537, sort=date (oldest first) works.
Traps: Kowalsk* / Kowalsk? return 11 (no wildcards); "-Nowak" means AND Nowak (no NOT); US-style dates and
yearRange are silently ignored on NE, NC, GA while SC ignores ISO dates; language= gives HTTP 500; newest-first
sort is ignored; Lukasiewicz 21 vs Łukasiewicz 4 (diacritics matter); GA answers 429 to rows=2 (rows=20 is fine).
robots.txt: only path rules for "*" (SC disallows /search/ and *.txt, Crawl-delay 3).
Not usable: Oregon (bot check), Pennsylvania News Archive (connection reset), Texas A&M (403).
"""
import re
import urllib.parse

from portal_common import FEATURES, FetchError, Hit, WallError, date_bounds, fold, query_features

# host: (region, date style)
HOSTS = {
    "nebnewspapers.unl.edu": ("us-ne", "iso"),
    "newspapers.digitalnc.org": ("us-nc", "iso"),
    "gahistoricnewspapers.galileo.usg.edu": ("us-ga", "iso"),
    "historicnewspapers.sc.edu": ("us-sc", "us"),
}
STATE_NAMES = {"nebraska": "us-ne", "north carolina": "us-nc", "georgia": "us-ga", "south carolina": "us-sc"}
ROWS = 20
PORTAL = {
    "id": "open_oni", "name": "Open ONI state newspapers (NE, NC, GA, SC)", "kinds": ["newspaper"],
    "regions": [r for r, _ in HOSTS.values()], "needs": "api", "key_env": None,
    "about": "Nebraska, North Carolina, Georgia, South Carolina",
    "status": "checked Dec 2026: open JSON search with full page OCR on four state sites",
    "manual_url": "https://nebnewspapers.unl.edu/search/pages/results/?andtext={q}",
    "syntax": {"or": "OR", "wildcard": None, "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "near", "date_year", "date_day", "title", "pub_place",
                     "region", "sort"},
}
_TEXT = {}   # hit url -> page OCR from the search answer


def _plain(t):
    return re.sub(r'["*?]+', "", t).strip().lstrip("-+")


def _region(value):
    v = (value or "").strip().lower()
    v = STATE_NAMES.get(v, v if v.startswith("us-") else f"us-{v}")
    return v if v in PORTAL["regions"] else ""


def _wild(t):
    return "*" in t or "?" in t


def _marked(t):
    return fold(t) != t.lower()


def _add_folded(p):
    """The index keeps diacritics as printed or OCR'd, so also ask for the plain spelling: in the OR slot where
    it is free (or already an OR group), else as a second, folded query (p["alt"])."""
    words = p.get("andtext", "").split()
    marked = next((w for w in words if _marked(w)), "")
    if marked and "ortext" not in p:
        words.remove(marked)
        p["ortext"] = marked
        p["andtext"] = " ".join(words)
        if not words:
            del p["andtext"]
    if "ortext" in p:
        forms = p["ortext"].split()
        p["ortext"] = " ".join(dict.fromkeys(forms + [fold(w) for w in forms if _marked(w)]))
    alt = {k: fold(p[k]) for k in ("andtext", "phrasetext", "proxtext") if k in p and _marked(p[k])}
    if alt:
        p["alt"] = alt


def compile_query(q):
    """andtext (words), phrasetext (one phrase), ortext (one OR group), proxtext/proxdistance (one proximity),
    lccn (one title), city, sort=date, date1/date2 as ISO days (rewritten per host). Terms with wildcards are
    left out (the index would take them literally). NOT, fuzzy, language and newest-first are not applied.
    Polish letters are searched as typed and folded."""
    uns = set()

    def keep(terms):
        if any(_wild(t) for t in terms):
            uns.add("wildcard")
        return [_plain(t) for t in terms if not _wild(t) and _plain(t)]

    p = {}
    words, phrases = [], []
    if q.raw:
        words = [q.raw]
    else:
        words = keep([t for t in q.all if " " not in t.strip()])
        phrases = keep(list(q.phrases) + [t for t in q.all if " " in t.strip()])
    if phrases:
        p["phrasetext"] = phrases[0]
        for extra in phrases[1:]:
            words += extra.split()
            uns.add("phrase")
    proximity = False
    for terms, dist in [] if q.raw else q.near:
        left = keep(terms)
        if len(left) > 1 and not proximity:
            p["proxtext"], p["proxdistance"], proximity = " ".join(left), str(max(dist, 1)), True
        else:
            words += left
            if len(left) > 1:
                uns.add("near")
    for g in [] if q.raw else [g for g in q.any if g]:
        forms = keep(g)
        if not forms:
            continue
        if len(forms) > 1 and "ortext" not in p and all(" " not in t for t in forms):
            p["ortext"] = " ".join(dict.fromkeys(forms))
        else:
            words.append(forms[0])
            if len(forms) > 1:
                uns.update({"boolean", "group"})
    if q.place and not q.raw:
        words += keep([q.place])
    if words:
        p["andtext"] = " ".join(dict.fromkeys(w for w in words if w))
    if not q.raw:
        _add_folded(p)
    if q.exclude:
        uns.add("not")
    lo, hi = date_bounds(q)
    if lo:
        p["date1"] = lo
    if hi:
        p["date2"] = hi
    if q.titles:
        if len(q.titles) == 1 and re.fullmatch(r"sn\d{8,}", q.titles[0].strip()):
            p["lccn"] = q.titles[0].strip()
        else:
            uns.add("title")
    if q.pub_place:
        p["city"] = q.pub_place
    if q.region and not _region(q.region):
        uns.add("region")
    if q.sort == "date_asc":
        p["sort"] = "date"
    elif q.sort not in ("", "relevance"):
        uns.add("sort")
    if q.fuzzy:
        uns.add("fuzzy")
    if q.language:
        uns.add("language")
    shown = " ".join(x for x in (p.get("andtext", ""), f'"{p["phrasetext"]}"' if "phrasetext" in p else "",
                                 f"({p['ortext'].replace(' ', ' OR ')})" if "ortext" in p else "",
                                 f"NEAR/{p['proxdistance']}({p['proxtext']})" if "proxtext" in p else "") if x)
    host = next((h for h, (r, _) in HOSTS.items() if r == _region(q.region)), "nebnewspapers.unl.edu")
    return {"query": shown, "params": p, "unsupported": sorted(uns, key=FEATURES.index),
            "url": _url(host, p)}


def _host_params(host, p):
    p = dict(p)
    if HOSTS[host][1] == "us" and ("date1" in p or "date2" in p):
        lo, hi = p.get("date1", "1690-01-01"), p.get("date2", "2030-12-31")
        p["date1"], p["date2"] = (f"{d[5:7]}/{d[8:10]}/{d[:4]}" for d in (lo, hi))
        p["dateFilterType"] = "range"
    return p


def _url(host, p):
    p = {k: v for k, v in p.items() if k != "alt"}
    return f"https://{host}/search/pages/results/?" + urllib.parse.urlencode(_host_params(host, p))


def _from_string(query, years, place):
    """(params, terms left out): quoted phrase, OR, else all words."""
    p, left_out = {}, []
    tokens = re.findall(r'-?"[^"]+"|[^\s"]+', query)
    phrases, words = [], []
    for t in tokens:
        if t in ("AND", "OR"):
            continue
        if t.startswith("-") or _wild(t):
            left_out.append(t)
        elif t.startswith('"'):
            phrases.append(_plain(t))
        else:
            words.append(_plain(t))
    if phrases:
        p["phrasetext"] = phrases[0]
        words += " ".join(phrases[1:]).split()
    if " OR " in query and not phrases:
        p["ortext"], words = " ".join(words), []
        if not p["ortext"]:
            del p["ortext"]
    if place and place.lower() not in query.lower():
        words.append(place)
    if words:
        p["andtext"] = " ".join(dict.fromkeys(w for w in words if w))
    _add_folded(p)
    if years and years[0]:
        p["date1"] = f"{years[0]}-01-01"
    if years and years[1]:
        p["date2"] = f"{years[1]}-12-31"
    return p, left_out


def _snippet(text, terms, width=130):
    text = re.sub(r"\s+", " ", text or "")
    low = fold(text)
    for t in sorted(terms, key=len, reverse=True):
        i = low.find(fold(t)) if t else -1
        if i >= 0:
            return text[max(0, i - width):i + len(t) + width].strip()
    return text[:2 * width]


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params, query = dict(c["params"]), c["query"]
        only = _region(q.region)
    else:
        (params, left_out), only = _from_string(query, years, place), ""
        if left_out:
            http.note(f"not applied (no NOT, no wildcards): {' '.join(left_out)}")
    alt = params.pop("alt", None)
    variants = [params] + ([dict(params, **alt)] if alt else [])
    terms = " ".join(v.get(k, "") for v in variants
                     for k in ("phrasetext", "proxtext", "ortext", "andtext")).split()
    if not terms:
        raise FetchError(PORTAL["manual_url"].format(q=""),
                         "no searchable word left (wildcards and exclusions cannot be sent)")
    if params.get("phrasetext"):
        terms.append(params["phrasetext"])
    per_host, failed, hosts = [], [], [h for h, (r, _) in HOSTS.items() if not only or r == only]
    for host in hosts:
        items, total, seen = [], 0, set()
        try:
            for variant in variants:
                send = dict(_host_params(host, variant), format="json", rows=ROWS)
                data = http.get_json(f"https://{host}/search/pages/results/", send)
                found, count = data["items"], int(data["totalItems"])
                if count and not found:
                    raise FetchError(_url(host, variant), f"totalItems={count} but no items")
                total += count
                for it in found:
                    if it.get("id") not in seen:
                        seen.add(it.get("id"))
                        items.append(it)
        except (KeyError, TypeError, ValueError):
            failed.append(FetchError(_url(host, params), "unexpected response (no totalItems/items)"))
            continue
        except (WallError, FetchError) as e:
            failed.append(e)
            continue
        hits = []
        for it in items[:limit]:
            d = str(it.get("date", ""))
            url = f"https://{host}{it.get('id', '')}"
            text = " ".join(str(v) for k, v in sorted(it.items()) if k.startswith("ocr_") and v)
            if text:
                _TEXT[url] = text
            seq = re.search(r"/seq-(\d+)", url)
            city = it.get("city") or [""]
            hits.append(Hit(portal=PORTAL["id"], query=query, title=(it.get("title") or "").rstrip("."), url=url,
                            date=f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else d, kind="newspaper-page",
                            snippet=_snippet(text, terms), page=seq.group(1) if seq else "",
                            holder=host, extra={"city": city[0] if isinstance(city, list) else city,
                                                "lccn": it.get("lccn", ""), "total_on_host": total}))
        per_host.append(hits)
    out = [h[i] for i in range(limit) for h in per_host if i < len(h)][:limit]
    if failed:
        if not out:
            raise failed[0]          # never report "nothing found" while a site did not answer
        http.note("not searched: " + ", ".join(urllib.parse.urlsplit(e.url).netloc for e in failed))
    return out


def fetch_text(http, hit):
    """Page OCR: kept from the search answer, else <page url>ocr.txt (SC and GA robots disallow that file)."""
    return _TEXT.get(hit.url) or http.get_text(hit.url + "ocr.txt")
