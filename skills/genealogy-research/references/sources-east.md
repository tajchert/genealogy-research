# Sources east of today's Poland

Contents: how to use · Ukraine · Belarus · Lithuania · Latvia · Estonia · Moldova · Russia / former USSR ·
Georgia, Armenia, Kazakhstan · 20th-century repression & war databases · Jewish lines · back to the Polish village · not
tested. Checked December 2026. Read "How to use" and your country only.

Ids in `code` are entries of `assets/sources/east.json` (queries, parameters, status); run them with
`scripts/record_sources.py` (`--region east`, `--show <id>`). "History" lines are general background, not re-verified.

## How to use
- Start with the ids that answer to a script, then hand the user links for the rest.
- A hit in a user-built or memorial database is a lead. Confirm it in a register before raising confidence.
- Spell the surname per database: Ukrainian or Russian Cyrillic, Lithuanian and Latvian endings, female forms.
- Geneteka is never queried by script; follow the robots policy in the main skill.
- gwar, epaveldas press and other newspaper or photo portals are automated in the sister skills.
- Archive file titles name people, villages and offices. Search the surname alone first, then add the given name and
  patronymic; then the village, estate, parish, school or office that would have kept a file on the family. Use the
  archive's language and inflected forms (search a stem).

## Ukraine (East Galicia, Volhynia, Podolia, Kyiv gov.)

History: Galicia (Austrian) kept Greek and Roman Catholic and Jewish books in Latin, Ukrainian or German;
Russian lands kept Orthodox, Catholic and rabbinate books in Russian (Catholic ones in Polish early on).
Soviet ZAHS civil registry from about 1919-1920; in the interwar Polish east, parish books continued.
Search first: `ua-pra`, `ua-wikisource`, `ua-commons-files`, `ua-reabit`, `ru-openlist`, `ua-familysearch`.
- File titles across archives: `ua-duck-inspector` (links to scans), then the reading rooms `ua-tsdial-archium`
  (Lviv) and `ua-cdiak-archium` (Kyiv); the Lviv oblast archive's is e.archivelviv.gov.ua. Cyrillic only.
- Estate inventories by village, also those bound inside other files: inventarium.org.ua (browser; checked Jan 2027).
- Lwow burials: `ua-lychakiv-register` (one page per initial).
- Volhynia, Roman Catholics: `ua-wolyn-metryki` (acts with parents, parishioner lists, voters of 1928 and 1938 with occupation).
- Rivne, Ivano-Frankivsk and central Ukraine: `ua-genealogia-comua` (surname counts over 197 archive lists; Cyrillic). Soldiers 1917-24: `ua-geroika`.

- **AGAD** (Warsaw, agad.gov.pl): Roman Catholic, Greek Catholic, Armenian and Jewish books from the
  interwar Lwów, Tarnopol, Stanisławów and Wołyń voivodeships; own search tools for Łuck diocese parishes
  and Galician Jewish communities; scans mostly on szukajwarchiwach. Free PDF genealogist's guide.
  Its **inventories are fetchable as XML** (`agad.gov.pl/inwentarze/KLwo301new.xml` and siblings) — use
  them to see which books exist for a parish before searching scans.
- **Ukrainian state archives**: every regional and central archive now has an "E-archive" section with its
  own scans (metrical books, Rumyantsev census, confession lists); **TsDIAK** (Kyiv) has an online index of
  birth records. The TsDIAK main site (`ua-cdiak`) returned 403 (checked Dec 2026), but many archives run an
  **Archium** reading room whose file-title search answers a script (checked Jan 2027): the ids above, and other
  hosts listed under `ua-tsdial-archium` tricks and on searcharchives.net.ua/archives/. Each is searched separately.
- **TsDIAL** (Lviv) holds Greek Catholic and Roman Catholic consistory copies — its catalogue PDFs
  (fond 618 op. 2 Roman Catholic, fond 201 Greek Catholic) are for the user or a browser (403 to a script, checked Dec 2026; the reading room
  `ua-tsdial-archium` does answer); DATO (Ternopil) Greek Catholic books are probably fond 487.
- **Alex Krakovsky's uploads**: millions of archive scans since 2017 on Wikimedia projects (uk.wikisource
  "Архів:" pages / Commons). The MediaWiki API answers an honest User-Agent
  (`record_sources.py`: ua-wikisource, ua-commons-files); where it is refused, use the browser.
- **FamilySearch**: Lviv metrical books 1786–1937 (from the State Archives of Lviv Oblast), Poltava 1741–1937,
  Cherkasy 1734–1930 (5M+ records indexed), Odesa 1780–1898, Mykolaiv 1790–1917, Zhytomyr and more.
- **Geneteka Ukraina** section (w=21uk) and **Gesher Galicia**.
- Reading: Greek Catholic books in Latin or Ukrainian; Russian-Empire parts (Volhynia, Podolia, Kyiv) in
  Russian; Roman Catholic books there in Polish, later Russian.

- `ua-pra` takes Cyrillic only. Person pages name the source register, village and year.
- Wikisource: search namespace 116 for "метричні книги <town>" plus the church; case pages often link to
  FamilySearch or Commons images. Read fond/opys/case from the page title "Архів:<archive>/<fond>/<opys>/<case>".
- Commons: `list=search` answered "too busy" repeatedly; use `list=allpages` with a prefix "ДАЖО 1-77-".
- Archive codes: ЦДІАК Kyiv, ЦДІАЛ Lviv, ДАЖО Zhytomyr, ДАХмО Khmelnytskyi, ДАВО Vinnytsia, ДАТО Ternopil.
- `ua-reabit` rows are often duplicated; deduplicate by name, year and birthplace.

## Belarus (Grodno, Vilnius, Minsk, Vitebsk, Mogilev gov.)

History: Orthodox majority, Catholic and Jewish registers in Russian or Polish until Soviet ZAHS; western
lands under Poland 1921-1939 kept parish books. Many registers were lost in the wars.
Search first: `by-partizany`, `ru-openlist`, `by-radzima` (parish lookup), `by-archives`, then FamilySearch's
Belarus collections through the user.
- Names from archive files: `by-skarb` (script), `by-prodki` (user). Repression cards in Belarusian: `by-represii`.
- File titles (BY, LT, PL, UA): `by-fondvopis` (user). jankaby.com holds volunteer readings of parish books and
  revisions; five hits show without an account (user; checked Jan 2027).
- Which NIAB fond and inventory holds a parish's registers: metrics.tilda.ws/belarus (also /ukraine, /russia_am,
  /russia_nya; browser; checked Jan 2027).

- **National Historical Archives of Belarus (NIAB)** in Minsk and Grodno hold the metrical books (Orthodox
  ~70% of the population, Catholics and Jews ~15–20% each, a few Lutherans), plus parish and deanery summary
  copies. archives.gov.by publishes **unified indexes (Excel) of Catholic and Orthodox registers in Grodno** —
  use them to see which years survive. Records mostly via paid requests.
- **FamilySearch**: "Belarus, Grodno, Church Books, 1649–1915" and catalogue films for Catholic and
  Greek Catholic parishes (Russian/Polish text).
- **Radzima.net**: 77,000+ settlements and 3,000 parishes — which Catholic/Orthodox parish a village
  belonged to and how its administration changed; premium (~$15/yr) adds archive fond/inventory/file numbers
  and direct links to scans.
- **Geneteka Białoruś** (w=22br).
- Belarus–Poland border area (Białystok, Grodno) — check both Polish (AP Białystok) and Grodno archives.
- `by-radzima`: village to parish (Polish spelling, prefix). `by-pomnim`: modern-era graves, Cyrillic surname.
- `by-partizany`: Russian surname; the detail page gives birth year and birthplace.
- `by-archives` returned HTTP 500; ask the user to retry before treating the indexes as gone.
- NIAB holdings need a written request; quote the parish, years and confession.

## Lithuania (Vilnius/Kaunas gov., Samogitia)

History: church registers (Catholic in Latin, Polish until the 1840s-1860s then Russian; Orthodox in Russian);
Jews by rabbinate from the 1850s; civil registry offices from 1940 (Vilnius region under Poland 1920-1939
kept parish registers).
Search first: `lt-epaveldas`, `lt-cemety`, `lt-eais` (browser, user), `lt-genocid`, `lt-kgb-names`, `jew-litvaksig`.
- Names in parish books: `lt-metrikai` (user). Volunteer photographs of registers, by parish: genmetrika.eu
  (browser; checked Jan 2027).

- **Lithuanian State Historical Archives (LVIA)**: all its Roman Catholic register copies are in the **EAIS**
  digital reading room (eais.archyvai.lt) since 2021; same material on **epaveldas.lt** (no commercial use).
- **LVIA × FamilySearch**: a multi-year project scanning ~23M pages of Grand Duchy of Lithuania court records,
  parish registers and genealogies (all 1,576 inventories), published free on FamilySearch as done — includes
  much Belarusian material.
- **Geneteka Litwa** (w=23lt); Radzima.net for parish lookup.
- Search EAIS by the parish name in Lithuanian (genitive), e.g. "Vilniaus".
- `lt-epaveldas` is an open JSON search: LVIA parish books with years, no login; use the genitive parish name.
- Rossa (Vilnius): `lt-rossa-polonika` (browse) and `lt-cemety`; the other Rossa databases were down.
- `lt-cemety`: try Kowalski, Kovalski, Kovalskis and the female forms; counts differ widely between them.
- Registers are found by parish, not by name: fix the parish first (`by-radzima` also covers these lands).
- Trap: the archive's own sites sit behind Cloudflare; a script failure says nothing about the holdings.

## Latvia (Courland, Livonia, Latgale/Inflanty)

History: Lutheran books in German (Courland, Livonia), Catholic in Latin or Polish mainly in Latgale,
Orthodox and Old Believers in Russian; civil registration from 1921.
Search first: `lv-cemety`, `lv-names-jews`, `lv-raduraksti` (login, user), `lv-jewishgen-vital`.
- Livonia and Courland names with scan links: `lv-ciltskoki`. Deported in June 1941: `lv-deportees-1941`.

- **Raduraksti** (raduraksti.arhivi.lv, Latvian State Historical Archives): church books of all
  denominations (incl. Jewish), soul revisions, Riga house books, 1897 census. Free login. Browsable by
  place and year only — not name-indexed.
- Latgale (Polish Inflanty) Catholic books are often in Latin/Polish — relevant for Polish gentry lines.
- `lv-cemety` and `lt-cemety` have no paging: the first 100 rows only, so narrow by year (`--year` works for lt-cemety).
- `lv-cemety` ignores diacritics, so one query covers Kalniņš and Kalnins; add -s/-is/-a/-e endings yourself.
- `lv-names-jews`: the free query is broad; read each row before counting it as the person.
- No open name index of Latgale parish registers was found. Latgale Poles: go through Raduraksti by parish.
- `lv-raduraksti` search and collection lists need no login; only the images do.

## Estonia

History: Lutheran and Orthodox church books (German, Russian, Estonian); civil registration from July 1926.
Search first: `ee-memoriaal`, `ee-kalmistud`, `ee-saaga`, `ee-ais`. Students of Dorpat: `ee-tartu-album`.

- **Saaga** (ra.ee/dgs): practically all church records held by the National Archives of Estonia (Lutheran,
  Orthodox, others), soul revisions 1782–1858, parish member lists (name index for Lutheran member lists).
  Free. Civil registration from 1 July 1926.
- `ee-saaga`: parish tree is public (follow its hashed links); images need login. `ee-ais` is robots-closed.
- `ee-memoriaal` is JSON: match on surname, forename or birthplace; `sünnikoht` = Poola lists the Polish-born.
- `ee-kalmistud`: `--fetch` handles the token and cookie session; 20 rows per `--page`.

## Moldova
History: Bessarabian church books in Romanian (Cyrillic), Russian; Jewish rabbinate books in Russian.
Search first: `md-familysearch`, `md-arhiva`, `jew-jewishgen`.

## Russia / former USSR

History: parish registers until 1917-1921, then ZAGS offices; ZAGS records under 100 years are closed to
all but relatives. Catholic consistory copies went to the Mogilev archdiocese archive in St Petersburg.
Search first: `ru-openlist`, `ua-reabit`, `ru-obd`, `ru-pamyat-naroda`, `ru-cgamos`.

- Russian state archives are largely unreachable for remote research; FamilySearch has some Catholic
  consistory copies (Mogilev Archdiocese — whole Russian Empire's Catholics outside Congress Poland).
- **Moscow Catholic parishes** (SS Peter & Paul, St Louis): Central State Archive of Moscow (ЦГА Москвы)
  fond 609 (op. 2: registers, pre-marriage inquiry books, marriage documents); many files are full-text
  searchable in Yandex Archive (browser), inventories mirrored on nashipredki.com (CAPTCHA, user only; checked Dec 2026). Polish officers,
  railwaymen and workers in Moscow married there — baptism margin notes often point here. Glavarkhiv
  Moscow's portal "Моя семья" has about 100 Moscow Catholic and Lutheran registers online; it may not open
  from Poland.
- **Imperial army to 1917** (officer lists, WWI losses, service files): `sources-russia-military.md`.
- **Pamyat Naroda** (pamyat-naroda.ru) and **OBD Memorial** (obd-memorial.ru): Red Army losses, awards, POW
  cards — for men from Kresy mobilised 1939–45. May be slow or blocked from the EU.
- `ru-openlist`: MediaWiki text search is off; use `list=prefixsearch` with "Фамилия Имя", then read the
  wikitext (дата рождения, место рождения). Polish-born people are often listed with a Polish town.
- `ru-pamyat-naroda`, `ru-obd`: hand over to the user; do not try to get past the security page.
- familio.org and forum.vgd.ru answer but were not searched; web-search them by village name.
- Regional archives often search file titles too, e.g. Altai (settlers from the west):
  archiv.ab.ru/fond_info/catalog/search_org/, mode "по словам из заголовков дел" (a script got 6 records for
  Ковальский; checked Jan 2027).
- Foreigners in imperial service, mostly Germans: Erik-Amburger-Datenbank (amburger.ios-regensburg.de, search by
  name, place or profession; checked Jan 2027).
- The Memorial victims database (`ru-memorial`) is not usable: its hosts did not resolve, and news reports say it
  went offline after an April 2026 court ruling. Use `ru-openlist` and national databases instead.

## Georgia, Armenia, Kazakhstan
No open online name database was found. Georgia's National Archives site returned 403. For Poles deported
to Kazakhstan in 1936 and 1940-41 use `ru-openlist`, Indeks Represjonowanych (repression databases below),
`kz-ememory` (user) and Arolsen; FamilySearch may hold some church books (not checked).

## 20th-century repression & war databases (Kresy and beyond)

- **Indeks Represjonowanych** (IPN; indeksrepresjonowanych.pl; query: `pl-indeks-represjonowanych` in the catalogue): Polish citizens repressed by Soviet
  authorities 1939–1956 — ~1.2M records in the working base, 300k+ verified biographies online. Key for
  families deported to Siberia/Kazakhstan in 1940–41.
- Indeks Represjonowanych detail pages give archive codes; decode them for the user and for letters:
  `KMi-<n>` = card in the rehabilitation card index of the KGB archive, Minsk; `TBr-<n>-S` = personal file in
  the KGB Brest oblast archive (similarly `TGr` Grodno, `TPi` Pinsk — check the page legend);
  `ZUB-<vol>-<page>-<pos>` = NKVD register of archival-investigative cases for Western Ukraine and Belarus,
  copy at IPN `BU 2957/1, t.<vol>`. Belarusian (and Russian) archives are practically closed to Polish
  requests: route inquiries through the Polish Red Cross (PCK) Information and Search Bureau. A release in
  Sept 1941 points to the amnesty and possibly the Anders Army (CAW; Polish Institute and Sikorski Museum).
- **straty.pl** (IPN): ~3.5M biographies of Polish citizens repressed or killed under German occupation.
- **zbrodniawolynska.pl** (IPN): victims of the 1943–45 Volhynia massacres.
- **Arolsen Archives** (see sources-germany.md): forced labourers, camps, displaced persons.
- **Kresy-Siberia** virtual museum and the Polish Institute and Sikorski Museum (Anders Army) for deportee
  and soldier biographies.

## Jewish lines

- JRI-Poland, Gesher Galicia, JewishGen (all regions), Geneteka, AGAD's search for Galician Jewish
  communities, szukajwarchiwach "akta stanu cywilnego wyznania mojżeszowego", Raduraksti and Saaga for the
  Baltics.
- Jewish records are organised by civil registration district (okręg metrykalny), not by synagogue —
  see Michalewicz, *Żydowskie okręgi metrykalne* (1995).
- Find the district first with `jew-jewishgen-communities` (old and new names, jurisdictions c.1900 and 1930).
- Which records survive, and where: `jew-rtr` (user), `jew-zeydele` (user); East Galician books in AGAD:
  `jew-agad-300`; community archives: `jew-cahjp` (user).
- Memorial (yizkor) books: `jew-yizkor-db` says which exist for a town, `jew-yizkor-books` has scans. English
  translations, including Pinkas HaKehillot chapters: jewishgen.org/yizkor/Translations/. Town pages with local
  lists: kehilalinks.jewishgen.org. (Both checked Jan 2027.)
- Rabbis and rabbinic families of Galicia: `jew-meorei-galicia`.
- Emigrants and their hometown societies (landsmanshaftn): `jew-yivo`, `jew-jdc` (both user); the other Center
  for Jewish History collections are at archives.cjh.org (browser; bot check to scripts, checked Jan 2027).
- Hungary: the Jewish Museum and Archives in Budapest (milev.hu) takes family research inquiries (checked
  Jan 2027).
Order: `jew-jewishgen-communities` -> `jew-jri` / `jew-gesher-galicia` / `jew-litvaksig` / `jew-jewishgen`
(user) -> `jew-yadvashem-names`, `jew-holocaust-cz`, `lv-names-jews` -> burials `jew-jowbr` (login),
`jew-warsaw-cemeteries` (broken Dec 2026) -> `jew-ushmm-hsv` (user).
- Yad Vashem: use the `gn_last_name` results URL; an ignored parameter silently lists millions of names.
- Read the Pages of Testimony scan: parents, spouse, birthplace and the submitter's relationship.
- Names exist in several transliterations; use Daitch-Mokotoff soundex where the site offers it.
- Also blocked to scripts: `jew-sztetl`, esjf-surveys.org and portal.ehri-project.eu; give the user links.
- Arolsen: see `sources-germany.md`.

## Back to the Polish village
| Eastern record | What names the origin |
|---|---|
| Catholic or Orthodox marriage (`ua-familysearch`, `lt-epaveldas`) | groom's and bride's birth parish, parents |
| Pre-marriage inquiry and banns files | baptism extract from the home parish |
| Baptism of a child of incomers | parents' estate and home gmina or parish, in margin notes |
| Revision lists, parish member lists (`lv-raduraksti`, `ee-saaga`) | where a household moved from |
| Repression cards (`ru-openlist`, `ua-reabit`, `ee-memoriaal`) | birthplace, often a Congress Poland town |
| Partisan and army cards (`by-partizany`, `ru-obd`) | birthplace and next of kin |
| Pages of Testimony (`jew-yadvashem-names`) | town of birth, parents |

With a town or governorate in hand, identify its pre-1918 parish or registration district, then move to the
Polish records (main skill). Russian-era governorate names (Варшавская, Седлецкая, Ломжинская) mean Congress
Poland, where civil records from 1808 usually give parents and birthplace.

## Not tested
- Reading scan images in Saaga, Raduraksti, epaveldas, EAIS, FamilySearch; LitvakSIG and Gesher searches.
- JRI-Poland and JOWBR results (free login needed). `jew-ushmm-hsv` and `jew-warsaw-cemeteries` did not work.
- familio, forum.vgd.ru searches; ridni.org only shows modern surname distribution (ridni.org/karta/<surname>).
- Filters marked "not tested" in `east.json`.
- Geoblocking: results come from one machine; "did not connect" may work from the user's network.
