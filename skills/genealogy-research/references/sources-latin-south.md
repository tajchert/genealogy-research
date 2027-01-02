# Record sources: Latin America and southern Europe

Contents: Poles here: search first; Brazil; Argentina; Uruguay and other Latin America; Italy; Spain; Portugal;
Greece and Malta; not found and not tested.

Checked December 2026; entries and lines marked Jan 2027 were checked then. Entry details (URLs, parameters,
limits) are in `assets/sources/latin-south.json`; ids below refer to it. Read them with `scripts/record_sources.py`. "Robots closed" means do not fetch: give the user
the link. Lines marked (background) are general knowledge and were NOT checked in this session.

## Poles here: search first

1. Brazil: `br-parana-imigrantes` (arrivals 1876-1896, user solves a CAPTCHA), then `br-familysearch-latin`,
   `br-museu-imigracao-sp` (Sao Paulo), `br-hemeroteca`, `br-cepol-polish-press`.
2. Argentina: `ar-cemla` (user solves a CAPTCHA), then `br-familysearch-latin` for civil and parish registers.
3. Spanish Civil War volunteers: `es-sidbrint-brigades` (scripted).
4. Trentino (Austrian until 1918, so a neighbour of Galicians in the army and in migration): `it-natitrentino`.
5. Polish II Corps cemeteries in Italy (Monte Cassino, Loreto, Bologna, Casamassima): no online name database was
   found by web search. Ask for the Polish war-graves office or archives; do not report "not buried there".

## Brazil

Registration (background): Catholic parish books are the main source before civil registration (1889); civil
registry offices (cartorios) hold births, marriages and deaths since then; records are in Portuguese. Polish
settlers came mainly from the 1870s, many via Paranagua to Parana, also to Santa Catarina and Rio Grande do Sul.
Surnames were often respelled by clerks (the Sao Paulo museum says East European names vary).

Search first:
1. `br-parana-imigrantes`, `br-museu-imigracao-sp` or `br-es-imigrantes` (Espirito Santo), by the state of arrival.
2. `br-familysearch-latin` for civil and church registers by municipality (login).
3. `br-sian` for national entry-of-foreigners registers (free account, not tested).
4. `br-apers-rs` for Rio Grande do Sul (guide only).
- Santa Catarina: the state archive lists immigrants 1820-1933 (acervo.arquivopublico.sc.gov.br, /index.php/imigrantes);
  the host did not answer in Jan 2027.
5. `br-hemeroteca` and `br-cepol-polish-press` for mentions.

Fast queries:
- `br-hemeroteca`: one title and decade per `bib` code; change `pesq`, read the "Ocorrencias" counter.
- `br-museu-imigracao-sp`: search with a fragment of the surname (museum documentation, not tested).
- `br-cepol-polish-press`: scans only, browse by title and date and read the pages.

Traps:
- The Sao Paulo digital archive host timed out in our test; try again later before writing it off.
- The Parana certificate and search results give date and book, not the Polish village.

Back to Poland: the hostel and arrival entries give name, nationality and ship or date. Expect the village only in
the marriage record, the marriage banns file (habilitacao) or a naturalisation file (background). Look there for
parents' names, then search Poland with them.

## Argentina

Registration (background): parish books first; provincial civil registries from the 1880s; Spanish. Poles settled
in Misiones (Apostoles, Azara) and Buenos Aires.

Search first:
1. `ar-agn-migrantes` (Buenos Aires port 1882-1937, no CAPTCHA seen in the page script; data host not reached in
   our check) and `ar-cemla`: arrivals by sea; try several spellings, with and without a date range.
2. `br-familysearch-latin`: civil registration and parish books by province (login).

Traps:
- CEMLA has a CAPTCHA on every search; never script it.
- No official surname search for cemeteries was found by web search (La Plata, Rosario, Cordoba, Mar del Plata,
  Posadas, Buenos Aires). Ask the cemetery administration.

Back to Poland: an arrival entry dates the journey; then look for the passport or departure file in Poland, and the
marriage record in Argentina for birthplace and parents (background).

## Uruguay and other Latin America

- Uruguay: `uy-inmigrantes` is a request service (name, nationality, approximate year); passenger lists are on
  FamilySearch (`br-familysearch-latin`).
- Chile, Paraguay, Peru, Mexico: nothing name-searchable without login was found or confirmed. Use
  `br-familysearch-latin`. Mexico's HNDM newspaper library answered but was not tested; the Polish refugee
  settlement of Santa Rosa (1943) was not researched here.

## Italy

Registration (background): Napoleonic civil registers in parts of Italy from about 1806-1815; national civil
registration from 1866 (Veneto from 1871); parish books from the late 1500s. Italian and Latin; Austrian-ruled
areas kept parish books in Latin, Italian or German.

Search first:
1. `it-antenati-names` (surname, optional given name, locality, year).
2. `it-antenati-registers` (by place and year, when the name index misses), then page through the images.
3. `it-caduti-grande-guerra` for 1915-18 dead (gives father's name and commune).
4. `it-natitrentino` for Trentino (user accepts terms).

Fast queries:
- Antenati names take one year only (`--year`); ranges work in the register search.
- `it-cisei-emigrants`: sailings from Italy, including 1947-1950 displaced persons with Polish names (Australia,
  Argentina). Try it for DPs who went overseas through Italy.
- Caduti stops at 1000 rows and CISEI at 15: add `--given` for common surnames.
- Antenati: `localita` and `anno` narrow strongly (Ferrari: 7752 pages alone, 76 in Viadana). Paging is `s_page`.
  A trailing `*` works (Kowalsk* finds Kowalsky).
- Albo d'oro: enter the surname only; it lists up to 500 per page with the total on top.

Traps:
- The Antenati name index is partial: no hit does not mean no record.
- Antenati images and manifests refuse plain scripts; open the record in a browser.
- South Tyrol, Trieste and Istria were Austrian: try Austrian and Slovene/Croatian sources too (background).

Back to Poland: for Poles who married or died in Italy, read the full act in the images: Italian acts normally name
the parents and birthplace (background).

## Spain

Registration (background): civil registry from 1871; parish books from the 1500s, kept by dioceses.

Search first:
1. `es-euskadi-baptisms`, `es-euskadi-marriages`, `es-euskadi-deaths` for the Basque provinces.
2. `es-sidbrint-brigades` for International Brigades volunteers.
3. `es-pares` (user only) for civil war and migration files.
4. `es-prensa-historica`, `es-hemeroteca-bne` (user only) for the press.

Fast queries:
- Basque: all three record types take the surname in `bautismoHijoApellido1`. Wildcard is `%`, not `*`. Add given
  name or years to cut the list (Aguirre baptisms: 66,905; 3,336 for 1850-1860).

Traps:
- Basque years: give both `--from` and `--to`; one alone means that single year.
- The Basque "advanced" endpoint ignored every name filter we tried.
- Spanish surnames are double (father's, mother's): search the first one.

Back to Poland: brigade records link to archive references; open the person page for birthplace.

## Portugal

Registration (background): parish books until civil registration became compulsory in 1911; district archives
hold the older books.

Search first:
1. `pt-tombo`: district, municipality, parish, then the linked scans.
2. `pt-digitarq` (user, or retry later) for passports and other files.
3. `br-familysearch-latin` (collection 1928593 is linked from tombo.pt).

Traps: there is no name index in this route; you need the parish first. For emigrants to Brazil, the parish often
comes from the Brazilian record (background).

## Greece and Malta

- Greece: `gr-gak-arxeiomnimon` finds archive fonds, not people; type the name in Greek letters.
- Malta: `mt-national-archives` blocks scripts.
- Turkey: not researched.

## Not found and not tested

Not tested: altreitalie (no person search located on the pages fetched), cimitericapitolini (Rome), Milan and Turin
cemetery searches, APERS (Rio Grande do Sul) name search, Parana archive (no answer), Mexico, Friuli, II Corps
cemeteries in Italy, prisoner-of-war lists, LeBI, Italian newspapers, Galiciana, Badajoz, Barcelona cemetery search, Spanish
war victim databases, Portuguese passport indexes, Santa Catarina archives (no answer, Jan 2027), Sao Paulo state
archive, AGLP (Argentina), Chilean civil registry, Peru, Paraguay, Turkey.
