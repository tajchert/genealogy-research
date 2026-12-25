#!/usr/bin/env python3
"""Numbered search-link table for historical photographs of a place, event or studio.

Builds one-click links (portals, image search, historical maps) for the place names you give
(modern + old/German/Russian forms) and, with --fetch, queries two OPEN APIs (Europeana,
Wikimedia Commons) and prints title, credit line, licence and link per hit. Nothing behind a bot
wall is ever fetched by this script; walled portals only get a link for the user's browser.

Usage:
  python3 photo_search_links.py --place "Siedlce" --alt "Седлец,Sedlez" --years 1900-1939
  python3 photo_search_links.py --place "Biała Podlaska" --extra "straż pożarna" --markdown
  python3 photo_search_links.py --place Siedlce --years 1900-1939 --fetch --limit 5
  python3 photo_search_links.py --studio "Jan Mieczkowski" --place Warszawa
Options:
  --place   modern place name (required unless --studio is given)
  --alt     comma-separated old/other names (German, Russian, Ukrainian, Yiddish ...)
  --extra   extra keywords added to the generic queries (school, OSP, regiment, kościół ...)
  --years   FROM-TO, used where a portal supports a date filter
  --studio  photographer/studio name instead of (or with) a place
  --fetch   also call the Europeana and Wikimedia Commons APIs (needs internet)
  --wskey   Europeana API key (default: the public demo key api2demo - rate limited, get your own)
  --markdown  print a Markdown table instead of plain text
"""
import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "old-photo-search/1.0 (genealogy research helper; stdlib urllib)"
DLIBRA = [  # regional digital libraries on dLibra: host, label (checked Dec 2026, 200)
    ("mbc.cyfrowemazowsze.pl", "Mazowiecka BC (Mazovia)"),
    ("jbc.bj.uj.edu.pl", "Jagiellonian DL (Kraków/Galicia)"),
    ("sbc.org.pl", "Silesian DL (Śląska BC)"),
    ("bc.wbp.lublin.pl", "Lublin DL"),
    ("pbc.gda.pl", "Pomeranian DL (Gdańsk)"),
    ("www.wbc.poznan.pl", "Wielkopolska DL (Poznań)"),
]


ROBOTS_CLOSED = {"mbc.cyfrowemazowsze.pl"}
ROBOTS = "robots.txt closes it to scripts and agents (checked Dec 2026)"


def q(s):
    return urllib.parse.quote_plus(s)


def build_rows(names, extra, years, studio):
    """Return list of (group, label, url, how, note). `how` = browser | user | open"""
    rows = []
    main = names[0] if names else studio
    terms = [t for t in names] if names else [studio]
    y0, y1 = (years or (None, None))

    def add(group, label, url, how, note=""):
        rows.append((group, label, url, how, note))

    for n in terms:
        base = " ".join([n] + ([studio] if studio and names else []))
        withx = (base + " " + extra).strip()
        pl_queries = [base, f"{base} fotografia", f"{base} pocztówka"]
        # --- Poland
        add("PL", f"Polona: {base}", f"https://polona.pl/search/?query={q(base)}&filters=public:1", "browser", "public-domain filter on; SPA, needs JS")
        add("PL", f"Polona postcards: {base}", f"https://polona.pl/search/?query={q('pocztówka ' + base)}&filters=public:1", "browser")
        add("PL", f"FBC (all Polish digital libraries): {withx}", f"https://fbc.pionier.net.pl/search#/results?q={q(withx)}", "browser", "federated, finds regional DL photos; JS")
        for host, lab in DLIBRA:
            add("PL", f"{lab}: {withx}", f"https://{host}/dlibra/results?q={q(withx)}&action=SimpleSearchAction&type=-6&p=0",
                *(("user", ROBOTS) if host in ROBOTS_CLOSED else ("browser",)))
        add("PL", f"fotopolska.eu place page: {n}", "https://fotopolska.eu/" + urllib.parse.quote(n.replace(" ", "_")), "open", "place pages exist only for the modern Polish name")
        add("PL", f"polska-org.pl via Google: {n}", f"https://www.google.com/search?q={q('site:polska-org.pl ' + n)}", "user", "polska-org.pl blocks bots (403); user's browser only")
        add("PL", f"NAC photo archive via Google: {n}", f"https://www.google.com/search?q={q('site:audiovis.nac.gov.pl ' + n)}", "user", "audiovis.nac.gov.pl and szukajwarchiwach sit behind an Incapsula check for scripts")
        # --- Europe
        add("EU", f"Europeana images: {withx}", f"https://www.europeana.eu/en/search?query={q(withx)}&qf=TYPE%3AIMAGE" + (f"&qf=YEAR%3A{y0}" if y0 and y0 == y1 else ""), "browser", "aggregates NAC, Polona, DDB, Gallica ...; rights filter in the side bar")
        add("EU", f"Wikimedia Commons files: {withx}", f"https://commons.wikimedia.org/w/index.php?search={q(withx)}&ns6=1&ns14=1", "browser", "licence and source on each file page")
        add("EU", f"Commons category: {n}", "https://commons.wikimedia.org/wiki/Category:" + urllib.parse.quote(n.replace(" ", "_")), "open", "category name may differ (e.g. Category:Siedlce)")
        add("DE/AT", f"Deutsche Fotothek: {n}", f"https://www.deutschefotothek.de/cms/suche.xml?q={q(n)}", "user", f"Saxony-centred, also Silesia/Prussian views; {ROBOTS}")
        add("DE/AT", f"Deutsche Digitale Bibliothek (media): {withx}", f"https://www.deutsche-digitale-bibliothek.de/searchresults/media?query={q(withx)}&isThumbnailFiltered=true", "browser")
        add("DE/AT", f"Wien Museum Online Collection: {n}", f"https://sammlung.wienmuseum.at/suche/?q={q(n)}", "browser", "Vienna and Habsburg views")
        add("CZ/LT", f"Czech Digital Library (Kramerius): {n}", f"https://www.digitalniknihovna.cz/search?q={q(n)}", "browser")
        add("CZ/LT", f"Lithuanian epaveldas: {n}", f"https://www.epaveldas.lt/search?q={q(n)}", "browser", "use the Lithuanian name form")
        # --- Jewish / Holocaust
        add("JW", f"USHMM collections: {n}", f"https://collections.ushmm.org/search/?q={q(n)}", "user", f"photo archive incl. pre-war community photos; {ROBOTS}")
        add("JW", f"Yad Vashem photo archive (home): {n}", "https://collections.yadvashem.org/en/photos", "browser", "enter the place in the search box; no stable query URL")
        # --- US
        add("US", f"NYPL Digital Collections: {n}", f"https://digitalcollections.nypl.org/search/index?keywords={q(n)}", "browser", "Incapsula check for scripts")
        add("US", f"US Library of Congress photos: {n}", f"https://www.loc.gov/photos/?q={q(n)}", "browser", "403 for scripts; browser fine")
        add("US", f"NARA catalog: {n}", f"https://catalog.archives.gov/search?q={q(n)}", "browser", "JS app")
        # --- general web / reverse tools
        yq = f"&tbs=cdr:1,cd_min:1/1/{y0},cd_max:12/31/{y1}" if y0 and y1 else ""
        for qq in pl_queries[:3]:
            add("WEB", f"Google Images: {qq}", f"https://www.google.com/search?q={q(qq)}&tbm=isch{yq}", "user")
        add("WEB", f"Bing Images: {base} stare zdjęcie", f"https://www.bing.com/images/search?q={q(base + ' stare zdjęcie')}", "user")
        add("WEB", f"DuckDuckGo site:fotopolska.eu: {n}", f"https://duckduckgo.com/?q={q('site:fotopolska.eu ' + n)}", "user")
    # --- maps (one set, main name)
    add("MAP", "Geoportal (historical orthophoto layers, 'Ortofotomapa - archiwalna')", "https://mapy.geoportal.gov.pl/imap/Imgp_2.html", "browser", "layer picker: Archiwalne zdjęcia lotnicze; place the pin, then compare years")
    add("MAP", "Mapire (Habsburg + other historical maps)", "https://mapire.eu/en/", "browser", "403 for scripts; find the village on the 1860s survey")
    add("MAP", f"Google Maps / Street View (use the clock icon for past imagery): {main}", f"https://www.google.com/maps/search/{q(main)}", "user")
    return rows


def fetch_europeana(query, years, wskey, limit):
    p = {"wskey": wskey, "query": query, "rows": str(limit), "profile": "standard", "media": "true"}
    qfs = ["TYPE:IMAGE"]
    if years:
        qfs.append("YEAR:[%d TO %d]" % years)
    qs = urllib.parse.urlencode(p) + "".join("&qf=" + urllib.parse.quote(x) for x in qfs)
    data = http_json("https://api.europeana.eu/record/v2/search.json?" + qs)
    out = []
    for it in data.get("items", []):
        title = (it.get("title") or ["(no title)"])[0]
        prov = (it.get("dataProvider") or [""])[0]
        rights = (it.get("rights") or [""])[0].replace("http://rightsstatements.org/vocab/", "").replace("http://creativecommons.org/", "")
        out.append((title, prov, rights, (it.get("edmIsShownAt") or [it.get("guid", "")])[0], it.get("year", [""])[0] if it.get("year") else ""))
    return data.get("totalResults", 0), out


def fetch_commons(query, limit):
    p = {"action": "query", "generator": "search", "gsrsearch": query, "gsrnamespace": "6", "gsrlimit": str(limit),
         "prop": "imageinfo", "iiprop": "url", "iiextmetadatafilter": "LicenseShortName|Artist|Credit|DateTimeOriginal",
         "format": "json"}
    p["iiprop"] = "url|extmetadata"
    data = http_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    out = []
    for pg in sorted((data.get("query", {}).get("pages", {})).values(), key=lambda x: x.get("index", 0)):
        ii = (pg.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "?")
        dt = md.get("DateTimeOriginal", {}).get("value", "")
        out.append((pg["title"].replace("File:", ""), lic, dt[:60], ii.get("descriptionurl", "")))
    return out


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--place", help="modern place name")
    ap.add_argument("--alt", default="", help="comma-separated old/other names")
    ap.add_argument("--extra", default="", help="extra keywords (school, OSP, regiment ...)")
    ap.add_argument("--years", help="FROM-TO, e.g. 1900-1939")
    ap.add_argument("--studio", default="", help="photographer / studio name")
    ap.add_argument("--fetch", action="store_true", help="also query Europeana and Commons APIs")
    ap.add_argument("--wskey", default="api2demo", help="Europeana API key (default: public demo key)")
    ap.add_argument("--limit", type=int, default=5, help="hits per API (default 5)")
    ap.add_argument("--markdown", action="store_true", help="Markdown table")
    a = ap.parse_args(argv)
    if not a.place and not a.studio:
        ap.error("give --place and/or --studio")
    names = [n.strip() for n in ([a.place] if a.place else []) + a.alt.split(",") if n.strip()]
    years = None
    if a.years:
        try:
            y0, y1 = (int(x) for x in a.years.split("-"))
            years = (y0, y1)
        except ValueError:
            ap.error("--years must look like 1900-1939")
    rows = build_rows(names, a.extra, years, a.studio.strip())
    print("# Photo search links - %s%s  (generated; 'user' = open in your own browser)" % (
        ", ".join(names) or a.studio, "  %s" % a.years if a.years else ""))
    if a.markdown:
        print("\n| # | Group | Where | Link | Via |\n|---|---|---|---|---|")
        for i, (g, lab, url, how, note) in enumerate(rows, 1):
            print("| %d | %s | %s%s | <%s> | %s |" % (i, g, lab, " - " + note if note else "", url, how))
    else:
        for i, (g, lab, url, how, note) in enumerate(rows, 1):
            print("%3d. [%s] %s (%s)%s\n     %s" % (i, g, lab, how, " - " + note if note else "", url))
    if a.fetch:
        for n in names or [a.studio]:
            query = (n + " " + a.extra).strip()
            print("\n## Europeana API: %s" % query)
            try:
                total, hits = fetch_europeana(query, years, a.wskey, a.limit)
                print("total %s, showing %d" % (total, len(hits)))
                for t, prov, rights, link, yr in hits:
                    print("- %s | %s | %s | %s | %s" % (t[:90], yr, prov, rights, link))
            except (urllib.error.URLError, OSError, ValueError) as e:
                print("(failed: %s)" % e)
            print("\n## Wikimedia Commons API: %s" % query)
            try:
                for t, lic, dt, link in fetch_commons(query, a.limit):
                    print("- %s | %s | %s | %s" % (t[:90], lic, dt, link))
            except (urllib.error.URLError, OSError, ValueError) as e:
                print("(failed: %s)" % e)
        print("\nReuse terms: check the licence/rights field per item before publishing; keep the credit line.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
