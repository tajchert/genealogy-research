# Worldwide sources and Poles abroad

Contents: how to use · persecution and war dead · graves and cemeteries · migration · trees · places and names ·
back to the Polish village · blocked, closed, paid · not tested

Checked December 2026.

## How to use

- Details, filters and query templates are in `assets/sources/worldwide.json`:
  `python3 scripts/record_sources.py --show <id>`, `--fetch <id> --surname X [--given Y] [--place Z]`.
- Use these after the country guide. They are mostly indexes: confirm every hit in a primary record.
- Deceased people only. Do not look up living people in any of these.
- Run one query at a time, 1-2 s apart.
- Newspapers are handled by the `newspaper-archive-search` skill, photographs by `old-photo-search`.

## Persecution and war dead (1939-1945)

History: camp, prisoner and death registers were kept by each camp and survive only in part.
A missing name proves nothing.

Search first:
1. `de-arolsen` (Arolsen Archives) for any forced labourer, prisoner or displaced person.
2. `int-auschwitz-prisoners`, `int-stutthof-prisoners`, `int-gross-rosen-dead`, `int-mauthausen-raum-der-namen`,
   `de-neuengamme-deaths`, `int-dachau-stevemorse`: by the camp named in family memory, else try all.
3. `jew-yadvashem-names` for Jewish victims; `ru-openlist` for Soviet repression.
4. `pl-katyn-ksiegi` for officers, police and officials murdered in 1940.
5. `pl-pck-tracing` when nothing online answers (written request by the user).
6. Survivors: `int-shoah-vha` (video testimonies, free registration). Refugees to Britain: `int-wjr-case-files`.

Fast queries, learned by testing:
- Stutthof accepts birthplace alone: `--place Latowicz` lists everyone born there. It matches prefixes, and a common
  surname alone is refused ("Za dużo osób").
- Search the stem `Kowalsk`, or -ska separately: Auschwitz and Polskie Groby list women under the feminine form.
- Stutthof mostly has larger towns in German (Warschau 12 Kowalski, Warszawa 0): try both names.
- Auschwitz matches substrings of names only; a village name in the pattern does not search birthplaces.
  Add the given name after the surname to narrow.
- Gross-Rosen needs `ooid=1`; without it the whole base comes back and looks like thousands of hits.
- Neuengamme has its own birthplace and country-of-birth fields (German names: Polen, Thorn-Mocker).
- Dachau allows phonetic matching and a residence-town filter; use German town names (Litzmannstadt = Łódź).

- Diacritics: Auschwitz and Stutthof do not fold them (Wiśniewski and Wisniewski differ): run both spellings.
- Katyń shows only the first 12 per surname to scripts; `--given` brings that person to the top.

Traps: birth years differ between camps; prisoners lied about age and occupation; German and Soviet spellings
(Kasimierz, Warschau). Match on birth date plus birthplace, not on name.

## Graves and cemeteries

History: graves in most of Europe are leased and reused after 20-30 years, so an old civilian grave is often gone.
War graves are kept permanently.

Search first:
1. War dead: `gb-cwgc` (British Commonwealth, includes Poles), `de-volksbund` (German side), `int-twgpp` (photos);
   in Małopolska, First World War soldiers of all armies: `pl-malopolska-war-graves`.
2. Poles in Germany: `pl-polskiegroby-germany` (forced labourers and their children).
3. Polish monuments and notable graves abroad: `pl-polonika`.
4. Civilians: country guide first, then `fr-geneanet-cemeteries`, `gb-gravestonephotos`, `jew-jowbr`,
   `int-jewish-cemetery-project`.
5. `int-findagrave` and `int-billiongraves`: robots rules close them to us. Give the user the link.
6. No online index: `int-osm-overpass` finds the cemeteries around the village (public server often busy; retry);
   then ask the parish or manager.

## Migration

History: departure lists (Bremen mostly destroyed, Hamburg largely complete) and arrival lists (USA from 1820,
Canada, Brazil, Argentina) are separate. Poles appear as Russian, Austrian or German subjects before 1918.

Search first:
1. `us-ellis-arrivals` (browser): surname plus years, exact match on. Only 2000 rows are shown.
2. `de-ancestry-hamburg-lists` (paid) and `de-bremen-passenger` for departures.
3. Destination-country guide for naturalisation and arrivals (`sources-*.md`).
4. `no-norwayheritage` only for routes through Scandinavia; `matchType` is required.
5. `gb-listakrzystka` for Polish airmen who stayed in Britain.

Traps: surnames were not changed at Ellis Island; the passenger list was written at the port of departure.
Look for Polish, German and Russian-transliterated spellings (Sz/Sch/Sh, cz/tsch/ch, w/v).

## Trees and finding people

Leads only (`user_tree` or `lead` confidence) until a record confirms them.
1. `int-wikitree`: open API, `Kowal*` wildcard, `BirthLocation`, `DeathLocation=Chicago`, year window with
   `BirthDate=1850-00-00&dateSpread=10`. `getPeople&keys=<Name>&ancestors=3` returns a line.
2. `int-geni`: name search, no login for the list. An empty result shows as "wall" in the tool.
3. `int-familysearch-records`: the largest record set, free account needed; the user runs the search.
4. `int-wikidata-born-abroad`: notable people born in the town who died outside Poland.
5. `int-myheritage`, `int-ancestry`: paid; ask the user.

## Places and names

Do this before searching foreign records.
1. `int-wikidata-place-names`: German, Russian, Lithuanian, Yiddish forms of the village.
2. `int-familysearch-places`: which district and province the village belonged to, with date ranges.
3. `de-gov` (former German lands), `jew-jewishgen-communities` (Jewish communities).
4. `int-wikidata-around` and `int-osm-overpass`: parishes, churches and cemeteries within a few kilometres.
5. `pl-mapywig-igrek`: interwar 1:25,000 and 1:100,000 map sheets (pick the sheet by the nearest town).
6. `int-commons-category`: pictures and maps filed under the place (`Category:<Name>`).
7. `int-genealogyindexer`: directories and yizkor books (engine was offline when checked).

Trap: several villages share a name. Check coordinates and district before using a result.

## Back to the Polish village

Records abroad that are likely to name the birthplace or parents:
- Camp registers: `int-auschwitz-prisoners` (miejsce_ur), `int-stutthof-prisoners`, `int-dachau-stevemorse`,
  `de-neuengamme-deaths` give birthplace; `de-arolsen` cards often give parents too.
- `pl-katyn-ksiegi`: father's given name and birth year.
- Arrival lists: last residence, and later lists (about 1907 on) birthplace and nearest relative at home.
- Abroad, look for marriage, death and naturalisation records and Polish parish books (see country guides);
  Haller's Army files (`us-pgsa-hallers-army`) give birthplace.

Then: `int-wikidata-place-names` to read the foreign spelling, `int-wikidata-around` for the parish,
and Geneteka or szukajwarchiwach for the birth.

Background context, not records: `pl-porta-polonica` (Poles in Germany), `pl-chronicles-of-terror` (testimonies
naming village neighbours), `pl-polonika`.

## Blocked, closed, paid

- Closed to us by robots rules: `int-findagrave`, `int-billiongraves`.
- Bot checks: `int-forebears`; `pl-chronicles-of-terror` for scripts (a browser passes the load check).
  Also seen blocking, with no entry: WeRelate, FamilySearch wiki, Buchenwald death book (HTTP 429),
  the Flossenbürg memorial archive, the online Słownik geograficzny at ICM.
- Paid or account: `int-ancestry`, `int-myheritage`, `int-familysearch-records`.
- Dead links often cited: gjenvick.com (redirects to gambling spam, do not use), theshipslist.com (no DNS).

## Not tested

- Logged-in use of FamilySearch, Ancestry, MyHeritage; BillionGraves and Find a Grave links (not fetched).
- Ellis Island filters other than name, exact match and arrival years; CWGC export.
- Mauthausen person detail call; Neuengamme country and place-of-death fields.
- The Chronicles of Terror search box; place search on the WIG map index; `int-jewish-cemetery-project` rows.
- `int-dachau-stevemorse` answered once, then timed out; retry before trusting a failure.
- PCK request procedure, fees and waiting time; TWGPP photo ordering.
