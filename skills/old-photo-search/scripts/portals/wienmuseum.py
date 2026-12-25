"""Wien Museum Online Sammlung — photos, postcards, prints, plans; many records are open content (CC0).

The site is a Vue app on top of a Meilisearch index (found by logging its XHR with Playwright, Dec 2026):
POST https://sammlung.wienmuseum.at/indexes/public-objects-de/search with {"q", "filter", "offset", "limit"}
returns typo-tolerant full-text hits and takes numeric filters (`lowerBound >= 1900`, `upperBound <= 1939`).
The index needs the *public, search-only* bearer key that the site's own JavaScript hands to every browser
(chunk `search.<hash>.js`). The adapter reads it at run time from that chunk (path: /suche/ -> main.js ->
chunk map -> search chunk), so nothing is hard-coded and a changed key is picked up. If that discovery fails,
set WIENMUSEUM_SEARCH_KEY or use the manual link. No login, no wall, ~0.2 s per search, 1.3 MB one-time
download of main.js (cached by Http).
Good for Vienna and Austro-Hungarian material: Lemberg war postcards, Galician cities, Vienna topography.
`years` is applied server-side (record overlaps the range). Rights: open-content records carry a CC0 label
in `rights`; otherwise follow the object page.
"""
import os
import re

from portal_common import FetchError, Hit

BASE = "https://sammlung.wienmuseum.at"
INDEX = f"{BASE}/indexes/public-objects-de/search"
PORTAL = {
    "id": "wienmuseum", "name": "Wien Museum Online Sammlung (Vienna, Austria-Hungary; CC0 images)",
    "kinds": ["photo"], "regions": ["at", "pl", "ua", "cz", "hu"], "needs": "api", "key_env": None,
    "about": "Vienna and Austria-Hungary, CC0 flag",
    "status": "checked Dec 2026: Meilisearch behind the site's public search key (read from its JS); ~0.2 s",
    "manual_url": "https://sammlung.wienmuseum.at/suche/?fullText={q}&layout=NORMAL",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}
_KEY = {}


def extract_key(chunk):
    m = re.search(r'apiKey:\s*"([0-9a-f]{20,})"', chunk or "")
    return m.group(1) if m else ""


def _chunk_url(main_js):
    """Webpack map: {187:"search", …} and {187:"<hash>", …} -> /dist/js/search.<hash>.js."""
    cid = re.search(r'(\d+):"search"', main_js)
    if not cid:
        return ""
    h = re.search(r'[{,]%s:"([0-9a-f]{16,})"' % cid.group(1), main_js)
    return f"{BASE}/dist/js/search.{h.group(1)}.js" if h else ""


def search_key(http):
    env = os.environ.get("WIENMUSEUM_SEARCH_KEY")
    if env:
        return env
    if "key" not in _KEY:
        page = http.get_text(f"{BASE}/suche/")
        main = re.search(r'/dist/js/main\.[0-9a-f]+\.js', page)
        if not main:
            raise FetchError(BASE, "main.js not found on /suche/ (site changed?)")
        chunk = _chunk_url(http.get_text(BASE + main.group(0)))
        key = extract_key(http.get_text(chunk)) if chunk else ""
        if not key:
            raise FetchError(BASE, "search key not found in the site's JS (site changed?); set WIENMUSEUM_SEARCH_KEY")
        _KEY["key"] = key
    return _KEY["key"]


def _filters(years):
    f = []
    if years and years[1]:
        f.append(f"lowerBound <= {int(years[1])}")
    if years and years[0]:
        f.append(f"upperBound >= {int(years[0])}")
    return f


def _kind(h):
    joined = " ".join(h.get("joinedClassifications") or []).lower()
    tech = " ".join(t.get("text", "") for t in h.get("techniques") or []).lower()
    if "postkarte" in joined:
        return "postcard"
    if "fotograf" in joined or "gelatine" in tech or "albumin" in tech or "negativ" in joined:
        return "photo"
    return "other"


def _date(h):
    d = (h.get("datings") or [{}])[0]
    if d.get("fullFrom"):
        txt = d["fullFrom"] + (f" - {d['fullTo']}" if d.get("fullTo") else "")
        return ((d.get("prefix") or "") + " " + txt).strip()
    lo, hi = h.get("lowerBound"), h.get("upperBound")
    return "" if not lo else (str(lo) if lo == hi else f"{lo}-{hi}")


def parse(data, query):
    hits = []
    for h in data.get("hits") or []:
        media = h.get("multimedia") or [{}]
        mm = next((m for m in media if m.get("preferred")), media[0])
        img = (mm.get("default") or mm.get("preview") or {}).get("jpg", "")
        rights = ", ".join(r.get("copyright", "") for r in h.get("objectRights") or [] if r.get("copyright"))
        people = "; ".join(f"{p['name']} ({p['role']})" if p.get("role") else p["name"] for p in h.get("people") or [])
        hits.append(Hit(
            portal="wienmuseum", query=query, title=h.get("mainTitle") or "(ohne Titel)",
            url=f"{BASE}/objekt/{h['id']}/", date=_date(h), kind=_kind(h),
            snippet="; ".join(x for x in ((h.get("joinedClassifications") or [""])[-1], people,
                                          ", ".join(h.get("dimensions") or [])) if x),
            image_url=f"{BASE}/{img}" if img else "", holder="Wien Museum", signature=str(h.get("inventoryNumber") or ""),
            rights=(rights + (" (open content)" if h.get("openContent") else "")).strip() or "see object page",
            extra={"people": people, "classifications": h.get("joinedClassifications") or [],
                   "full": f"{BASE}/{(mm.get('full') or {}).get('jpg', '')}" if (mm.get("full") or {}).get("jpg") else "",
                   "citation": mm.get("suggestedCitation", ""), "total": data.get("estimatedTotalHits"),
                   "open_content": bool(h.get("openContent"))}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    body = {"q": query, "filter": _filters(years), "offset": 0, "limit": min(max(limit, 1), 100)}
    data = http.post_json(INDEX, body, headers={"Authorization": f"Bearer {search_key(http)}"})
    return parse(data, query)[:limit]


def fetch_text(http, hit):
    """Title, date, classification, people and the museum's suggested citation (no extra request)."""
    return "\n".join(x for x in (hit.title, hit.date, hit.snippet, hit.extra.get("citation", "")) if x)
