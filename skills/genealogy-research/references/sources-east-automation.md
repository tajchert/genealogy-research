# East of Poland: automated search recipes

Contents: how to use · corrections to sources-east.md · Lithuania · Latvia · Estonia · Ukraine · Belarus ·
Moldova · Russia · Georgia, Armenia, Kazakhstan · Jewish lines · back to the Polish village · not tested.
Checked December 2026.

Companion to `sources-east.md`, not a replacement. Queries, parameters and status live in
`assets/sources/east.json`; run them with `scripts/record_sources.py` (`--region east`, `--show <id>`).
Registration-history lines below are general background, not re-verified in this check.

## How to use
- Start with the ids that answer to a script, then hand the user links for the rest.
- A hit in a user-built or memorial database is a lead. Confirm it in a register before raising confidence.
- Spell the surname per database: Ukrainian or Russian Cyrillic, Lithuanian and Latvian endings, female forms.
- Geneteka is never queried by script; follow the robots policy in the main skill.
- gwar, epaveldas press and other newspaper or photo portals are automated in the sister skills.

## Corrections to sources-east.md (tested now)
- uk.wikisource and Commons MediaWiki APIs do answer a script with an honest User-Agent (`ua-wikisource`,
  `ua-commons-files`). The "refused" rows in `search-recipes.md` are outdated for these two.
- The Memorial victims database (`ru-memorial`) is not usable: its hosts did not resolve, and news reports say it
  went offline after an April 2026 court ruling. Use `ru-openlist` and national databases instead.
- The TsDIAK site (`ua-cdiak`) returned 403; e-archives of the Ukrainian State Archives Service and Archium
  did not connect from here. Do not promise the user a script can read them.
- AGAD inventory XML (`agad.gov.pl/inwentarze/KLwo301new.xml`) still downloads, as the old file says.

## Lithuania
History: church registers (Catholic in Latin, Polish until the 1840s-1860s then Russian; Orthodox in Russian);
Jews by rabbinate from the 1850s; civil registry offices from 1940 (Vilnius region under Poland 1920-1939
kept parish registers).
Search first: `lt-epaveldas`, `lt-cemety`, `lt-eais` (browser, user), `lt-genocid`, `lt-kgb-names`, `jew-litvaksig`.
- `lt-epaveldas` is an open JSON search: LVIA parish books with years, no login; use the genitive parish name.
- Rossa (Vilnius): `lt-rossa-polonika` (browse) and `lt-cemety`; the other Rossa databases were down.
- `lt-cemety`: try Kowalski, Kovalski, Kovalskis and the female forms; counts differ widely between them.
- Registers are found by parish, not by name: fix the parish first (`by-radzima` also covers these lands).
- Trap: the archive's own sites sit behind Cloudflare; a script failure says nothing about the holdings.

## Latvia
History: Lutheran books in German (Courland, Livonia), Catholic in Latin or Polish mainly in Latgale,
Orthodox and Old Believers in Russian; civil registration from 1921.
Search first: `lv-cemety`, `lv-names-jews`, `lv-raduraksti` (login, user), `lv-jewishgen-vital`.
- `lv-cemety` and `lt-cemety` have no paging: the first 100 rows only, so narrow by year (`--year` works for lt-cemety).
- `lv-cemety` ignores diacritics, so one query covers Kalniņš and Kalnins; add -s/-is/-a/-e endings yourself.
- `lv-names-jews`: the free query is broad; read each row before counting it as the person.
- No open name index of parish registers was found. Latgale Poles: go through Raduraksti by parish.
- `lv-raduraksti` search and collection lists need no login; only the images do.

## Estonia
History: Lutheran and Orthodox church books (German, Russian, Estonian); civil registration from July 1926.
Search first: `ee-memoriaal`, `ee-kalmistud`, `ee-saaga`, `ee-ais`.
- `ee-saaga`: parish tree is public (follow its hashed links); images need login. `ee-ais` is robots-closed.
- `ee-memoriaal` is JSON: match on surname, forename or birthplace; `sünnikoht` = Poola lists the Polish-born.
- `ee-kalmistud`: `--fetch` handles the token and cookie session; 20 rows per `--page`.

## Ukraine
History: Galicia (Austrian) kept Greek and Roman Catholic and Jewish books in Latin, Ukrainian or German;
Russian lands kept Orthodox, Catholic and rabbinate books in Russian (Catholic ones in Polish early on).
Soviet ZAHS civil registry from about 1919-1920; in the interwar Polish east, parish books continued.
Search first: `ua-pra`, `ua-wikisource`, `ua-commons-files`, `ua-reabit`, `ru-openlist`, `ua-familysearch`.
- Lwow burials: `ua-lychakiv-register` (one page per initial).
- `ua-pra` takes Cyrillic only. Person pages name the source register, village and year.
- Wikisource: search namespace 116 for "метричні книги <town>" plus the church; case pages often link to
  FamilySearch or Commons images. Read fond/opys/case from the page title "Архів:<archive>/<fond>/<opys>/<case>".
- Commons: `list=search` answered "too busy" repeatedly; use `list=allpages` with a prefix "ДАЖО 1-77-".
- Archive codes: ЦДІАК Kyiv, ЦДІАЛ Lviv, ДАЖО Zhytomyr, ДАХмО Khmelnytskyi, ДАВО Vinnytsia, ДАТО Ternopil.
- `ua-reabit` rows are often duplicated; deduplicate by name, year and birthplace.

## Belarus
History: Orthodox majority, Catholic and Jewish registers in Russian or Polish until Soviet ZAHS; western
lands under Poland 1921-1939 kept parish books. Many registers were lost in the wars.
Search first: `by-partizany`, `ru-openlist`, `by-radzima` (parish lookup), `by-archives`, then FamilySearch's
Belarus collections through the user.
- `by-radzima`: village to parish (Polish spelling, prefix). `by-pomnim`: modern-era graves, Cyrillic surname.
- `by-partizany`: Russian surname; the detail page gives birth year and birthplace.
- `by-archives` returned HTTP 500; ask the user to retry before treating the indexes as gone.
- NIAB holdings need a written request; quote the parish, years and confession.

## Moldova
History: Bessarabian church books in Romanian (Cyrillic), Russian; Jewish rabbinate books in Russian.
Search first: `md-familysearch`, `md-arhiva`, `jew-jewishgen`.

## Russia and former USSR
History: parish registers until 1917-1921, then ZAGS offices; ZAGS records under 100 years are closed to
all but relatives. Catholic consistory copies went to the Mogilev archdiocese archive in St Petersburg.
Search first: `ru-openlist`, `ua-reabit`, `ru-obd`, `ru-pamyat-naroda`, `ru-cgamos`.
- `ru-openlist`: MediaWiki text search is off; use `list=prefixsearch` with "Фамилия Имя", then read the
  wikitext (дата рождения, место рождения). Polish-born people are often listed with a Polish town.
- `ru-pamyat-naroda`, `ru-obd`: hand over to the user; do not try to get past the security page.
- familio.org and forum.vgd.ru answer but were not searched; web-search them by village name.

## Georgia, Armenia, Kazakhstan
No open online name database was found. Georgia's National Archives site returned 403. For Poles deported
to Kazakhstan in 1936 and 1940-41 use `ru-openlist`, Indeks Represjonowanych (see `sources-east.md`) and
Arolsen; FamilySearch may hold some church books (not checked).

## Jewish lines (Central and Eastern Europe)
Records follow civil registration districts, not villages: find the district first with
`jew-jewishgen-communities` (old and new names, jurisdictions c.1900 and 1930).
Order: `jew-jewishgen-communities` -> `jew-jri` / `jew-gesher-galicia` / `jew-litvaksig` / `jew-jewishgen`
(user) -> `jew-yadvashem-names`, `jew-holocaust-cz`, `lv-names-jews` -> burials `jew-jowbr` (login),
`jew-warsaw-cemeteries` (broken Dec 2026) -> `jew-ushmm-hsv` (user).
- Yad Vashem: use the `gn_last_name` results URL; an ignored parameter silently lists millions of names.
- Read the Pages of Testimony scan: parents, spouse, birthplace and the submitter's relationship.
- Names exist in several transliterations; use Daitch-Mokotoff soundex where the site offers it.
- Also blocked to scripts: `jew-sztetl`, esjf-surveys.org and portal.ehri-project.eu; give the user links.
- Arolsen: see `sources-germany-central.md`.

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
