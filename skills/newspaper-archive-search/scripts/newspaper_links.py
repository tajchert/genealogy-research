#!/usr/bin/env python3
"""Numbered search-link table for digitised newspaper portals.

You give search strings (surname forms from name_forms.py, a place, years, phrases) and the
regions you care about; it prints one numbered row per portal x query with a ready link and
how the portal can be reached (checked Dec 2026). Hand the table to the user: most portals
are JavaScript apps or sit behind bot walls, so the links are for a human browser.
`--fetch` additionally queries the metadata of Europeana's newspaper collection
(public demo key `api2demo`, or your own with --wskey) and prints hits.

Examples:
  newspaper_links.py -q '"Kowalskiego" Siedlce' -q 'Kowalsk* nekrolog' --years 1900-1939 --regions pl,at
  newspaper_links.py -q '"Narodowiec" Kowalski' --regions fr,us --portals gallica,retronews,chronam
  newspaper_links.py -q 'Kowalski Siedlce' --regions pl --fetch --years 1920-1939
  newspaper_links.py --list-portals

Standard library only. Never scrapes anything behind a bot wall.
"""
import argparse
import json
import sys
import urllib.parse
import urllib.request

# id, name, regions, reach, url template ({q} url-quoted query, {y1}, {y2}, {host} for dLibra)
# reach: ok = server answers 200 to curl (but most are JS apps - results render in a browser);
#        bot = 403/challenge to curl, browser works; dead = unreachable from the sandbox in Dec 2026 (verify)
DLIBRA = "{host}/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0"
PORTALS = [
    ("polona", "Polona (National Library of Poland)", "pl,east", "ok (JS app)",
     "https://polona.pl/search/?query={q}&filters=public:1"),
    ("fbc", "Federacja Bibliotek Cyfrowych (all Polish dLibra libraries)", "pl", "ok (JS app)",
     "https://fbc.pionier.net.pl/search#/results?q={q}"),
    ("jbc", "Jagiellonian Digital Library (Galician press, IKC)", "pl,east", "ok (JS app)",
     DLIBRA.replace("{host}", "https://jbc.bj.uj.edu.pl")),
    ("mbc-maz", "Mazowiecka Digital Library", "pl", "robots.txt closed (by hand)",
     DLIBRA.replace("{host}", "https://mbc.cyfrowemazowsze.pl")),
    ("sbc", "Silesian Digital Library", "pl,de", "ok (JS app)",
     DLIBRA.replace("{host}", "https://sbc.org.pl")),
    ("wbc", "Greater Poland Digital Library (Poznań)", "pl,de", "ok (JS app)",
     DLIBRA.replace("{host}", "https://www.wbc.poznan.pl")),
    ("pbc-gda", "Pomeranian Digital Library (Gdańsk)", "pl,de", "ok (JS app)",
     DLIBRA.replace("{host}", "https://pbc.gda.pl")),
    ("lbc", "Lublin Digital Library", "pl,east", "ok (JS app)",
     DLIBRA.replace("{host}", "https://bc.wbp.lublin.pl")),
    ("rcin", "RCIN (Polish research institutes)", "pl", "bot at times (Verifying Browser; browser)",
     DLIBRA.replace("{host}", "https://rcin.org.pl")),
    ("europeana", "Europeana newspapers", "pl,east,de,at,cz,fr,be,nl,balt", "ok (UI + open API)",
     "https://www.europeana.eu/en/search?query={q}&qf=collection%3Anewspaper"),
    ("anno", "ANNO (Austrian National Library; Galicia, Bukovina, Vienna)", "at,pl,east,cz",
     "ok (JS app)", "https://anno.onb.ac.at/anno-suche#searchMode=simple&query={q}&from=1"),
    ("ddb", "Deutsches Zeitungsportal (DDB)", "de,pl", "ok (page loads)",
     "https://www.deutsche-digitale-bibliothek.de/search/newspaper?query={q}"),
    ("compact-memory", "Compact Memory (Frankfurt; German-Jewish press)", "de,jewish", "ok",
     "https://sammlungen.ub.uni-frankfurt.de/cm/search/quick?query={q}"),
    ("kramerius", "Czech digital library (Kramerius, NK ČR)", "cz", "ok (JS app)",
     "https://www.digitalniknihovna.cz/search?q={q}"),
    ("epaveldas", "epaveldas.lt (Lithuania)", "balt,east", "ok (JS app)",
     "https://www.epaveldas.lt/search?query={q}"),
    ("periodika-lv", "periodika.lv (Latvia; open the search box)", "balt", "ok (JS app)",
     "https://periodika.lv/periodika2-viewer/?lang=en"),
    ("digar", "DIGAR / dea.digar.ee (Estonia)", "balt", "bot (403 to curl; browser)",
     "https://dea.digar.ee/?a=q&r=1&results=1&txq={q}&dafyq={y1}&datyq={y2}"),
    ("libraria", "Libraria.ua (Ukrainian periodicals; open the search box)", "east", "ok (JS app)",
     "https://libraria.ua/"),
    ("gallica", "Gallica (BnF; Polish emigrant press)", "fr,be", "bot (Cloudflare 403 to curl; browser)",
     "https://gallica.bnf.fr/services/engine/search/sru?operation=searchRetrieve&version=1.2"
     "&query=%28gallica%20all%20{q}%29"),
    ("retronews", "RetroNews (BnF press, partly paid)", "fr", "ok (JS app)",
     "https://www.retronews.fr/search#allTerms={q}&page=1"),
    ("chronam", "Chronicling America (Library of Congress)", "us", "bot (Cloudflare 403 to curl; browser)",
     "https://www.loc.gov/collections/chronicling-america/?q={q}&dates={y1}/{y2}"),
    ("idnc", "Illinois Digital Newspaper Collections", "us", "bot (403 to curl; browser)",
     "https://idnc.library.illinois.edu/?a=q&r=1&results=1&txq={q}"),
    ("canadiana", "Canadiana (reads only the first word of a box: search the surname)", "ca", "ok",
     "https://www.canadiana.ca/search/browsable?q0.0={q}&df={y1}&dt={y2}"),
    ("trove", "Trove (Australia)", "au", "ok (JS app)",
     "https://trove.nla.gov.au/search/category/newspapers?keyword={q}&dateFrom={y1}-01-01&dateTo={y2}-12-31"),
    ("paperspast", "Papers Past (New Zealand)", "au,nz", "bot (JS challenge to curl; browser)",
     "https://paperspast.natlib.govt.nz/newspapers?query={q}&start_date=01-01-{y1}&end_date=31-12-{y2}"),
    ("bna", "British Newspaper Archive (search free, pages paid)", "uk", "bot (403 to curl; browser)",
     "https://www.britishnewspaperarchive.co.uk/search/results/{y1}-{y2}?basicsearch={q}"),
    ("delpher", "Delpher (NL)", "nl,be", "robots.txt closed (by hand)",
     "https://www.delpher.nl/nl/kranten/results?query={q}&coll=ddd"),
    ("jpress", "Historical Jewish Press (National Library of Israel)", "jewish,pl,east", "bot (403 to curl; browser)",
     "https://www.nli.org.il/en/newspapers/"),
    ("hemeroteca", "Hemeroteca Digital Brasileira", "br,ar", "bot (403 to curl; browser)",
     "https://memoria.bn.gov.br/DocReader/DocReader.aspx"),
    ("newspapers-com", "Newspapers.com (paid; search result counts free)", "us,ca,uk", "paid; ok page",
     "https://www.newspapers.com/search/?query={q}&dr_year={y1}-{y2}"),
    # --- other countries (checked Dec 2026; portals with an adapter are in newspaper_search.py)
    ("digmichnews", "Digital Michigan Newspapers", "us,us-mi", "bot (Cloudflare; browser)",
     "https://digmichnews.cmich.edu/?a=q&txq={q}"),
    ("cdnc", "California Digital Newspaper Collection", "us,us-ca", "bot (Cloudflare; browser)",
     "https://cdnc.ucr.edu/?a=q&txq={q}"),
    ("chnc", "Colorado Historic Newspapers", "us,us-co", "bot (Cloudflare; browser)",
     "https://www.coloradohistoricnewspapers.org/?a=q&txq={q}"),
    ("vachronicle", "Virginia Chronicle", "us,us-va", "bot (403; browser)", "https://virginiachronicle.com/?a=q&txq={q}"),
    ("wadigital", "Washington Digital Newspapers", "us,us-wa", "bot (403; browser)",
     "https://washingtondigitalnewspapers.org/?a=q&txq={q}"),
    ("wyoming", "Wyoming Digital Newspapers", "us,us-wy", "bot (403; browser)", "https://wyomingnewspapers.org/?a=q&txq={q}"),
    ("nyshn", "NYS Historic Newspapers", "us,us-ny", "bot (Cloudflare; browser)", "https://nyshistoricnewspapers.org/"),
    ("oregonnews", "Historic Oregon Newspapers", "us,us-or", "bot check (browser)", "https://oregonnews.uoregon.edu/"),
    ("mnhub", "Minnesota Digital Newspaper Hub", "us,us-mn", "JS app (search not tested)", "https://newspapers.mnhs.org/"),
    ("panews", "Pennsylvania Newspaper Archive", "us,us-pa", "not reachable from here", "https://panewsarchive.psu.edu/"),
    ("ourontario", "OurOntario community newspapers", "ca", "bot (Cloudflare; browser)", "https://news.ourontario.ca/"),
    ("ubcbc", "UBC BC Historical Newspapers", "ca", "bot (blocked; browser)",
     "https://open.library.ubc.ca/collections/bcnewspapers"),
    ("peel", "Peel's Prairie Provinces", "ca", "ok (content on Internet Archive)", "https://library.ualberta.ca/peel"),
    ("e-periodica", "e-periodica (Swiss periodicals)", "ch", "browser only",
     "https://www.e-periodica.ch/search?q={q}"),
    ("letemps", "Le Temps historical archives (Geneva, Lausanne)", "ch", "browser only",
     "https://www.letempsarchives.ch/"),
    ("scriptorium", "Scriptorium (Vaud newspapers)", "ch", "browser (JS app)",
     "https://www.scriptorium.ch/"),
    ("irishnewsarchive", "Irish Newspaper Archives (paid)", "ie", "user only",
     "https://www.irishnewsarchive.com/"),
    ("se_tidningar", "Svenska dagstidningar (tidningar.kb.se, full collection)", "se", "browser",
     "https://tidningar.kb.se/search?q={q}"),
    ("internetculturale", "Emeroteca Digitale Italiana", "it", "browse; page answered",
     "https://www.internetculturale.it/it/913/emeroteca-digitale-italiana"),
    ("bncr-emeroteca", "BNC Roma, emeroteca", "it", "browse titles and years",
     "http://digitale.bnc.roma.sbn.it/tecadigitale/emeroteca/classic"),
    ("giornali-piemonte", "Giornali del Piemonte", "it", "user only (robots.txt closed)",
     "https://www.giornalidelpiemonte.it/"),
    ("bvm-madrid", "Biblioteca Virtual de Madrid", "es", "full-text GET answered (14 hits for Kowalski)",
     "https://bibliotecavirtualmadrid.comunidad.madrid/bvmadrid_publicacion/es/bib/results.do?busq_general={q}"
     "&general_ocr=on&ocr=true"),
    ("prensahistorica", "Biblioteca Virtual de Prensa Histórica", "es", "user only (403 to scripts)",
     "https://prensahistorica.mcu.es/"),
    ("bne-hemeroteca", "Hemeroteca Digital BNE", "es", "user only (403 to scripts)",
     "https://hemerotecadigital.bne.es/"),
    ("casacomum", "Casa Comum (Portugal)", "pt", "catalogue search of clippings, no full text",
     "https://casacomum.org/pesqArquivo.php?termo={q}"),
    ("bndigital-pt", "Biblioteca Nacional Digital (Portugal)", "pt", "user only (verification page)",
     "https://bndigital.bnportugal.gov.pt/"),
    ("anemi", "Anemi (University of Crete)", "gr", "mostly books; search paths closed to robots",
     "https://anemi.lib.uoc.gr/"),
    ("pleias-patras", "Pleias, University of Patras", "gr", "page answered; search not probed",
     "https://pleias.library.upatras.gr/"),
    ("parliament-gr", "Hellenic Parliament Library", "gr", "page answered; search not probed",
     "https://library.parliament.gr/"),
    ("kamunikat", "Kamunikat.org (Belarusian library)", "by", "ok", "https://kamunikat.org/search/?q={q}"),
    ("ino-hr", "Istarske novine online (browse by issue)", "hr", "ok", "https://ino.com.hr/digitalizirana-gradja/novine"),
    ("arcanum-ro", "Arcanum ADT (paid; Romanian, Hungarian)", "ro,hu,sk,hr,rs", "bot", "https://adt.arcanum.com/"),
    ("ahira", "AHIRA (Argentine magazines, issue titles)", "ar", "ok", "https://ahira.com.ar/?s={q}"),
    ("anaforas", "Anaforas (Uruguay press)", "uy", "bot (search 403)", "https://anaforas.fic.edu.uy/jspui/"),
    ("bnd_chile", "Biblioteca Nacional Digital de Chile", "cl", "bot (search page 403, also in browser)",
     "https://www.bibliotecanacionaldigital.gob.cl/"),
    ("cepol", "CEPOL / UFPR Polish press in Brazil (browse)", "br,diaspora", "ok (browse only)", "https://acervodigital.ufpr.br/xmlui/handle/1884/94466"),
    # --- end other countries
]


def build(a):
    y1, y2 = a.years.split("-") if a.years else ("1800", "1950")
    wanted = {r.strip() for r in a.regions.split(",")}
    only = {p.strip() for p in a.portals.split(",")} if a.portals else None
    rows = []
    for q in a.q:
        full = q
        if a.place:
            full = f"{q} {a.place}"
        for pid, name, regs, reach, tpl in PORTALS:
            if only is not None and pid not in only:
                continue
            if only is None and not (wanted & set(regs.split(","))):
                continue
            if "{q}" not in tpl:
                url = tpl
            else:
                quoted = urllib.parse.quote(full if pid != "gallica" else f'"{full}"')
                url = tpl.format(q=quoted, y1=y1, y2=y2)
            rows.append((pid, name, reach, full, url))
    return rows


def fetch_europeana(q, y1, y2, key, rows):
    qs = [("wskey", key), ("query", q), ("qf", "collection:newspaper"), ("rows", str(rows))]
    if y1 and y2:
        qs.append(("qf", f"YEAR:[{y1} TO {y2}]"))
    url = "https://api.europeana.eu/record/v2/search.json?" + urllib.parse.urlencode(qs)
    req = urllib.request.Request(url, headers={"User-Agent": "genealogy-newspaper-links/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-q", "--q", action="append", default=[], help="search string (repeatable); quotes allowed")
    ap.add_argument("--place", help="appended to every query (omit if you search names alone)")
    ap.add_argument("--years", help="e.g. 1900-1939 (used by portals that accept a date range)")
    ap.add_argument("--regions", default="pl",
                    help="comma list: pl,east,balt,by,de,at,cz,sk,hu,fr,be,nl,ch,se,uk,ie,it,es,pt,gr,hr,rs,ro,us,"
                         "us-mi (or another state),ca,br,ar,uy,cl,au,nz,jewish,diaspora (default pl)")
    ap.add_argument("--portals", help="comma list of portal ids, overrides --regions")
    ap.add_argument("--start-no", type=int, default=1, help="first row number (continue across rounds)")
    ap.add_argument("--markdown", action="store_true", help="markdown table instead of plain text")
    ap.add_argument("--fetch", action="store_true", help="also call the Europeana newspaper API and print hits")
    ap.add_argument("--wskey", default="api2demo", help="Europeana API key (default: public demo key, rate limited)")
    ap.add_argument("--rows", type=int, default=5, help="hits per query with --fetch")
    ap.add_argument("--list-portals", action="store_true")
    a = ap.parse_args()

    if a.list_portals:
        for pid, name, regs, reach, _ in PORTALS:
            print(f"{pid:15} {regs:28} {reach:38} {name}")
        return
    if not a.q:
        ap.error("give at least one -q (or --list-portals)")
    rows = build(a)
    if not rows:
        ap.error("no portal matches --regions/--portals; see --list-portals")
    n = a.start_no
    if a.markdown:
        print("| No | Portal | Query | Reach | Link |\n|---|---|---|---|---|")
    for pid, name, reach, q, url in rows:
        if a.markdown:
            print(f"| {n} | {name} | `{q}` | {reach} | {url} |")
        else:
            print(f"[{n}] {name}\n     query: {q}\n     reach: {reach}\n     {url}")
        n += 1
    print("\nSave each result page or screenshot named by its number; a missing file means zero hits "
          "(log it either way). Reach 'bot' = open in your own browser.")
    if a.fetch:
        y1, y2 = a.years.split("-") if a.years else (None, None)
        print("\n# Europeana newspaper API (open, metadata + indexed text of some titles)")
        for q in a.q:
            full = f"{q} {a.place}" if a.place else q
            try:
                d = fetch_europeana(full, y1, y2, a.wskey, a.rows)
            except Exception as e:  # noqa: BLE001
                print(f"  {full}: API error {e}")
                continue
            print(f"  query {full!r}: {d.get('totalResults', 0)} results")
            for it in d.get("items", []):
                t = (it.get("title") or ["?"])[0]
                prov = (it.get("dataProvider") or ["?"])[0]
                print(f"    - {t[:80]} | {prov} | {it.get('guid', '').split('?')[0]}")


if __name__ == "__main__":
    main()
