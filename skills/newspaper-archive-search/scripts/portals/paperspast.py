"""Papers Past (National Library of New Zealand) — NZ newspapers 1839-1950, OCR articles. MANUAL ONLY.

STATUS (checked Dec 2026): paperspast.natlib.govt.nz serves an Incapsula challenge page ("_Incapsula_Resource")
to scripts and to headless Chromium alike, so this portal is not automated: the runner skips it and prints
the one-click search URL. Alternative that is open: DigitalNZ (api.digitalnz.org, free key) indexes Papers
Past articles, but it needs a key and is not implemented here.
"""
from portal_common import WallError

PORTAL = {
    "id": "paperspast", "name": "Papers Past (NLNZ)", "kinds": ["newspaper"], "regions": ["nz", "world"],
    "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Incapsula challenge for scripts and headless browser -> manual link only",
    "manual_url": "https://paperspast.natlib.govt.nz/newspapers?query={q}",
}


def search(http, query, *, years=None, place=None, limit=20):
    raise WallError("https://paperspast.natlib.govt.nz/newspapers?query=" + query.replace(" ", "+"),
                    "bot wall (Incapsula); open manually")
