#!/usr/bin/env python3
"""Historical name forms of a place from GOV (gov.genealogy.net, the CompGen historical gazetteer).

  python3 gov_places.py Siedlce            # -> Siedlce  (GOV has only the Polish name)
  python3 gov_places.py Warszawa           # -> Warszawa, Warschau, Варшава, Varsovie
  python3 gov_places.py Lwów --json

Why: old newspapers and registers print the place the way the authorities of the day wrote it: Warschau,
Lemberg, Kattowitz, Варшава. `newspaper_search.py --place Lwów --place-forms` adds every form returned here
as one OR group, so one query covers all of them.

place_forms(name, *, http=None) -> list[str]
  deduplicated, the given form first, then pol, deu, rus, ukr, yid, bel, eng, other languages (max 8).
  Raises portal_common.FetchError / OSError when GOV cannot be reached; the runner turns that into a warning.

How it works (checked Dec 2026, no key, ~0.3 s): SOAP `searchByName` on
https://gov.genealogy.net/services/ComplexService (the REST API has no name search). The reply lists every
GOV object that has the name. Many names are shared by unrelated places (Siedlce also matches villages near
Oława and Danzig), so the result keeps only the most important type tier (city > town > village > rest),
anchored on the most populous object, plus same-named objects within 25 km of it.
Transliterations GOV writes in brackets ("Варшава (Warschawa)") are cut to the bare name.

Standard library only; with `http` (a portal_common.Http) the request is paced, cached and replayable from
fixtures; without it a plain urllib request with the skill's User-Agent is made.
"""
import argparse
import json
import math
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portal_common as pc  # noqa: E402

ENDPOINT = "https://gov.genealogy.net/services/ComplexService"
NS = "{http://gov.genealogy.net/data}"
LANG_ORDER = ["pol", "deu", "rus", "ukr", "yid", "bel", "lit", "ces", "slk", "hun", "eng", "fre", "lat"]
# GOV type id -> tier (lower is better): Stadt first, then smaller settlements, administrative units last
TIERS = {51: 0, 53: 0, 258: 0, 55: 1, 39: 1, 257: 1, 18: 1, 54: 2, 129: 3}
NEAR_KM = 25
MAX_FORMS = 8


def _envelope(name):
    esc = name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return ('<?xml version="1.0" encoding="UTF-8"?><soapenv:Envelope '
            'xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ws="http://gov.genealogy.net/ws">'
            f"<soapenv:Body><ws:searchByName><placename>{esc}</placename></ws:searchByName></soapenv:Body>"
            "</soapenv:Envelope>")


def _post(name, http=None):
    env, headers = _envelope(name), {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'}
    if http is not None:
        prev = http.portal
        http.set_portal("gov")
        try:
            return http._request("POST", ENDPOINT, env, headers)["body"]
        finally:
            http.set_portal(prev)
    req = urllib.request.Request(ENDPOINT, env.encode("utf-8"), dict(headers, **{
        "User-Agent": "genealogy-research-skill/1.0"}))
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def parse_objects(xml_text):
    """SOAP reply -> [{"id", "names": [(lang, value)], "types": [int], "lat", "lon", "pop"}]."""
    root = ET.fromstring(xml_text)
    out = []
    for o in root.iter(NS + "object"):
        pos = o.find(NS + "position")
        pop = o.find(NS + "population")
        types = [int(t.get("value")) for t in o.findall(NS + "type") if (t.get("value") or "").isdigit()]
        out.append({
            "id": o.get("id", ""),
            "names": [(n.get("lang", ""), n.get("value", "")) for n in o.findall(NS + "name") if n.get("value")],
            "types": types,
            "lat": float(pos.get("lat")) if pos is not None and pos.get("lat") else None,
            "lon": float(pos.get("lon")) if pos is not None and pos.get("lon") else None,
            "pop": int(pop.get("value")) if pop is not None and (pop.get("value") or "").isdigit() else 0,
        })
    return out


def _km(a, b):
    if None in (a["lat"], a["lon"], b["lat"], b["lon"]):
        return None
    p = math.pi / 180
    h = (math.sin((b["lat"] - a["lat"]) * p / 2) ** 2
         + math.cos(a["lat"] * p) * math.cos(b["lat"] * p) * math.sin((b["lon"] - a["lon"]) * p / 2) ** 2)
    return 12742 * math.asin(math.sqrt(h))


def _tier(o):
    return min([TIERS.get(t, 4) for t in o["types"]] or [4])


def _clean(value):
    """Bare name. "Варшава (Warschawa)" -> "Варшава" (a transliteration); "Śródmieście (Katowice)" is a
    district, not a name of the place, so a bracket after Latin script gives ""."""
    if "(" not in value:
        return value.strip()
    head = re.sub(r"\s*\([^)]*\)\s*", " ", value).strip()
    return head if head and not re.match(r"[A-Za-z\u00c0-\u024f]", head) else ""


def select_objects(objs, name):
    """The objects that are the place `name` (homonyms far away or of a lesser type are dropped)."""
    key = pc.fold(name)
    cand = [o for o in objs if any(pc.fold(_clean(v)) == key for _l, v in o["names"])]
    if not cand:
        return []
    best = min(_tier(o) for o in cand)
    tier = [o for o in cand if _tier(o) == best]
    anchor = max(tier, key=lambda o: o["pop"])
    keep = [anchor]
    for o in cand:
        if o is anchor:
            continue
        d = _km(anchor, o)
        if d is not None and d <= NEAR_KM:
            keep.append(o)
    return keep


def forms_from_objects(objs, name):
    keep = select_objects(objs, name)
    # Settlements (cities, towns, villages) count; districts, Kreise, parishes (lesser tiers than the best match) do
    # not. A village that is the only exact match (Nowa Wieś -> Neudorf) is the best match, so its aliases stay.
    cap = max(1, min((_tier(o) for o in keep), default=1))
    seen, found = set(), []
    for o in keep:
        if _tier(o) > cap:
            continue
        for lang, v in o["names"]:
            v = _clean(v)
            if not v or "=" in v or len(v) < 3:
                continue
            if re.search(r"Stadtgebiet|Umgebung|Kreis|Stalin", v):   # districts; 1953-56 interlude
                continue
            if pc.fold(v) not in seen:
                seen.add(pc.fold(v))
                found.append((lang, v))

    def rank(item):
        lang = item[0]
        return LANG_ORDER.index(lang) if lang in LANG_ORDER else len(LANG_ORDER)

    found.sort(key=rank)                                        # stable: GOV order inside a language
    out = [name]
    for _l, v in found:
        if pc.fold(v) not in {pc.fold(x) for x in out}:
            out.append(v)
    return out[:MAX_FORMS]


def place_forms(name, *, http=None):
    """Historical names of `name` from GOV, given form first. [name] when GOV does not know it."""
    name = (name or "").strip()
    if not name:
        return []
    return forms_from_objects(parse_objects(_post(name, http)), name)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("place", nargs="+", help="place name as written today (Siedlce, Lwów, Katowice)")
    ap.add_argument("--json", action="store_true", help="print a JSON list per place")
    a = ap.parse_args(argv)
    rc = 0
    for p in a.place:
        try:
            forms = place_forms(p)
        except Exception as e:                                  # noqa: BLE001 - CLI: report, keep going
            print(f"{p}: GOV unreachable ({e})", file=sys.stderr)
            rc = 1
            continue
        print(json.dumps({p: forms}, ensure_ascii=False) if a.json else f"{p}: " + ", ".join(forms))
    return rc


if __name__ == "__main__":
    sys.exit(main())
