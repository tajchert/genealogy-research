# Where old photographs live, by region

Contents: 0. How to read the status column · 1. Poland (national, regional, museums, memory sites) ·
2. Kresy, Belarus, Lithuania, Latvia, Estonia, Ukraine · 3. Germany and former German East ·
4. Austria, Czech lands, Slovakia/Hungary · 5. Jewish lines · 6. Emigrant destinations ·
7. Aggregators and open APIs · 8. Things that are not on a website · 9. Dropped / unreachable

Status: **checked Dec 2026** with curl from a sandbox (user-agent "Mozilla/5.0 … link-check"), plus the
page body where a bare 200 could be a bot wall. Sites change: if a link fails twice, stop and hand the user
the link. "open" = plain HTML, fine for WebFetch; "JS" = single-page app, works only in a real browser;
"wall" = the host answers 200 or 403 to scripts but serves a bot-check page (Incapsula/Cloudflare) —
**browser or user only**, never loop on it.

## 0. Reading the status column

A bare `200` is not proof. `audiovis.nac.gov.pl` and `szukajwarchiwach.gov.pl` return `200` to curl with a
~840-byte Incapsula challenge instead of the page. Check the body, not the code (see `search-recipes.md` §1).

## 1. Poland

| Source | URL | Observed | Use for |
|---|---|---|---|
| NAC — Narodowe Archiwum Cyfrowe | https://audiovis.nac.gov.pl/ | wall (Incapsula) — browser/user | The biggest state photo archive: interwar press photos (e.g. IKC, Światowid), WWII, PRL; fonds are searchable by place and year. Reuse terms per item: read the site's regulamin. |
| szukajwarchiwach photo fonds | https://www.szukajwarchiwach.gov.pl/ | wall (Incapsula) — browser/user | Local state-archive photo collections ("zespół fotografii", "kolekcja fotografii"); signatures give the citation. |
| Polona | https://polona.pl/ | 200, JS app | Postcards, studio portraits, books with plates, regional albums. `filters=public:1` = public-domain only. Terms: https://polona.pl/info/regulamin |
| FBC — Federacja Bibliotek Cyfrowych | https://fbc.pionier.net.pl/ | 200, JS app | One search over ~all Polish digital libraries; use it first, then open the hit in its own library. The page may show a browser check: the user opens it, or `photo_search.py --portals fbc_dlibra` asks its open index. |
| Regional dLibra libraries | see §7 | 200 | Local press photos, album series, postcards, school and parish photo collections. |
| fotopolska.eu | https://fotopolska.eu/Siedlce | 200, plain HTML (WebFetch OK) | Place pages with old and modern views, photographer pages; users upload — **verify credits**. Page = `/<Place_with_underscores>`. |
| polska-org.pl (and dolny-slask.org.pl, which redirects there) | https://polska-org.pl/ | 403 to scripts — user only | Huge place-by-place gallery with many pre-1939 postcards; give the user a Google `site:` link (script does). Commons often copies from it with the credit line. |
| Muzeum Warszawy collections | https://kolekcje.muzeumwarszawy.pl/pl/ | 200 | Warsaw photographs, studio archives. |
| Fundacja Warszawa 1939 | https://www.warszawa1939.pl/ | 200 | Pre-war Warsaw by address. |
| Fundacja Ośrodka KARTA — archive | https://karta.org.pl/archiwum | 200 | Private family photos of the 20th century incl. Archiwum Wschodnie (Eastern Archive: Soviet deportations, Kresy). The old subdomains `fotografia.karta.org.pl` / `archiwum.karta.org.pl` redirect to a different site; `archiwumwschodnie.pl` gave no response on Dec 2026 — try via the KARTA site. |
| Muzeum Powstania Warszawskiego photo archive | https://www.1944.pl/ | 200 | 1944 Warsaw, insurgents' portraits, with searchable bios. |
| IPN | https://archiwum.ipn.gov.pl/ · https://inwentarz.ipn.gov.pl/ · https://katalog.bip.ipn.gov.pl/ | 200 | Occupation, Soviet and security-police photos; ID-card/arrest photos are in personal files (kwerenda, see `sources-20th-century.md` in the main skill). |
| Centralne Archiwum Wojskowe (CBW) | https://cbw.wp.mil.pl/ | wall (Incapsula) — user | Military photos; personal military files go through CAW kwerenda, not a photo search. |
| Geoportal (historical aerial photos) | https://mapy.geoportal.gov.pl/imap/Imgp_2.html | 200, JS | Archival orthophotos by year: find the farmstead/house before 1945 or 1970s. WMS capabilities also answer. |
| Zabytek.pl, NID | https://zabytek.pl/pl · https://nid.pl/ | 200 | Monument records with historic photos (churches, manors, synagogues). |
| Polska Niezwykła | https://polskaniezwykla.pl/ | 200 | Place pages, mostly modern; useful for "where is that church". |

Also: **local sources that are not online** — parish chronicles, school photo collections, OSP (volunteer
fire brigade) anniversary albums, the *Muzeum Regionalne* and *Towarzystwo Miłośników* of the town,
yearbooks of the local press (see the newspaper skill). A librarian's email costs less than ten searches.

## 2. Kresy, Belarus, Lithuania, Latvia, Estonia, Ukraine

| Source | URL | Observed | Use for |
|---|---|---|---|
| Polona + FBC | (above) | JS | Lwów, Wilno, Stanisławów, Tarnopol, Lublin-Brest photo albums and pre-1939 postcards. Search the **Polish interwar name** *and* the modern one. |
| KARTA / Archiwum Wschodnie | https://karta.org.pl/archiwum | 200 | Family photos from deportation and the Kresy. |
| Wikimedia Commons categories | https://commons.wikimedia.org/wiki/Category:Siedlce (pattern) | 200 | Category per place, also for Ukrainian/Belarusian/Lithuanian towns (try Polish, local and German names). |
| Lithuania — epaveldas | https://www.epaveldas.lt/search?q=Kaunas | 200, JS | Pre-war Lithuanian photos incl. Vilnius region; use the Lithuanian name. |
| Latvia — Digital Library | https://dom.lndb.lv/ · https://periodika.lv/ | 200 | Photos and illustrated press 1918–40. |
| Estonia — MUIS | https://www.muis.ee/en | 200 | Museum photo collections (Estonian/Baltic German). `fotis.ra.ee` did not respond. |
| Ukraine — libraria.ua | https://libraria.ua/ | 200 | Ukrainian digital library aggregator; Cyrillic place names. |
| Belarus — radzima.net | (no response from sandbox, Dec 2026) | flagged | Cited in the main skill for villages; try in the browser — photo galleries per village. |
| Radzima / Globus / city "old photo" groups | — | user only | Facebook / VK / OK.ru local-history groups: user only (no scraping). Ask the user to post the question; record the answer's author and date as the source. |

## 3. Germany and the former German East (Silesia, Pomerania, East Prussia, Posen)

Search under the **German** name: Breslau, Danzig, Stettin, Königsberg, Posen, Thorn, Oppeln, Kattowitz.

| Source | URL | Observed | Use for |
|---|---|---|---|
| Bildindex der Kunst und Architektur (Foto Marburg) | https://www.bildindex.de/ | 200, home only (no stable query URL verified) | Architecture and art photos 1850s–1930s of German and ex-German towns. |
| Deutsche Fotothek (SLUB) | https://www.deutschefotothek.de/cms/suche.xml?q=Breslau | robots.txt closed: user only (checked Dec 2026) | Aerial and street photos 1920s–40s, Silesia/Saxony; reuse terms per item. |
| Bundesarchiv Bild | https://www.bild.bundesarchiv.de/dba/de/ · https://invenio.bundesarchiv.de/ | 200 (invenio JS) | Press photos 1900–1945, wartime Poland incl. occupation scenes; many files were donated to Commons (CC BY-SA, credit "Bundesarchiv, Bild …"). |
| Deutsche Digitale Bibliothek | https://www.deutsche-digitale-bibliothek.de/searchresults/media?query=Breslau&isThumbnailFiltered=true | 200 | Aggregator of German archives and museums; filters by rights. |
| Bayerische Staatsbibliothek digital | https://www.digitale-sammlungen.de/en/search?query=Breslau | 200 | Postcards, ortsansichten. |
| Wikimedia Commons | `Category:<German name>` | 200 | Often the best start for ex-German towns (Bundesarchiv, Silesian postcards). |
| Polona / local Polish libraries | (above) | JS | Wrocław/Gdańsk/Szczecin libraries hold large pre-1945 postcard collections: https://bibliotekacyfrowa.pl/ (Wrocław) · https://pbc.gda.pl/ (Pomerania) · https://sbc.org.pl/ (Silesia). |

## 4. Austria, Czech lands, Slovakia, Hungary (Galicia = Austrian rule 1772–1918)

| Source | URL | Observed | Use for |
|---|---|---|---|
| ÖNB Bildarchiv Austria | https://www.bildarchivaustria.at/ (→ onb.wg.picturemaxx.com) | 200, JS | Portraits, Vienna and monarchy views; Galician towns appear under German names (Lemberg, Krakau, Tarnów, Przemyśl). |
| ANNO (ÖNB newspapers) | https://anno.onb.ac.at/ | 200 | Illustrated papers carry photos of events and obituaries; see the newspaper skill. |
| Wien Museum Online Collection | https://sammlung.wienmuseum.at/suche/?q=Wien | 200 | Vienna studio photographers and views. |
| Czech Digital Library | https://www.digitalniknihovna.cz/search?q=Brno · https://ndk.cz/ | 200, JS | Czech/Moravian/Silesian photos, postcards; Czech names. |
| Europeana | (§7) | 200 | Many Czech/Slovak/Hungarian museums feed it. |

## 5. Jewish lines

| Source | URL | Observed | Use for |
|---|---|---|---|
| USHMM Collections | https://collections.ushmm.org/search/?q=Siedlce | robots.txt closed: user only (checked Dec 2026) | Pre-war community and family photos donated by survivors; **also** the "photo archive" with names. Rights/credit on each record. |
| Yad Vashem photo archive | https://collections.yadvashem.org/en/photos | 200, JS — no query URL, type the place | Pre-war and Holocaust photos; Pages of Testimony photos are separate. |
| YIVO | https://www.yivo.org/ | 200 | Photo collections incl. Polish Jewish towns (search the collection guide). |
| Center for Jewish History | https://digital.cjh.org/ → search.cjh.org | 200, JS | Leo Baeck, YIVO, AJHS photo holdings. |
| Yizkor books (JewishGen) | https://www.jewishgen.org/yizkor/ | 200 | Town memorial books with portraits and street photos; transcribed ≠ photo quality — look for the scanned book (NYPL / archive.org). |
| Virtual Shtetl (POLIN) | https://sztetl.org.pl/ | 403 to scripts — user only | Photo galleries per town; users upload, check credits. |
| Żydowski Instytut Historyczny | https://www.jhi.pl/ | notice page ("temporary suspension of access to resources" on Dec 2026) | Retry later; ask by email. |
| Arolsen Archives | https://collections.arolsen-archives.org/en/search | 200, JS | Photos on camp/DP documents (ID photos), a different kind of source — see the main skill. |

## 6. Emigrant destinations

| Where | Source | URL | Observed |
|---|---|---|---|
| USA | NYPL Digital Collections (Ellis Island, Polish quarters) | https://digitalcollections.nypl.org/ | 200 with an Incapsula challenge body to scripts (open in a browser) |
| USA | Library of Congress Prints & Photographs | https://www.loc.gov/photos/?q=Warsaw | 403 to curl; browser fine |
| USA | NARA catalog | https://catalog.archives.gov/search?q=Warsaw%20photograph | 200, JS |
| USA | Statue of Liberty–Ellis Island passenger search (records, not photos) | https://www.statueofliberty.org/arrival-search/ | 200, JS |
| USA | Polish Genealogical Society of America | https://www.pgsa.org/ | 200 |
| USA | Chicago History Museum, Digital Commonwealth (MA) | https://www.chicagohistory.org/ · https://www.digitalcommonwealth.org/ | 200 |
| Canada | Pier 21 | https://www.pier21.ca/ | 200 |
| Canada | Library and Archives Canada image search | https://recherche-collection-search.bac-lac.gc.ca/ | 403 to curl; browser |
| France/Belgium | Gallica (mining towns, Polish associations) | https://gallica.bnf.fr/ | 403 to curl; browser fine |
| UK | Polish Institute and Sikorski Museum, IWM | https://www.iwm.org.uk/ | IWM 403 to curl (browser); PISM site gave no response |
| Australia | Trove pictures | https://trove.nla.gov.au/search/category/images?keyword=Polish | 200, JS (API needs a free key) |
| Brazil/Argentina | national and state archives hold immigration albums | no verified portal | ask the user's family/clubs ("Sociedade Polonesa", "Dom Polski"); use Google Images + the Commons category per colony |

Polish clubs, parishes and *Dom Polski* anniversary albums are the main photo sources abroad; the
archives above hold press and institutional views, not the family's neighbours.

## 7. Aggregators and open APIs (these work from scripts)

| Source | Query pattern | Observed |
|---|---|---|
| Europeana Search API | `https://api.europeana.eu/record/v2/search.json?wskey=api2demo&query=Siedlce&qf=TYPE:IMAGE&media=true&rows=5&profile=standard` — add `&qf=YEAR:[1900 TO 1939]` (URL-encode; in curl use `-g`). Fields: `title`, `dataProvider`, `rights`, `edmIsShownAt`, `edmPreview`, `year`. | 200; `api2demo` is a shared demo key, get your own at https://pro.europeana.eu/ (the pro site itself 403s to curl). |
| Wikimedia Commons API | `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=Siedlce&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url\|extmetadata&format=json` — `extmetadata` gives `LicenseShortName`, `Artist`, `Credit`, `DateTimeOriginal`. | 200 (send a descriptive User-Agent) |
| Commons category listing | `…/w/api.php?action=query&list=categorymembers&cmtitle=Category:Siedlce&cmtype=file&cmlimit=50&format=json` | same API |
| dLibra OAI-PMH (any dLibra library) | `https://jbc.bj.uj.edu.pl/dlibra/oai-pmh-repository.xml?verb=Identify` (also `ListSets`, `ListRecords&metadataPrefix=oai_dc`) | 200 XML. For harvesting one library, not for ad-hoc search. |
| dLibra search page | `https://<host>/dlibra/results?q=<query>&action=SimpleSearchAction&type=-6&p=0` for jbc.bj.uj.edu.pl, sbc.org.pl, bc.wbp.lublin.pl, pbc.gda.pl, www.wbc.poznan.pl, bibliotekacyfrowa.pl | 200 to curl; the result list loads by JS, read it in a browser. Mazowiecka (mbc.cyfrowemazowsze.pl) closes its robots.txt: link only |
| Internet Archive | `https://archive.org/advancedsearch.php?q=Siedlce+photographs&fl[]=identifier&rows=5&output=json` | 200; photo albums and yizkor books |
| Wikidata | `https://www.wikidata.org/w/api.php?action=wbsearchentities&search=Siedlce&language=pl&format=json` | 200; alternative place names in many languages — use for the `--alt` list |

Not open: Polona (no public API found: `api/entities` 404, `search-service` 400 for GET), NAC, DDB (needs a
key), LoC (403), DPLA (403, key), Trove (free key, user registers it).

## 8. Things that are not on a website

Family albums of cousins, parish and school chronicles, OSP and sports-club albums, regional museums,
commemorative books of schools and regiments, "Księga pamiątkowa" of a village. Suggest asking: the
parish office, the gmina library, the local *Towarzystwo Miłośników …*, the oldest school, the OSP unit.
Record the request in `todo` with name and date.

## 9. Dropped or unreachable on the check date

`stareobrazy.pl`, `polskiepocztowki.pl`, `polska1939.pl`, `kartapolonii.pl`, `archiwumwschodnie.pl`,
`fotis.ra.ee`, `radzima.net`, `emigracja.gdynia.pl` — no response from the sandbox (may work for the user;
not recommended on that basis). `pocztowki.info` answers with a near-empty page. TinEye and Mapire answer 403
to scripts (fine in a browser). `kpbc.umk.pl`, `fototeka.fn.org.pl`, `elib.shpl.ru`, `nlr.ru`, `prlib.ru`,
Yandex and polishmuseumofamerica.org timed out from the sandbox: treat as unverified.
