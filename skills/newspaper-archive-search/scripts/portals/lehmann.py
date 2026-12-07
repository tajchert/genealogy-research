"""Lehmann (Allgemeiner Wohnungs-Anzeiger, Vienna address books 1859-1942) at digital.wienbibliothek.at.

Manual only (checked Dec 2026): the Wienbibliothek Digital (Visual Library) answers every script with HTTP 200 and a
"Verifying your browser" proof-of-work page (difficulty 21), so there is no scripted access. We do not solve it:
search() raises WallError with the one-click search URL for the user's own browser. The URL form is the Visual
Library's usual quick search and could not be tested behind the wall; if it opens the start page instead of results,
type the name into the search box at https://digital.wienbibliothek.at/ and pick "Lehmann" under the periodicals.
Entries are name, occupation, street address (one line per person), so the hit for a Vienna ancestor is a street
and house number: the starting point for the Meldezettel and parish searches. Newspapers of Vienna are in ANNO.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "lehmann", "name": "Lehmann Vienna address books (Wienbibliothek Digital)", "kinds": ["newspaper"],
    "regions": ["at", "cz", "hu", "pl"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: proof-of-work 'Verifying your browser' page for scripts; open in your own browser",
    "manual_url": "https://digital.wienbibliothek.at/search/quick?query={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 2},
}


def compile_query(q):
    """One-click URL with the surname (Lehmann lists persons by surname + first name); the form's other filters
    could not be checked behind the wall, so dates, places and booleans are left to the user."""
    sur = ""
    for terms, _d in q.near:
        if len(terms) >= 2:
            sur = " ".join(terms)
            break
    text = q.raw or sur or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g])
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"query": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (proof-of-work challenge)")
