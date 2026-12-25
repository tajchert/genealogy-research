"""Hephaestus, repository of Neapolis University Pafos: digitised Cypriot newspapers (DSpace 7 REST API).

GET /server/api/discover/search/objects?query=&size=&f.dateIssued=[1880 TO 1889],equals&sort=dc.date.issued,asc
The search is scoped to the community "Digitized collections" (newspapers and other old material), because the
rest of the repository holds modern theses by living authors. Counts, checked Dec 2026: "Kowalski OR Loizou" 26
unscoped, 0 scoped; Λοΐζου 38 unscoped, 11 scoped (all newspaper items; accent-insensitive). Unscoped, before
scoping: 1880-1889 5, one month [1888-01-01 TO 1888-01-31] 1, "Λοίζου AND γάμοι" 3, "Νέον Έθνος" 85. Not verified: whether full OCR text is indexed; OR, NOT and wildcard not tested.
robots.txt bars the /search pages, not /server/api.
"""
import re
import urllib.parse

import portal_common as pc
from portal_common import FEATURES, FetchError, Hit, date_bounds, query_features

BASE = "https://hephaestus.nup.ac.cy"
API = BASE + "/server/api/discover/search/objects"
SCOPE = "e65adbac-2c4e-4017-a7d0-da532357281d"  # community "Digitized collections": no theses or articles

PORTAL = {
    "id": "hephaestus",
    "name": "Hephaestus: Cypriot newspapers (Neapolis University)",
    "kinds": ["newspaper"],
    "regions": ["cy"],
    "needs": "api",
    "key_env": None,
    "about": "Cypriot press, digitised collections only",
    "status": "checked Dec 2026: public DSpace REST API; full-text indexing not verified",
    "manual_url": BASE + "/search?query={q}",
    "syntax": {"or": "", "wildcard": "", "phrase": '"{}"', "max_terms": 8},
    "capabilities": {"phrase", "date_day", "date_year", "sort"},
}


def _range(a, b):
    return f"[{a or '*'} TO {b or '*'}],equals"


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


def compile_query(q):
    used = query_features(q)
    uns = used & {"not", "wildcard", "fuzzy", "near", "title", "pub_place", "language", "region"}
    words = list(q.all) + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else [])
    for group in (g for g in q.any if g):
        words.append(group[0])
        if len(group) > 1:
            uns |= used & {"boolean", "group"}
    notes = []
    if q.raw:
        text = q.raw
        if "*" in text or "?" in text:
            tokens = re.findall(r'"[^"]*"|[^\s]+', text)
            if any(t in ("AND", "OR", "NOT") for t in tokens):
                text = text.replace("*", "").replace("?", "")
                notes.append("no wildcard: only the literal stem was searched")
            else:
                text = " ".join(_unwild(tokens, notes))
    else:
        text = " AND ".join([f'"{t}"' if " " in t else t for t in _unwild(words, notes)]
                            + [f'"{p}"' for p in q.phrases])
    params = {"query": text, "scope": SCOPE}
    a, b = date_bounds(q)
    if a or b:
        params["f.dateIssued"] = _range(a, b)
    if q.sort in ("date_asc", "date_desc"):
        params["sort"] = "dc.date.issued," + q.sort[5:]
    return {"query": text, "params": params, "notes": notes, "unsupported": sorted(uns, key=FEATURES.index),
            "url": BASE + "/search?" + urllib.parse.urlencode(params)}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    q = q if q is not None else pc.Query(raw=query)
    c = compile_query(q)
    params = dict(c["params"])
    if years and "f.dateIssued" not in params and (years[0] or years[1]):
        params["f.dateIssued"] = _range(f"{years[0]}-01-01" if years[0] else "",
                                        f"{years[1]}-12-31" if years[1] else "")
    if place and not q.place:
        params["query"] += f' AND "{place}"'
    if not params["query"]:
        return []
    for note in c["notes"]:
        http.note(note)
    params["size"] = str(min(limit, 100))
    data = http.get_json(API, params=params)
    try:
        result = data["_embedded"]["searchResult"]
        total = result["page"]["totalElements"]
        objects = result["_embedded"]["objects"] if total else []
        hits = []
        for obj in objects[:limit]:
            item = obj["_embedded"]["indexableObject"]
            meta = item.get("metadata", {})
            first = lambda k: (meta.get(k) or [{}])[0].get("value", "")
            snippet = " ... ".join(v for vals in (obj.get("hitHighlights") or {}).values() for v in vals)
            hits.append(Hit(portal="hephaestus", query=query, title=first("dc.title") or item.get("name", ""),
                            url=f"{BASE}/handle/{item['handle']}", date=first("dc.date.issued"), kind="issue",
                            snippet=" ".join(re.sub(r"<[^>]+>", "", snippet).split())[:300],
                            holder="Neapolis University Pafos",
                            extra={"total": total, "type": first("dc.type")}))
    except (KeyError, TypeError, AttributeError) as e:
        raise FetchError(API, f"Hephaestus: unexpected answer ({type(e).__name__}: {e})")
    return hits
