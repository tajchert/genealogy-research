"""FBC — Federacja Bibliotek Cyfrowych (federated index of ~all Polish dLibra libraries) — photo adapter.

Shared by both skills (keep copies identical). One Solr query searches JBC, MBC, SBC, WBC, KPBC, Lublin,
Łódź, Podlasie, ... at once. The Solr endpoint https://fbc.pionier.net.pl/index/select is what the portal's
own pages call (found by logging XHR from a dLibra 7 site, checked Dec 2026); it is open JSON.
The FBC web UI and some dLibra sites (WBC Poznań) sit behind a "High Load - Verifying Browser"
proof-of-work page: that is a bot wall, so we never solve it, we raise WallError with the manual URL.
Photo mode: open-access items whose dc_type is a photograph / postcard / image; Polona items are skipped
(the polona adapter covers them natively). `years` filters on the indexed `single_date`.
"""
import json
import re

from portal_common import Hit, WallError, FetchError

SOLR = "https://fbc.pionier.net.pl/index/select"
PORTAL = {
    "id": "fbc_dlibra", "name": "FBC (federated Polish dLibra libraries)", "kinds": ["photo"],
    "regions": ["pl"], "needs": "api", "key_env": None,
    "about": "photos and postcards of regional digital libraries",
    "status": "checked Dec 2026: open Solr JSON at /index/select, <1 s; the FBC UI itself shows a PoW wall",
    "manual_url": "https://fbc.pionier.net.pl/search#/results?q={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
}
PHOTO_TYPES = ["fotografia", "pocztówka", "image", "Photography", "fotografie", "karta pocztowa",
               "negatyw", "dokument ikonograficzny"]
FIELDS = ("id,tech_objectId,tech_url,tech_sourceId,dc_title,dc_type,dc_date,dcterms_issued,dc_description,"
          "dc_subject,dc_creator,dc_identifier,dc_rights,dcterms_license,plmet_callNumber,"
          "europeana_dataProvider,europeana_object,europeana_isShownBy,date")


def _first(v):
    if isinstance(v, list):
        return str(v[0]) if v else ""
    return str(v or "")


def _url(d):
    if d.get("tech_url"):
        return d["tech_url"]
    for i in d.get("dc_identifier") or []:
        if str(i).startswith("http"):
            return str(i)
    return "https://fbc.pionier.net.pl/id/" + (d.get("tech_objectId") or d.get("id", ""))


def _rights(d):
    lic = d.get("dcterms_license") or ""
    if "publicdomain" in lic or any("omena publiczna" in x for x in d.get("dc_rights") or []):
        return "public domain"
    return lic or _first(d.get("dc_rights"))[:60]


def search(http, query, *, years=None, place=None, limit=20):
    fq = ['dcterms_accessRights:"Dostęp otwarty"', "dc_type:(" + " OR ".join(f'"{t}"' for t in PHOTO_TYPES) + ")",
          '-europeana_dataProvider:"CBN Polona"']
    if years and (years[0] or years[1]):
        fq.append(f"single_date:[{years[0] or 1000}-01-01T00:00:00Z TO {years[1] or 2100}-12-31T23:59:59Z]")
    params = [("q", query), ("rows", max(1, min(limit, 100))), ("wt", "json"), ("fl", FIELDS)] + [("fq", x) for x in fq]
    body = http.get_text(SOLR, params=params)
    if re.search(r"Verifying Browser|High Load", body[:3000]):
        raise WallError(SOLR, "proof-of-work wall (High Load - Verifying Browser)")
    try:
        data = json.loads(body)
    except ValueError:
        raise FetchError(SOLR, "response is not JSON")
    resp = data.get("response", {})
    hits = []
    for d in resp.get("docs", [])[:limit]:
        types = [t.lower() for t in d.get("dc_type") or []]
        kind = "postcard" if any("pocztówk" in t or "karta" in t for t in types) else "photo"
        desc = " · ".join(x for x in (_first(d.get("dc_description")), ", ".join((d.get("dc_subject") or [])[:5])) if x)
        hits.append(Hit(
            portal="fbc_dlibra", query=query, title=_first(d.get("dc_title")) or "(untitled)", url=_url(d),
            date=_first(d.get("dc_date")) or _first(d.get("dcterms_issued")) or _first(d.get("date"))[:4],
            kind=kind, snippet=desc, image_url=d.get("europeana_object") or d.get("europeana_isShownBy") or "",
            holder=d.get("europeana_dataProvider", ""), signature=_first(d.get("plmet_callNumber")),
            rights=_rights(d), extra={"objectId": d.get("tech_objectId"), "source": d.get("tech_sourceId"),
                                      "creator": _first(d.get("dc_creator")), "total": resp.get("numFound")}))
    return hits
