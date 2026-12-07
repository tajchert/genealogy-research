"""Papers Past (National Library of New Zealand) — NZ newspapers 1839-1950, OCR articles. MANUAL ONLY.

STATUS (checked Dec 2026): paperspast.natlib.govt.nz serves an Incapsula challenge page ("_Incapsula_Resource")
to scripts and to headless Chromium alike, so this portal is not automated: the runner skips it and prints
the one-click search URL. Alternative that is open: DigitalNZ (api.digitalnz.org, free key) indexes Papers
Past articles, but it needs a key and is not implemented here.

Advanced search (compile_query = the manual URL only; NOT PROVEN LIVE - walled, URL parameters from the site's own
advanced-search form, Dec 2026): query= (all words; "phrases"), start_date= / end_date= (DD-MM-YYYY, day
precision), title=<paper code, e.g. NZH>. NOT, OR groups, wildcards, fuzzy, proximity, language, region and sort
have no parameter and are not applied. The runner never fetches it (needs: manual).
"""
import re
import urllib.parse

from portal_common import WallError, date_bounds

PORTAL = {
    "id": "paperspast", "name": "Papers Past (NLNZ)", "kinds": ["newspaper"], "regions": ["nz", "world"],
    "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Incapsula challenge for scripts and headless browser -> manual link only",
    "manual_url": "https://paperspast.natlib.govt.nz/newspapers?query={q}",
    # declared from the form only (walled, not proven live)
    "capabilities": {"phrase", "boolean", "date_day", "date_year", "title"},
    "proven_live": False,
}


def _pt(t):
    t = t.strip().replace('"', "")
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> the advanced-search URL (manual only): query=, start_date=, end_date= (DD-MM-YYYY), title=<code>.
    OR groups, NOT, wildcards, fuzzy, proximity, language, region are not applied. Not proven live (walled)."""
    uns = set()
    words = [_pt(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        words.append(_pt(g[0]))
        if len(g) > 1:
            uns.add("group")
    for terms, _ in q.near:
        words += [_pt(t) for t in terms]
        uns.add("near")
    if q.place and q.place.lower() not in " ".join(words).lower():
        words.append(_pt(q.place))
    if q.exclude:
        uns.add("not")
    if any(re.search(r"[*?]", w) for w in words):
        uns.add("wildcard")
    text = q.raw or " ".join(words)
    params = [("query", text)]
    lo, hi = date_bounds(q)
    if lo:
        params.append(("start_date", "-".join(reversed(lo.split("-")))))
    if hi:
        params.append(("end_date", "-".join(reversed(hi.split("-")))))
    codes = [t.strip() for t in q.titles if re.fullmatch(r"[A-Z]{2,8}", t.strip())]
    if q.titles and len(codes) != len(q.titles):
        uns.add("title")
    if codes:
        params.append(("title", ",".join(codes)))
    for feat, v in (("fuzzy", q.fuzzy), ("language", q.language), ("region", q.region),
                    ("pub_place", q.pub_place), ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    url = "https://paperspast.natlib.govt.nz/newspapers?" + urllib.parse.urlencode(params)
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else (
        "https://paperspast.natlib.govt.nz/newspapers?query=" + query.replace(" ", "+"))
    raise WallError(url, "bot wall (Incapsula); open manually")
