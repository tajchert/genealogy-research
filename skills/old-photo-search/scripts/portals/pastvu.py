"""PastVu — geotagged historical photos, searched by coordinates (the only geo search in this skill).

Open JSON API (checked Dec 2026, no key): https://pastvu.com/api2?method=photo.giveNearestPhotos&params={json}
returns the photos nearest to a point, 30 per call (`skip` pages), with optional `year`/`year2` filter and a
`distance` radius in metres. The portal has no text search, so the adapter first turns `place` into a point:

  * a literal `lat,lon` or `lat,lon,radius_m` (e.g. "52.1676,22.29,3000") is used as is;
  * otherwise Wikidata `wbsearchentities` -> the first item with a P625 coordinate; Nominatim (<= 1 req/s,
    descriptive User-Agent from Http) only if Wikidata has none.

The radius defaults to 5 km (pass `lat,lon,radius_m` for a larger or smaller area). Photo details (author, source archive, description) need one more call per photo
(`photo.giveForPage`); the top DETAIL_TOP hits are enriched with it, the rest only carry title/year/geo.
Many PastVu photos are scans from state archives (NAC, Polona), so `holder` shows the source link.
Rights: PastVu photos are CC BY-NC; credit the uploader and the original source.
"""
import json
import math
import re

from portal_common import FetchError, Hit

API = "https://pastvu.com/api2"
SITE = "https://pastvu.com"
WD = "https://www.wikidata.org/w/api.php"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
DEFAULT_RADIUS = 5000
PAGE = 30
DETAIL_TOP = 8
PORTAL = {
    "id": "pastvu", "name": "PastVu (geotagged historical photos, by coordinates)", "kinds": ["photo"],
    "regions": ["pl", "ru", "ua", "by", "lt", "lv", "ee", "world"], "needs": "api", "key_env": None,
    "about": "old views on a map; no text search",
    "status": "checked Dec 2026: open JSON API ~1 s/call; geo search around a point, year filter, 30 per call",
    "manual_url": "https://pastvu.com/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 1},
}
_COORD = re.compile(r"^\s*(-?\d{1,3}(?:\.\d+)?)\s*[,;]\s*(-?\d{1,3}(?:\.\d+)?)\s*(?:[,;]\s*(\d{2,6}))?\s*$")


def parse_point(text):
    """'52.17,22.29' or '52.17,22.29,3000' -> (lat, lon, radius) or None."""
    m = _COORD.match(text or "")
    if not m:
        return None
    lat, lon = float(m.group(1)), float(m.group(2))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon, int(m.group(3)) if m.group(3) else DEFAULT_RADIUS


def _wikidata_point(http, name):
    found = http.get_json(WD, params={"action": "wbsearchentities", "search": name, "language": "en",
                                      "uselang": "en", "type": "item", "limit": 6, "format": "json"})
    ids = [x["id"] for x in found.get("search", [])]
    if not ids:
        return None
    ents = http.get_json(WD, params={"action": "wbgetentities", "ids": "|".join(ids), "props": "claims",
                                     "format": "json"}).get("entities", {})
    for i in ids:                       # search order = relevance (the city comes before its gmina)
        for c in (ents.get(i, {}).get("claims", {}).get("P625") or []):
            v = c.get("mainsnak", {}).get("datavalue", {}).get("value") or {}
            if "latitude" in v and "longitude" in v:
                return float(v["latitude"]), float(v["longitude"]), f"Wikidata {i}"
    return None


def _nominatim_point(http, name):
    rows = http.get_json(NOMINATIM, params={"q": name, "format": "jsonv2", "limit": 1})
    if rows:
        return float(rows[0]["lat"]), float(rows[0]["lon"]), "Nominatim " + rows[0].get("display_name", "")[:60]
    return None


def geocode(http, place):
    """place name or 'lat,lon[,radius]' -> (lat, lon, radius_m, source) or None. Cached per Http run."""
    pt = parse_point(place)
    if pt:
        return pt[0], pt[1], pt[2], "literal coordinates"
    cache = http.__dict__.setdefault("_pastvu_geo", {})
    key = (place or "").strip().lower()
    if key not in cache:
        found = None
        for fn in (_wikidata_point, _nominatim_point):
            try:
                found = fn(http, place)
            except FetchError:
                found = None
            if found:
                break
        cache[key] = found
    f = cache[key]
    return (f[0], f[1], DEFAULT_RADIUS, f[2]) if f else None


def _metres(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2
         + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742000 * math.asin(math.sqrt(a))


def _call(http, method, params):
    data = http.get_json(API, params={"method": method, "params": json.dumps(params, separators=(",", ":"))})
    if "error" in data and "result" not in data:
        raise FetchError(API, f"{method}: {data['error']}")
    return data.get("result") or {}


def _strip(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", s).strip()


def _hit(p, query, origin, geo_src):
    geo = p.get("geo") or []
    dist = int(_metres(origin[0], origin[1], geo[0], geo[1])) if len(geo) == 2 else None
    year = p.get("year")
    year2 = p.get("year2")
    date = str(year) if year and (not year2 or year2 == year) else (f"{year}-{year2}" if year else "")
    cid = p["cid"]
    return Hit(
        portal="pastvu", query=query, title=p.get("title") or f"PastVu photo {cid}", url=f"{SITE}/p/{cid}",
        date=date, kind="photo", image_url=f"{SITE}/_p/d/{p['file']}", holder="PastVu (uploader / source: see photo)",
        signature=str(cid), rights="CC BY-NC (PastVu); credit uploader and original source",
        extra={"geo": geo, "distance_m": dist, "direction": p.get("dir", ""), "original": f"{SITE}/_p/a/{p['file']}",
               "comments": p.get("ccount", 0), "anchor": geo_src})


def details(http, cid):
    """photo.giveForPage -> dict(author, source, description, year, regions…)."""
    ph = _call(http, "photo.giveForPage", {"cid": int(cid)}).get("photo") or {}
    return {"author": (ph.get("user") or {}).get("disp") or (ph.get("user") or {}).get("login", ""),
            "source": _strip(ph.get("source")), "description": _strip(ph.get("desc")),
            "uploaded": (ph.get("ldate") or "")[:10], "author_orig": _strip(ph.get("author")),
            "regions": [r.get("title_local") or r.get("title_en") for r in ph.get("regions") or []],
            "year": ph.get("y") or ph.get("year")}


def _enrich(http, h):
    try:
        d = details(http, h.signature)
    except FetchError:
        return
    h.extra.update({k: v for k, v in d.items() if v})
    src = d.get("source") or ""
    if src:
        url = re.search(r"https?://\S+", src)
        h.holder = "PastVu; source: " + (url.group(0) if url else src)[:120]
    if d.get("description"):
        h.snippet = d["description"][:300]


def search(http, query, *, years=None, place=None, limit=20):
    anchor = place or query
    seen_runs = http.__dict__.setdefault("_pastvu_runs", set())
    run_key = (anchor.strip().lower(), years, limit)
    if run_key in seen_runs:            # alt name forms of one place resolve to the same point: ask once
        return []
    seen_runs.add(run_key)
    geo = geocode(http, anchor)
    if not geo:
        http.note(f"pastvu: could not place {anchor!r}; pass --place 'lat,lon[,radius_m]'")
        return []
    lat, lon, radius, src = geo
    base = {"geo": [lat, lon], "distance": radius}
    if years and years[0]:
        base["year"] = int(years[0])
    if years and years[1]:
        base["year2"] = int(years[1])
    out, skip = [], 0
    while len(out) < limit:
        res = _call(http, "photo.giveNearestPhotos", dict(base, limit=min(PAGE, limit - len(out)), skip=skip))
        photos = res.get("photos") or []
        out += [_hit(p, query, (lat, lon), src) for p in photos]
        if len(photos) < PAGE:
            break
        skip += PAGE
    out = out[:limit]
    for h in out[:DETAIL_TOP]:
        _enrich(http, h)
    return out


def fetch_text(http, hit):
    """Title, date, uploader, source archive and description of one photo."""
    d = details(http, hit.signature or hit.url.rsplit("/", 1)[-1])
    parts = [hit.title, f"Date: {hit.date}" if hit.date else "", f"Uploader: {d['author']}" if d["author"] else "",
             f"Source: {d['source']}" if d["source"] else "", d["description"], "Regions: " + ", ".join(d["regions"])]
    return "\n".join(x for x in parts if x and not x.endswith(": "))
