# Belgium, Netherlands, Luxembourg, Monaco

Contents: routine for a Polish emigrant · Netherlands · Belgium · Luxembourg · Monaco · not tested or blocked.
Checked December 2026. Ids refer to `assets/sources/benelux-france.json` (URLs, parameters, access). Often on the same
migration path as France (`sources-france.md`): Poles in the Liège and Limburg mines and in Dutch Limburg.

## Routine for a Polish emigrant

1. Search the surname in several spellings. Clerks dropped diacritics and wrote what they heard
   (Wojciechowski / Woyciechowski, Kowalski / Kowalsky, feminine -ska kept or changed).
2. Death index first (`nl-openarchives`, `nl-graftombe`; `fr-matchid` for deaths in France): it gives a birth date.
3. Open the underlying act (marriage best, then death): birthplace and parents.
4. War, census and naturalisation sources fill gaps.
5. Take village + birth year + parents to the Polish sources; do not attach a namesake on the name alone.

## Netherlands

Registration: civil registration from 1811 (southern areas under French rule from the late 1790s); church books
before. Dutch. Acts become public after about 100 years (birth), 75 (marriage), 50 (death). Population
registers from 1850 list household, birthplace and moves; foreigners also have aliens-police files.

Search first:
1. `nl-openarchives` (openarchieven.nl, free REST API) - one API for the regional archives (Limburg, Groningen, Friesland, Zeeland, Brabant,
   Leiden, Amsterdam, Rotterdam); pick the holder with `archive_code`.
2. `nl-graftombe`, then `nl-online-begraafplaatsen` (user only).
3. `nl-oorlogsbronnen`, `nl-oorlogsgravenstichting`, `nl-joodsmonument` for 1939-45.
4. `nl-wiewaswie` in the browser (search the surname alone; a place added to the term can give zero
   results); Delpher (newspaper skill) for family notices.
5. `nl-rotterdam-hal` (browser): who booked a Holland America Line passage, with the place of departure.

Tricks:
- `sourcetype` takes Dutch values only; an English value returns 0.
- `A &~& B` with `sourcetype=BS Huwelijk` finds couples including spelling variants (Kowalski-Nowak: 2).
- A year after the name is exact; use a period (`1920-1930`) when unsure.
- Heerlen-area miners: `eventplace=Heerlen`, `archive_code=rhl`; also try Kerkrade, Brunssum, Hoensbroek.
- `transcriptions/search.json?q=` reaches notarial and other handwritten text that has no name index.

Traps: wrong parameter names are ignored without error; `birthplace=` is filled for very few records, so
`birthplace=Poznan` returning 0 means nothing; `country_code=lu` is ignored; `--from` without `--to` is not applied.

Back to Poland: marriage acts and marriage supplements name birthplace and parents; population register cards
give exact birth date and place. Mining company personnel files may exist at the Limburg archive (not tested).

## Belgium

Registration: civil registration from 1796 (commune; duplicate at the court), parish registers before. French,
Dutch or German by region. Public after about 100 years (birth), 75 (marriage), 50 (death); confirm per archive.

Search first:
1. `nl-openarchives` - includes Belgian State Archives name indexes (archive codes abh, abl, abg and others),
   memorial cards (dbe) and FelixArchief foreigner entries (far). Small for Wallonia: `country_code=be`
   gave 66 Kowalski.
2. `be-agatha` (agatha.arch.be, Belgian State Archives) - register images by commune and year (no person field on the genealogy page).
3. `be-felixarchief` - Antwerp arrivals, residents, port emigrants.
4. `be-war-dead` - few foreigners (no Kowalski or Nowak).
5. `fr-geneanet`, `nl-graftombe` (province `België`).
6. BelgicaPress (newspaper skill).
7. `be-kazerne-dossin`: Jews and Roma persecuted in or deported from Belgium.

Tricks: the war dead search is a prefix match; `geboorteplaats=` finds all dead from one town.

Back to Poland: the foreigner file (dossier d'étranger / vreemdelingendossier) is the key record: birth date and
place, parents, previous residences, often photos. They are at the State Archives (national Aliens Police) or in
the commune's foreigner register; ask the State Archives by name and birth date (not tested). Miners of Liège,
Charleroi, Mons and Limburg also left company files at the State Archives (not tested).

## Luxembourg

Registration: civil registration from 1796, parish registers before. French and German; Latin in church books.

Search first:
1. `fr-familysearch-benelux` - registers (free account, user).
2. `lu-luxracines`, `lu-anlux` - association indexes and archive inventories (not tested).
3. `lu-eluxemburgensia` - full-text press: family notices, naturalisations, court news.
4. `nl-openarchives` - a small Luxembourg part; search and read `archive_code` in results.

Tricks: an answer without `numFound` (only a status line) is a temporary failure; retry. Add `startDate`/`endDate` and `sort=date`; quoted "Jan Kowalski" cuts thousands of hits to about ten.
Traps: OCR breaks long Polish names; try the stem with `*`.
Back to Poland: marriage acts and foreigner police files should name birthplace (files not tested).

## Monaco

No Monaco source was searched or added. Civil registration is kept by the Mairie de Monaco and church registers
by the diocese (general knowledge, not checked). Check `fr-matchid` for people who died in neighbouring France.

## Not tested or blocked

- Blocked: `nl-online-begraafplaatsen` (429). Cloudflare check: `nl-oorlogsgravenstichting`.
- Not searched (user link or browser): AGATHA, FelixArchief, Joods Monument, ANLux, Luxracines, FamilySearch.
- Legal opening periods and mining company file locations above are background knowledge; confirm before relying.
