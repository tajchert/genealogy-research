"""Bildarchiv Ostpreußen — ~100,000 images of East Prussia (towns, villages, streets, houses, people).

The search page is a JS app, but its two AJAX calls work as plain HTTP (found by logging the page's XHR with
Playwright, Dec 2026; no key, no wall, ~1 s):
  1. GET  /suche/ajax/ajax_getpicids.pl?searchtext=<text>&von=<year>&bis=<year>&json=1  -> {"ids": [...]}
          (all matching image ids at once; text is ANDed word by word over title DE/PL, description, historic
          and modern place names, authors; `von`/`bis` are years of the photo)
  2. POST /suche/ajax/ajax_getdbdata_suche.pl  relation=bildinfos_json&ids=21_22_23&count=3  -> parallel arrays
          (titel_de, aufnahmedatumvon/bis, ortsnamensliste, filelink_300/600/1000, filesource …)
Only the first `limit` ids are fetched in step 2. Coverage is East Prussia (plus some Memelland/Danzig/Warmia):
a Mazovian place returns 0 hits. Use the German historical name (Tilsit, Allenstein, Lötzen), the Polish or
Russian modern name also matches on many records. Images belong to their sources (`filesource`, info page in
extra.source_info): link and credit, do not copy.
"""
import json
import re

from portal_common import Hit

BASE = "https://www.bildarchiv-ostpreussen.de"
PORTAL = {
    "id": "ostpreussen", "name": "Bildarchiv Ostpreußen (East Prussia, ~100k images)", "kinds": ["photo"],
    "regions": ["de", "ru", "pl", "lt"], "needs": "api", "key_env": None,
    "about": "East Prussia only; German historical names",
    "status": "checked Dec 2026: two plain-HTTP AJAX calls (id search + record details), ~1 s each; year filter",
    "manual_url": "https://www.bildarchiv-ostpreussen.de/suche/index.html.de?qp=searchtext%3D{q}",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 3},
}


def _get(arr, i, default=""):
    return arr[i] if isinstance(arr, list) and i < len(arr) and arr[i] not in (None, "") else default


def _date(lo, hi):
    if not lo:
        return ""
    return str(lo) if not hi or hi == lo else f"{lo}-{hi}"


def parse(info, query, total=0):
    hits = []
    ids = info.get("id") or []
    for i, pid in enumerate(ids):
        title = _get(info.get("titel_de"), i) or _get(info.get("titel_pl"), i) or f"Bild {pid}"
        place = re.sub(r"\s+", " ", _get(info.get("ortsnamensliste"), i)).strip(", ")
        area = _get(info.get("ortsgebietsnamensliste"), i).strip()
        src = _get(info.get("filesource"), i)
        orig = re.sub(r"<[^>]+>", " ", _get(info.get("orgfilename"), i)).split()
        hits.append(Hit(
            portal="ostpreussen", query=query, title=title, url=f"https://bildarchiv-ostpreussen.de/suche/index.html?ids={pid}",
            date=_date(_get(info.get("aufnahmedatumvon"), i, 0), _get(info.get("aufnahmedatumbis"), i, 0)),
            kind="photo", snippet="; ".join(x for x in (place, area, _get(info.get("titel_pl"), i)) if x),
            image_url=_get(info.get("filelink_600"), i) or _get(info.get("filelink_300"), i),
            holder="Bildarchiv Ostpreußen" + (f" (source id {src})" if src else ""),
            signature=f"ID{int(pid):06d}",
            rights="© of the source named in the record; link and credit only",
            extra={"place": place, "area": area, "total_matches": total, "image_1000": _get(info.get("filelink_1000"), i),
                   "thumb": _get(info.get("filelink_300"), i), "title_pl": _get(info.get("titel_pl"), i),
                   "file": orig[0] if orig else "",
                   "source_info": f"{BASE}/cgi-bin/bildarchiv/suche/show_quelleninfos.cgi?id={src}" if src else ""}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    params = {"maxpics": 100000, "typ": 0, "searchtext": query, "orderby": 8, "json": 1,
              "lon1": 10, "lon2": 30, "lat1": 60, "lat2": 50}
    if years and years[0]:
        params["von"] = years[0]
    if years and years[1]:
        params["bis"] = years[1]
    ids = http.get_json(f"{BASE}/suche/ajax/ajax_getpicids.pl", params=params).get("ids") or []
    if not ids:
        return []
    total = len(ids)
    ids = ids[:limit]
    info = http.post_form(f"{BASE}/suche/ajax/ajax_getdbdata_suche.pl", {
        "relation": "bildinfos_json", "seqstart": 0, "count": len(ids), "ids": "_".join(ids), "mode": "preview",
        "ft_searchterms": query, "checkedlist": "0" * len(ids), "username": "", "passwort": "", "time": 1})
    return parse(json.loads(info), query, total=total)[:limit]


def fetch_text(http, hit):
    """Title (DE/PL), place, date and source of one image record."""
    e = hit.extra
    return "\n".join(x for x in (
        hit.title, e.get("title_pl", ""), f"Ort: {e.get('place', '')}", f"Gebiet: {e.get('area', '')}",
        f"Aufnahmedatum: {hit.date}", f"Datei: {e.get('file', '')}", f"Quelle: {e.get('source_info', '')}") if x)
