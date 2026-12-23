# Germany, Switzerland, Liechtenstein: where to search

Contents: Germany (history, search order, query tricks, traps, back to Poland), Switzerland, Liechtenstein,
blocked and user-only sites, not tested.

Checked December 2026. Ids refer to `../assets/sources/germany-swiss.json`; URLs, parameters and login rules are
there. Archion, Matricula and the eastern-territory archives are also covered in `sources-germany-central.md`.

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
6. Persecution: `de-arolsen`, `de-gedenkbuch` (user), `de-stolpersteine-hamburg`.
7. Migration: `de-bremen-passenger`, `de-oldenburg-emigrants`, `de-ancestry-hamburg-lists` (paid), `de-leobw`.
8. Scans, no name search: `de-nrw-civil-registers`, `de-hessen-registers`, `de-matricula`, `de-archion`,
   `de-standesamt1-berlin`, `de-berlin-standesamt-registers`, `de-bremen-maus` (name indexes; sign-in).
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
- Image viewer of `de-archion`; Berlin register volumes and name indexes; `de-leobw` emigrant search
  (form gave no result list).
- Submitted results of `de-volksbund`; advanced search of `de-gedenkbuch`.
- Kartenmeister (connection failed), Hamburg Staatsarchiv death registers, Saxon,
  Saxony-Anhalt, Thuringian, Brandenburg and Mecklenburg registers, familienanzeigen, Deutsche Digitale
  Bibliothek / Archivportal-D search, other cantonal archives, Swiss emigration databases,
  Lippe and Rhineland-Palatinate emigrant databases.
- `de-sggee`, `ch-federal-emigrants`, `li-earchiv` searches.
