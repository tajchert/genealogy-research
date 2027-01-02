# Sources: former Habsburg lands and the Balkans

Contents: how to use, Czech lands, Austria, Slovakia, Hungary, Slovenia, Croatia, Romania, Serbia and Bosnia,
back to a Polish village, not tested.

Checked December 2026. Catalogue: `assets/sources/habsburg.json` (query with `scripts/record_sources.py`).
Newspapers are covered by the newspaper-archive-search skill (anno, kramerius, hungaricana).

## How to use
- Church registers are the main record everywhere until the state took over; there is almost no national birth,
  marriage or death name index. Find the parish first, then read scans.
- Name indexes that do exist here are mostly of soldiers, victims and graves. Use them to get a birthplace.
- Historic names differ by language (German, Czech, Hungarian, Latin). Try each form of the village.
- Registration history below is background knowledge, not checked in this run. Confirm dates on the register itself.

## Czech lands (Bohemia, Moravia, Czech Silesia)
Registration: church registers (Latin, German, Czech) from the 16th-17th century, official state records from 1784;
Jewish registers kept separately; civil registers at district offices for non-church cases from 19th century;
state registry offices from 1950. Closure stated by SOA Praha: 100 years after the last birth entry, 75 for others.

Almost all pre-1900 parish registers (matriky) are online, one portal per regional archive: SOA Praha
(ebadatelna.soapraha.cz), SOA Zámrsk (East Bohemia), SOA Třeboň (South Bohemia, "Digi"), SOA Litoměřice (North), SOA Plzeň
(Porta fontium, portafontium.eu), MZA Brno (mza.cz/actapublica), ZA Opava (Czech Silesia — useful for the Cieszyn area).
Jewish registers for the whole country at the National Archives (badatelna.eu). Often with indexes.

Search this first:
1. Region decides the portal. West: `cz-portafontium`. East: `cz-zamrsk-aron`. South Moravia: `cz-mza-matriky`.
   Central: `cz-ebadatelna-prague`. Prague city: `cz-prague-ahmp`. South: `cz-trebon-digi`.
   North: `cz-litomerice-digi`. Silesia and north Moravia: `cz-opava-digi`.
2. Jewish registers and police files: `cz-nacr-jewish-registers`. Soldiers' registers: `cz-vua-military-registers`.
3. Names: `cz-war-graves-fallen` (WWI and later), `cz-holocaust-victims`.
4. Lived in Prague c. 1850-1914: `cz-nacr-prague-police` (user; not opened by us, checked Jan 2027).

Fast queries:
- ARON: two full-text filters, collection name "Sbírka matrik" plus village in the description. Prefix the village
  with NAROZENÝCH, ODDANÝCH or ZEMŘELÝCH (Skuteč: 190 books, 12 with the death word). Diacritics ignored. 100 per call; `--page 100` for the next ones.
- MZA: village search gives a table with year ranges for entries and for indexes, 20 rows per page (`--page 2`).
  Open the index book first.
- Porta fontium: village in the second search field; add the register-type checkbox value to the URL.

Traps:
- actapublica.eu (still cited as the MZA address) returned a Cloudflare block; use mza.cz/actapublica.
- Ebadatelna (Central Bohemia): browser only. Type the village in the keyword box and press Enter; each
  book is `/pages/MatrikaPage/matrikaId/<id>`. A village without its own parish returns nothing.
- `at-matricula` parish and book lists answer a plain request; images need the browser.
- `cz-opava-digi` is closed by robots (`Disallow: /`). Hand the user the link there and on other blocked
  portals.

## Austria
Registration: Catholic registers generally from the 17th century; the church stayed the registrar for its members
until 1938/1939, when civil registry offices (Standesamt) began. Burgenland was Hungarian until 1921.

Search this first:
1. `at-matricula` for the parish books (most Austrian dioceses; no name index). Vienna's records matter for Galician
   migrants to the capital.
2. `at-friedhoefe-wien` for anyone buried in Vienna.
3. `at-doew-victims` for 1938-1945 victims.
4. `at-genteam` (login) for Vienna marriage, birth and death indexes.
5. `at-findbuch`: archive files on people persecuted 1938-45 and their property (hit count free, results after registration).
6. Records of the Imperial army's central administration (to 1918) are in the Kriegsarchiv, Vienna. It does not research
   persons: the user searches archivinformationssystem.at and reads on site, or pays a researcher (oesta.gv.at research notes,
   checked Jan 2027).

Tricks:
- DÖW and war graves return 100 rows, holocaust.cz 20: compare the total and use `--page` (DÖW: row offset).
- Friedhöfe Wien matches prefixes (Kowal = Kowalski...). A common surname times out unless you add a burial date
  range; narrow with the given name inside `name` ("Nowak Josef"). Umlauts matter once a date is set.
- DÖW treats Müller, Mueller and Muller alike; birthplace spelling is exact (Tarnow 245 hits, Tarnów 1).
- Austrian WWI loss lists are in the newspaper skill (anno, kramerius); no separate entry here.

## Slovakia
Registration: Hungarian kingdom. Church registers (Latin, Hungarian, Slovak) until state civil registration on
1 October 1895; scans of older books mainly through FamilySearch and the Slovak state archives.

Search this first:
1. `int-familysearch-habsburg` (free account) for registers: Slovakia church books 1592–1935.
2. `sk-cintoriny` for graves: add given name or town when the surname is common. Only the first 50 people are returned.
3. `hu-katonahoseink-ww1` for soldiers born there under Hungary.
4. `sk-minv-war-graves`, `sk-vhu-ww1`.
5. Census sheets of 1930, 1939 and 1940: https://slovakiana.sk/scitacie-harky (browser; filter by year, district and
   village, no name search seen; checked Jan 2027).

Tricks and traps:
- cintoriny.sk ignores diacritics (Kováč Ján = Kovac Jan, 750) and also returns Kovács.
- A surname alone is answered; the count stops at 5000. Recent burials are included: use deceased people only.
- Spiš and Orava were partly Polish-speaking; villages there may appear under Hungarian names before 1918. Spisz and
  Orawa parishes that are Polish since 1920 have older books in Slovak archives (Spišská Kapitula, Levoča).

## Hungary
Registration: church registers until civil registration on 1 October 1895; Latin and Hungarian, civil forms
Hungarian.

Search this first:
1. `int-familysearch-habsburg` for registers: Hungary church registers 1624–1950 (expanding in 2026).
2. `hu-mnl-adatbazisok` for a name across about 148 archive databases.
3. `hu-katonahoseink-ww1`, `hu-katonahoseink-ww2`.
4. `hu-arcanum-maps` to locate places. Newspapers and books: hungaricana (newspaper skill).
5. `hu-hadisir-graves`: war dead with the mother's name and burial place.
6. `hu-radixindex`: where a surname occurs in casualty lists and directories (full records mostly paid).

Fast queries:
- katonahoseink is accent-strict (Kovacs finds 0 where Kovács János finds 2502). Add birth_place (both wars) or birth_year
  (WWI only; Kovács János born 1890: 82); the WWI filters combine. Only the first 10 hits come back to a script, so narrow until the count is under 10.
- MNL: the URL needs `term`, the base64 of {"q":"...","fq":[],"sort":"score"}. Wildcards * and ?.
- Names are written surname first.

## Slovenia
Registration: church registers in Austrian lands; civil registration from May 1946 (Prekmurje, formerly
Hungarian, from 1895).

Search this first:
1. `si-sistory-ww2`, `si-sistory-ww1`: the richest name indexes here (birth date and place, parents).
2. `at-matricula` (Slovenian dioceses) for registers.
3. `si-zale-graves` for Ljubljana burials.

Tricks: Sistory works only in a browser; its filters can be written into the URL (see the entry). Žale ignores
diacritics and pages with `page` and `pageSize`.

## Croatia
Registration: church registers (Latin, Croatian, German, Hungarian) until civil registration in May 1946.

1. `int-familysearch-habsburg` for registers (state archive HDA copies).
2. `hr-gradska-groblja-zagreb`: the burial search is behind a Turnstile check; the user must run it.
3. `hu-mnl-adatbazisok` for people in Hungarian-administered records.

## Romania: Transylvania, Banat, southern Bukovina
Registration: in Hungary-ruled parts civil registration from 1895; in Austrian Bukovina church and Jewish
registers. Registers over about 100 years old are held by county archives.

1. `int-familysearch-habsburg`. 2. `ro-jewishgen` for Jewish families (Bukovina).
3. `ro-genealogica` (browser): name index with event, year and place.
4. `ro-arhivele-nationale` shows a browser check to scripts. 5. Northern Bukovina is now Ukraine.

## Serbia and Bosnia
Registration: church registers; civil registration 1946 (Vojvodina, formerly Hungarian, 1895).

1. `at-matricula` (Vojvodina archive, Subotica archive, Banja Luka diocese).
2. `int-familysearch-habsburg`.
3. No burial or victim database for these two passed testing.

## Back to a Polish village
Most Galicians met here are soldiers, war dead, victims, migrant workers in Vienna or Czech mining towns.
- War graves (`cz-war-graves-fallen`) detail pages give unit and birth year; the unit points to a recruiting
  district. Search the surname, then filter on birth location (form field ID_BirthLocation, not tested).
- DÖW and holocaust.cz accept a birthplace filter: search the village or district town, without diacritics too.
- Vienna graves give burial date and cemetery; take the date to the parish burial register for the birthplace.
- Marriage entries name both spouses' birthplaces and parents; death entries usually name the birthplace.
  Austrian-era entries often add house numbers and the district (Bezirk).
- Sistory records on soldiers include place of birth and home parish.
- Galician and Cieszyn places themselves belong to the Polish sources, not here.

## Not tested
- Not retested: `cz-nacr-jewish-registers`, `cz-vua-military-registers`, `sk-vhu-ww1`, `sk-minv-war-graves`,
  Hungarian name indexes.
- All entries with status unverified or blocked, and the filters marked "not tested" in the catalogue.
- Scan viewing: only result lists were checked, not image downloads.
- Slovak archive portals, other slovakiana collections, Hungarian county archives, MACSE, Budapest and Belgrade cemetery searches
  (no working search found in the time available; two Budapest sites did not answer).
- Gazetteers for these countries.
