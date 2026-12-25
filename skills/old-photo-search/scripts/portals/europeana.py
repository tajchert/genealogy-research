"""Europeana (aggregator of European libraries, archives, museums) — photo adapter, shared by both skills.

Open JSON Search API; the public demo key `api2demo` works but is rate-limited, so set EUROPEANA_API_KEY
(free at https://pro.europeana.eu/pages/get-api) for heavy use. Photo mode searches TYPE:IMAGE items that
have a thumbnail; `years` becomes a YEAR range filter. Newspaper full text is a different adapter
(europeana_news) and is not handled here.
"""
import os

from portal_common import Hit, classify_kind

API = "https://api.europeana.eu/record/v2/search.json"
PORTAL = {
    "id": "europeana", "name": "Europeana", "kinds": ["photo"],
    "regions": ["eu", "pl", "de", "at", "cz"], "needs": "api", "key_env": None,
    "about": "images of European collections with rights label",
    "status": "checked Dec 2026: open JSON API, demo key api2demo works (EUROPEANA_API_KEY optional), ~1 s",
    "manual_url": "https://www.europeana.eu/en/search?query={q}&qf=TYPE%3AIMAGE",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
}


def _first(v):
    if isinstance(v, list):
        return str(v[0]) if v else ""
    return str(v or "")


def _rights(url):
    u = _first(url)
    if "publicdomain/mark" in u or "publicdomain/zero" in u:
        return "public domain"
    return u


def _kind(it, title):
    """photo | postcard | other: TYPE:IMAGE also holds maps, plans and scanned documents, so read the
    Europeana concept labels (e.g. "Map", "Photograph"), title and description."""
    concepts = " ".join(str(x) for v in (it.get("edmConceptPrefLabelLangAware") or {}).values() for x in v)
    concepts += " " + " ".join(str(x) for x in it.get("edmConceptLabel") or [] if isinstance(x, str))
    return classify_kind(f"{concepts} {title} {_first(it.get('dcDescription'))}", default="photo")


def search(http, query, *, years=None, place=None, limit=20):
    params = [("wskey", os.environ.get("EUROPEANA_API_KEY") or "api2demo"), ("query", query),
              ("media", "true"), ("thumbnail", "true"), ("rows", max(1, min(limit, 100))),
              ("profile", "standard"), ("qf", "TYPE:IMAGE")]
    if years and (years[0] or years[1]):
        params.append(("qf", f"YEAR:[{years[0] or 1000} TO {years[1] or 2100}]"))
    data = http.get_json(API, params=params)
    hits = []
    for it in (data.get("items") or [])[:limit]:
        title = _first((it.get("dcTitleLangAware") or {}).get("pl")) or _first(it.get("title")) or "(untitled)"
        date = _first(it.get("year")) or _first([x.get("def") for x in it.get("edmTimespanLabel", [])])
        hits.append(Hit(
            portal="europeana", query=query, title=title, url=_first(it.get("guid")).split("?")[0],
            date=date, kind=_kind(it, title), snippet=_first(it.get("dcDescription")),
            image_url=_first(it.get("edmIsShownBy")) or _first(it.get("edmPreview")),
            holder=_first(it.get("dataProvider")), rights=_rights(it.get("rights")),
            extra={"id": it.get("id"), "provider": _first(it.get("provider")), "country": _first(it.get("country")),
                   "shown_at": _first(it.get("edmIsShownAt")), "preview": _first(it.get("edmPreview")),
                   "total": data.get("totalResults")}))
    return hits
