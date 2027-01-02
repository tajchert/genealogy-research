# Germany, Switzerland, Liechtenstein

Contents: Germany (registration history · search this first · church books · civil records of the former East · finding aids ·
finding a small publication · place tools · military & WWII · fast queries · traps · back to a Polish village) · Switzerland · Liechtenstein · blocked
and user-only · not tested. Checked December 2026.

Ids refer to `assets/sources/germany-swiss.json`; URLs, parameters and login rules are there. Czech lands, Austria,
Slovakia, Hungary: `sources-habsburg.md`.

## Germany

### Registration history
- Civil registration (Standesamt): Prussia from 1 October 1874, the whole Empire from 1 January 1876. The left bank
  of the Rhine and some other French-ruled areas have earlier civil records (French period, from about 1798).
- Before that, church books: Protestant (German, Latin terms) and Catholic (Latin). Start dates differ by parish.
- Registers are local (Standesamt or parish), duplicates go to state archives. There is no national index.
- Protection periods: 110 years for births, 80 for marriages, 30 for deaths.
- Former eastern territories: registers are mostly in Polish state archives; some duplicates are in Berlin.

### Search this first
1. `de-meta-search`: one surname across CompGen databases; then the single-database entries below.
2. `de-online-ofb`: local family books, the richest hit when the village has one (parents, dates, links).
3. `de-des-all`, then a project search: `de-des-hannover-deaths`, `de-des-koeln-deaths`, `de-des-breslau-births`,
   `de-des-kiel-deaths`, `de-des-juwel`.
4. `de-greifx` for Pomerania, `de-allenstein-index` (user) for southern East Prussia.
5. Burial and war: `de-grabsteine`, `de-volksbund`, `de-blf-sterbebilder` (Bavaria), `de-denkmalprojekt`.
6. Persecution: `de-arolsen`, `de-gedenkbuch` (user), `de-mapping-the-lives` (browser), `de-stolpersteine-hamburg`.
   Jewish gravestones: Epidat, https://www.steinheim-institut.de/cgi-bin/epidat (bot check, user; checked Jan 2027).
7. Migration: `de-bremen-passenger`, `de-oldenburg-emigrants`, `de-ancestry-hamburg-lists` (paid), `de-leobw`.
8. Scans, no name search: `de-nrw-civil-registers`, `de-hessen-registers`, `de-matricula`, `de-archion`,
   `de-standesamt1-berlin`, `de-berlin-standesamt-registers`, `de-bremen-maus` (name indexes; sign-in).
   - Berlin: the year, office and number of an act come from `de-berlin-labsa-indexes` (scanned name indexes).
     Berlin address books: https://digital.zlb.de (user; bot check for scripts, checked Jan 2027).
   - NRW (Ruhr Poles): take the Standesamt from Meyers, find its collection (P 6/10 Herne etc.) on
     archive.nrw.de, open the year's volume; pages open in the DFG viewer. Deaths 1874-1938, marriages to
     1899, no births. The archive.nrw.de bot check passes by itself in a real browser.
   - Hessen: Arcinsys simple search "Sterbenebenregister <town>" with "Nur Objekte mit Digitalisaten".
     Births to 1910, marriages to 1940, deaths to 1965; no name search.
   - Matricula: `?place=` finds German and Austrian parishes; book pages take `?pg=N`. View images in
     the browser only.
9. Places: `de-meyers-places` (Standesamt and parishes of 1900s), `de-gov` (name changes, hierarchy).
10. Germans from the east: `de-odessa3`, `de-sggee`, `de-blackseagr`.
11. Weak leads only: `de-gedbas` (user trees), `de-familienanzeigen`.

Newspapers (`ddb_zeitungsportal`, `digipress`) and casualty lists (`compgen_verlustlisten`) are automated elsewhere.

### Church books

- **Archion** (archion.de, paid): 175,000+ Protestant church books; the Evangelisches Zentralarchiv Berlin
  collection holds ~6,000 books from East/West Prussia, Pomerania, Posen, Silesia and Brandenburg east of
  the Oder. Books listed "white" are metadata only. The user buys a pass and logs in.
- **Matricula** (data.matricula-online.eu, free): Catholic registers from many German and Austrian dioceses
  (Passau, Munich, Münster, Paderborn, Hildesheim…), a few Polish fonds.
- Catholic books of former eastern dioceses: mostly in Polish diocesan archives today (Wrocław, Opole,
  Olsztyn, Pelplin, Szczecin/Koszalin) — see `sources-poland-prussian.md`; some Ermland/Warmia and Silesian duplicates
  in German church archives (e.g. Bistumsarchiv Regensburg's Ostdeutsche Kirchenbücher collection).

### Civil records of the former eastern territories (Standesamt, from 1874)

- **Standesamt I in Berlin / Landesarchiv Berlin**: second copies from 1,400+ former German Standesämter in
  East/West Prussia, Pomerania, Upper/Lower Silesia (large gaps), plus 1940–46 registers from occupied
  Poland, Lithuania, Latvia, Estonia, Belarus and Ukraine. Registers past their closure periods are at the
  Landesarchiv Berlin (online or postal request, 1–16 weeks, fees); younger ones at Standesamt I. Check the
  holdings list first. Use it when the Polish archive copy is lost — the two copies were stored separately.
- First copies of the same Standesamt books are usually in Polish State Archives (szukajwarchiwach) or the
  local USC.

### Finding aids & machine access

- **Archivportal-D** (archivportal-d.de), part of the **Deutsche Digitale Bibliothek**: finding aids and
  digitised material from archives across Germany (church-book catalogues, microfilm lists, Wiedergutmachung
  files). The DDB has a **public REST API** documented with OpenAPI at
  `https://api.deutsche-digitale-bibliothek.de/2/q/openapi` (free API key) — search, metadata, digital objects.
- **CompGen / genealogy.net** (Verein für Computergenealogie): GenWiki (place and source guides), **WWI
  Verlustlisten** (German casualty lists, ~8.5M geolocated entries; Austro-Hungarian lists, indexed by
  2022: `at-des-verlustlisten`) via des.genealogy.net, **Online-OFB** (village family books), **GEDBAS** trees, address books.

- **Expellees**: Heimatortskartei by home village, `de-heimatortskartei` (read its 2026-28 limit on requests first). Pomerania, Kreis Belgard:
  `de-mypomerania`. Mennonites: `de-mennonite-prussia`.

### Finding a small publication (village history, citizens' book, family-journal article)

1. Article by surname: the AGoFF index (`de-agoff`). No hit is not a negative.
2. What a book contains: the German National Library's table of contents, `https://d-nb.info/<id>/04` (PDF).
3. Title search by script: `https://services.dnb.de/sru/zdb?version=1.1&operation=searchRetrieve&query=tit%3D<title>&recordSchema=oai_dc`
   (periodicals). Which libraries hold a periodical: `https://ld.zdb-services.de/data/<ZDB-ID>.plus-1.mrcx`. Use these, not the zdb-katalog.de pages (bot check).
4. Libraries: Martin-Opitz-Bibliothek in Herne for the former East. The DNB's online copy order delivers only within Germany;
   from abroad the user writes to them, or asks a library nearer home (`archive-requests.md`).

Checked Jan 2027 (1-3 answered scripts); DNB delivery rule read Dec 2026.

### Place tools

- **GOV – Geschichtliches Ortsverzeichnis** (gov.genealogy.net): historical gazetteer reaching far beyond
  Germany — names over time, political/church/court affiliation, coordinates. Linked Open Data, a webservice
  and Mini-GOV downloads → resolve a village to its parish and Standesamt by year programmatically.
- **Meyers Gazetteer** (meyersgaz.org): 200,000+ places of the German Empire (1912), incl. today's western
  and northern Poland, with Standesamt and parishes.
- Kartenmeister (connection failed when checked; East/West Prussia, Pomerania, Posen, Silesia place-name converter German ↔ Polish).
- Nazi-era renamings (1933–1938) replaced thousands of Slavic-sounding place names in Silesia and East Prussia
  (e.g. Kandrzin → Heydebreck O.S.). Records and gazetteers of 1936–45 use the new names;
  GOV lists name history with dates.

### Military & WWII

- **Arolsen Archives** (collections.arolsen-archives.org): Nazi-persecution records — camps, forced labour
  (War Time Card File 4.2M documents), displaced persons; ~28M documents online. No online hit ≠ no record:
  send a free inquiry for the full Central Name Index. Many Poles deported for forced labour.
- **Volksbund** war-grave search (volksbund.de): German soldiers of both world wars — relevant for Silesian,
  Pomeranian, Prussian and Volksliste men.
- **Bundesarchiv** (former WASt) for Wehrmacht service records (request).
- **Prussian regimental church books**, 18th c. to 1806: soldiers' marriages, baptisms, permissions to marry elsewhere, sometimes the Protestant
  civilians of a garrison town, also in New East Prussia 1795-1806. Find the regiment of the garrison, then its book in the inventory of the Geheimes Staatsarchiv (VIII. HA,
  Militärkirchenbücher; PDF on gsta.preussischer-kulturbesitz.de) or at EZA Berlin; some films are on FamilySearch. Look for gaps in the years
  first: a zero says little. (Dec 2026)

### Fast queries (tested)
- Meta search: `proxy?db=N&lastname=X&placename=Y` returns XML, no bot check. About 20 entries per database or
  book, `<more>true` when cut off. Narrow with `placename`; no wildcard.
- The same proxy reaches family books whose HTML pages refuse curl. Open the hit URL in a browser.
- DES all-projects: exact surname, no wildcard, no diacritic folding. Run both spellings.
- DES single project: `*` works and every form field must be sent, even empty. Surname may be empty, so a
  birthplace search is possible (Hannover `value07=Lodz`, Cologne `value07=Bromberg`).
- DES pages are 0-based, 50 rows, in the single projects too: compare the total and ask `--page 1`, 2 ...
- Arolsen and grave databases include people who may still be living (children of displaced persons): report only the
  deceased. A `de-arolsen` answer of exactly 1000 rows is cut off; add a year or a place,
  or continue with `--page 1000`, `2000` (page = first row number). It also returns maiden-name and similar-sounding
  matches.
- Meta-search sources keep feminine forms apart (Kowalska); folding of Polish letters differs by database, so run
  the spelling without diacritics.
- Arolsen: put surname, given name and birth year in one string. Use the recipe; the web URL did not apply a query.
- GOV `/api/` works with curl although its web pages are behind a bot check.
- Meyers: download the list once, then one place page per id.

### Traps
- Umlauts: try `Müller` and `Mueller`; Polish letters are dropped in German records (Wisniewski).
- Place names were Germanised, some twice (1871-1918 and the 1930s); resolve with `de-gov` before searching.
- A place filter matches any place in the entry (birth, death or residence), so read the details.
- Address books list heads of household only and prove residence, not kinship.
- Gedbas and family books are compilations: confirm against the register before using a label above `lead`.
- Online-OFB `Kowal` is its own surname, not a prefix of Kowalski.

### Back to a Polish village
- Civil death record (from 1874/76): age (as a rule the birth date only from 1938) and birthplace, often the spouse; parents when known.
  DES death indexes carry the birthplace column, the fastest route from a German town to a Polish one.
- Civil marriage record: birthplaces of both, parents' names and residence. Ask for this first when you know
  where the couple married (Ruhr, Berlin, Hamburg); for Westphalia use `de-nrw-civil-registers`.
- Arolsen cards: `PlaceBirth` and date of birth for forced labourers and prisoners.
- Passenger lists: last residence.
- Then: `de-gov` or `de-meyers-places` for the modern name, Standesamt and parish, and Polish sources (Szukaj w
  Archiwach, Geneteka, Poznan Project, BaSIA; see the Poland references).

## Switzerland

### Registration history
- Federal civil registration from 1 January 1876; several cantons kept civil or duplicate registers earlier.
- Before that, parish registers (Protestant or Catholic by canton) in cantonal archives; German, French,
  Italian, Latin.
- Citizenship is tied to a commune (Heimatort, lieu d'origine): records about a family follow that commune, not
  only the residence.
- Civil registers are held by the civil offices and are not openly online; access rules differ by canton.

### Search this first
1. `ch-familiennamenbuch`: which communes a surname belongs to, naturalisation year and earlier origin.
2. `ch-bern-parish-registers` and other cantonal archives for scans (user).
3. `ch-federal-emigrants` for overseas emigrants 1910-1953.
4. `ch-enewspaperarchives` for death notices (user).

### Tricks and traps
- The name book covers families holding citizenship, not every resident; a foreign family appears only after
  naturalisation. The origin in brackets, e.g. `(PL)`, is the lead back.
- Kowalski example rows: Aargau (Erlinsbach 1953, from PL), Fribourg (1876, from SU).
- Back to Poland: take commune and year, then ask that canton's archive for the naturalisation file, which can
  give birthplace and parents (general practice, not tested here). Federal archive files are the other route.
- Zürich, Schaffhausen, Appenzell Ausserrhoden and St. Gallen reportedly have church books online (search results
  only, not tested); also try FamilySearch.

## Liechtenstein
- Small; church books by parish, state papers in the Landesarchiv. Civil registry is the Zivilstandsamt.
  The start date of civil registration and online parish scans were not established.
- `li-earchiv` (site search box) and the Landesarchiv by e-mail (the user writes). Also check the Austrian and
  Swiss sources for border families.

## Blocked and user-only
- Cloudflare check, also in a browser: `ch-enewspaperarchives`, `de-blackseagr`.
- `de-volksbund`: bot check for scripts; the form loads in a browser.
- Bern catalogue host asks for a proof-of-work check.
- robots closed: `de-allenstein-index`, `de-adressbuecher`, `de-gedenkbuch` (all crawlers).
- `de-bremen-maus` databases ask for an HTTP sign-in; hand the user the link.
- `de-leobw` and `de-oldenburg-emigrants` robots name `ClaudeBot`; the latter is still allowed for single
  user-driven queries by the catalogue tool's `explicit` mode. Be sparing.
- Paid: `de-archion`, `de-ancestry-hamburg-lists`.

## Not tested
- Image viewer of `de-archion`; Berlin register volumes and the pages inside the name-index PDFs; `de-leobw` emigrant search
  (form gave no result list).
- Submitted results of `de-volksbund`; advanced search of `de-gedenkbuch`.
- Kartenmeister (connection failed), Hamburg Staatsarchiv death registers, Saxon,
  Saxony-Anhalt, Thuringian, Brandenburg and Mecklenburg registers, familienanzeigen, Deutsche Digitale
  Bibliothek / Archivportal-D search, other cantonal archives, Swiss emigration databases,
  Lippe and Rhineland-Palatinate emigrant databases.
- `de-sggee`, `ch-federal-emigrants`, `li-earchiv` searches.
