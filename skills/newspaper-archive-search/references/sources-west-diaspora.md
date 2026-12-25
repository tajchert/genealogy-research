# Newspaper sources: Austria, Czech lands, Germany, emigrant destinations, paid sites

Contents: 1. Austria and Czech lands · 2. Germany (incl. former German East) · 3. France and Belgium ·
4. United States and Canada · 5. UK, Australia, New Zealand · 6. Netherlands, Brazil, Argentina · 7. Paid aggregators

Status: portals checked Dec 2026 (how each is reached: `portals-routing.md`). Title-level coverage comes from
the portals' own descriptions and was not verified title by title.

## 1. Austria and Czech lands

- **ANNO** (https://anno.onb.ac.at/): Austrian press 1700s-1950 incl. Galicia, Bukovina, Bohemia and Moravia in
  German; the Vienna dailies reported provincial deaths, promotions, military and court news. Free; full-text
  search works on most papers (Fraktur issues are noisier). Browse by date without searching:
  `https://anno.onb.ac.at/cgi-content/anno?aid=<title-code>` (200).
- **Czech Kramerius network**: https://www.digitalniknihovna.cz/ (federated), https://ndk.cz/, regional
  libraries (e.g. `kramerius.mzk.cz`, 200). Czech and German-language local papers; full text search; the Solr
  API (tested, see `portals-routing.md`) lets you query by script. Many 20th-century items show "reading room
  only": say so, and cite the title so the user can request it.
- Slovakia: `dikda` (Slovak National Library; see `sources-world-press.md`). Hungary: use Europeana newspapers
  (`qf=collection:newspaper`) and ANNO for the Habsburg-era press.

## 2. Germany, including the former German East

- **Deutsches Zeitungsportal (DDB)**: https://www.deutsche-digitale-bibliothek.de/newspaper : 1700s-1950 German
  press, full text, free; includes Silesian, Pomeranian, East Prussian and Posen papers where digitised. ZEFYS
  (Berlin State Library) is being merged into it.
- Regional DLs for the German East are mostly *Polish* libraries today: Silesian DL (sbc.org.pl), Pomeranian DL
  (pbc.gda.pl), Szczecin and Zielona Góra DLs, Greater Poland DL. Search them in German (Fraktur OCR).
- **Compact Memory** (https://sammlungen.ub.uni-frankfurt.de/cm) for German-Jewish papers; **DigiZeitschriften**
  (https://www.digizeitschriften.de/) for scholarly and church periodicals; `sachsen.digital`, `digital.staatsbibliothek-berlin.de` (both 200) for Saxon and Berlin holdings.
- Verlustlisten (WWI casualty lists): `newspaper_search.py --portals compgen_verlustlisten` (`automation-de-at.md`).
- Church gazettes and *Amtsblatt* notices (name changes, land consolidation, lost documents) are a good
  second hit-source for German-line villagers.

## 3. France and Belgium (Polish emigrant press)

- **Gallica** (https://gallica.bnf.fr/): French papers incl. local ones from mining and farming regions where
  Poles settled (Nord/Pas-de-Calais, Lorraine, Normandy, Loire). Cloudflare blocks scripts: user or browser.
- **BnF "France-Pologne" portal**: https://heritage.bnf.fr/france-pologne (301 to the language version): lists
  Polish-language titles published in France and where scans are.
- Polish emigrant dailies and weeklies (*Narodowiec*, Lens/Herne 1920s-80s; *Wiarus Polski*, Ruhr and Lille
  editions; parish bulletins): digitised issues sit with the Polish Library in Paris,
  Polish digital libraries (e.g. `pbc.uw.edu.pl` has Narodowiec issues) and Gallica; search by title in Polona/FBC
  as well. Check holdings per year before claiming a gap.
- **RetroNews** (https://www.retronews.fr/): BnF press, mostly paid; free search shows hit counts and snippets.
- **Belgicapress** (https://www.belgicapress.be/): Belgian press to 1950; timed out from the sandbox, treat
  as unverified. Polish miners in Limburg and Wallonia: also Delpher for Dutch-language Limburg papers.
- Main skill `sources-france.md` covers civil records, naturalisation, etc.; newspapers add "who attended the
  funeral", "naturalisation lists" (Journal officiel) and mine accident victim lists.

## 4. United States and Canada

- **Chronicling America (LoC)**: free 1770-1963. Polish-language Chicago titles included: Dziennik Chicagoski,
  Dziennik narodowy, Telegraf, Zgoda (+ men's/women's editions), Głos Polek (list from the Illinois Newspaper
  Project). Each title page states the digitised years; publication span ≠ digitised span.
  Browser/user: https://www.loc.gov/collections/chronicling-america/
- **Illinois Digital Newspaper Collections** (https://idnc.library.illinois.edu/, Veridian): Illinois local papers.
- **Dziennik Związkowy** (Chicago): CRL scans 1908-17 for member libraries; later years in microfilm
  (a Polish-American press microfilm guide is on conservancy.umn.edu).
- **Fulton History** (https://fultonhistory.com/): New York State papers with Polish-American content; clumsy
  search, user only.
- **Google News Archive** (https://news.google.com/newspapers) has a few US/Canadian papers.
- **Canadiana** (https://www.canadiana.ca/): Canadian press and Polish-Canadian parish periodicals where scanned.
- Ellis Island, naturalisation and Social Security records belong to the main skill (`sources-20th-century.md`);
  newspapers add arrival notices, wedding and funeral announcements, lodge and parish news.
- **State newspaper sites**: `--country us-ne` and so on; connected and walled states, and a table of Polish-American
  papers with where each is digitised, are in `sources-world-press.md`.
- Polish-American local papers (Pennsylvania, Wisconsin, Michigan, New England) are often only on paid sites
  or on the state library's own portal: ask the user for state and town, then search "<state> digital
  newspaper program".

## 5. UK, Australia, New Zealand

- **Trove** (https://trove.nla.gov.au/): free; OCR text is user-corrected; Polish settlers 1945+ and earlier
  Polish-Jewish arrivals. API v3 needs a free key (user registers: https://trove.nla.gov.au/about/create-something/using-api ).
- **Papers Past** (https://paperspast.natlib.govt.nz/): NZ press; by script through `nz_digitalnz` (to 1945); Polish children's transport 1944.
- **British Newspaper Archive** (https://www.britishnewspaperarchive.co.uk/): search is free (hit
  snippets), page images paid; Polish Resettlement Corps, Polish forces' notices.
  Findmypast sells the same content.
- Polish exile press in the UK (*Dziennik Polski i Dziennik Żołnierza* etc.): holdings by title are not
  verified; search Polona and the Polish Library POSK (London).

## 6. Netherlands, Brazil, Argentina

- **Delpher** (https://www.delpher.nl/): Dutch/Belgian-Limburg papers 1618-1995 free; Dutch OCR is decent.
- **Hemeroteca Digital Brasileira** (https://memoria.bn.gov.br/DocReader/DocReader.aspx): Brazilian press; Polish
  colonies in Paraná (Curitiba) have local Polish papers mainly in libraries and Polish digital libraries;
  search by title in Polona/FBC. The old search page moved: `br_hemeroteca` prints the working link per title and decade.
  Argentina: no full-text portal found (Dec 2026); ask the user for the paper's name and search
  Polona/FBC, then write to the Biblioteca Nacional Mariano Moreno hemeroteca.

## 7. Paid aggregators (user-only)

| Site | What it offers | Tip |
|---|---|---|
| Newspapers.com | US/UK/Canada; clippings are public | Search result counts and OCR snippets are free; ask the user to clip and paste |
| GenealogyBank | US papers incl. foreign-language | Free search shows the hit lines |
| MyHeritage newspapers | OCR'd European papers incl. France "Names & Stories" | Match listing free; see main skill `sources-france.md` |
| Findmypast / BNA | UK | Same content, different front-end |
| Ancestry | US newspapers | Same |

State plainly: "paid, user only, I can't open it". Offer the free alternative first (Chronicling America, Trove,
Delpher, Gallica, ANNO).
