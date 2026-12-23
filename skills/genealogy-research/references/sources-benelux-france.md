# Netherlands, Belgium, Luxembourg, France, Monaco

Contents: routine for Polish emigrants; France; Netherlands; Belgium; Luxembourg; Monaco; corrections; not tested.
Checked December 2026. Ids refer to `assets/sources/benelux-france.json` (URLs, parameters, access).
France background and the Polish emigration wave are in `sources-france.md`; this file adds search routes.

## Routine for a Polish emigrant (any of these countries)

1. Search the surname in several spellings. Clerks dropped diacritics and wrote what they heard
   (Wojciechowski / Woyciechowski, Kowalski / Kowalsky, feminine -ska kept or changed).
2. Death index first (`fr-matchid`, `nl-openarchives`, `nl-graftombe`): it gives a birth date.
3. Open the underlying act (marriage best, then death): birthplace and parents.
4. War, census and naturalisation sources fill gaps (`fr-memoire-des-hommes`, `fr-francearchives-names`).
5. Take village + birth year + parents to the Polish sources; do not attach a namesake on the name alone.

## France

Registration: civil registers from 1792 (commune; duplicate at the court clerk), parish registers before.
French throughout; Alsace and Moselle registered in German 1871-1918. Births and marriages open after 75 years,
deaths at once; younger acts are requested from the mairie. Paris registers before 1860 burnt in 1871 and were
only partly reconstructed.

Search first:
1. `fr-matchid` - anyone who died 1970 to now; filter `birthCountry=Pologne`.
2. `fr-francearchives-names` - census and military entries with Polish birth village.
3. `fr-memoire-des-hommes` - war dead, foreign volunteers, victims of repression, military registers.
4. `fr-geneanet` - trees as leads, then the act.
5. Departmental archives: `fr-ad-nord`, `fr-ad-pas-de-calais`, `fr-ad-moselle`, `fr-archives-paris`, `fr-ad-other`.
6. `fr-francearchives-search` - naturalisation, expulsion and police file inventories.
7. `fr-maitron` (down on the check date), `fr-bddm` (plain POST by surname), `fr-memorial-shoah`, `fr-memorialgenweb` - persecution,
   resistance, war memorials.
8. Press: the gallica entry of the newspaper skill; RetroNews is partly paid (not tested).

Tricks learned by testing:
- matchID reverse search works without a surname: `birthCity=Gniezno&birthCountry=Pologne&deathDepartment=62`
  returned 12 people. Use it to find fellow villagers and possible relatives.
- matchID is fuzzy by default. Set `fuzzy=false` to cut noise; sorting lifts loose matches to the top.
- Old German names are used for some Poles (`birthCity=Posen`); some Westphalian-born Poles show
  `birthCountry=Allemagne` (born Herne, Oberhausen), because families moved from the Ruhr to the French mines.
- Mémoire des hommes: `--given` and `--year` (birth year) narrow; an HTTP 503 means retry later.
- FranceArchives census base: `Kowalsk*` works; coverage is still small, so no hit proves nothing.
- A FranceArchives census record shows birth year and village, nationality, occupation, employer and household.

Traps:
- Act number and place in matchID are of the death, not the birth.
- The INSEE file starts in 1970; earlier deaths need tables décennales or the margin note on a birth act.
- Geneanet and Filae index entries are not evidence; read the image.

Back to Poland: the marriage act names birthplace and parents (both spouses); death acts often do, less reliably;
a child's birth act gives parents' ages and sometimes birthplaces; censuses 1926-1936 give year and village;
naturalisation dossiers (Archives nationales, found through the decrees) are the richest, ordered or read on
site (not tested here). The mairie can send a full copy of a younger act to direct descendants.

## Netherlands

Registration: civil registration from 1811 (southern areas under French rule from the late 1790s); church books
before. Dutch. Acts become public after about 100 years (birth), 75 (marriage), 50 (death). Population
registers from 1850 list household, birthplace and moves; foreigners also have aliens-police files.

Search first:
1. `nl-openarchives` - one API for the regional archives (Limburg, Groningen, Friesland, Zeeland, Brabant,
   Leiden, Amsterdam, Rotterdam); pick the holder with `archive_code`.
2. `nl-graftombe`, then `nl-online-begraafplaatsen` (user only).
3. `nl-oorlogsbronnen`, `nl-oorlogsgravenstichting`, `nl-joodsmonument` for 1939-45.
4. `nl-wiewaswie` in the browser (search the surname alone; a place added to the term can give zero
   results); Delpher (newspaper skill) for family notices.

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
2. `be-agatha` - register images by commune and year (no person field on the genealogy page).
3. `be-felixarchief` - Antwerp arrivals, residents, port emigrants.
4. `be-war-dead` - few foreigners (no Kowalski or Nowak).
5. `fr-geneanet`, `nl-graftombe` (province `België`).
6. BelgicaPress (newspaper skill).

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

## Corrections to sources-france.md

- Mémoire des hommes: `memoiredeshommes.sga.defense.gouv.fr` no longer resolves; use
  `www.memoiredeshommes.defense.gouv.fr`, which also answers a JSON search without a browser.
- FranceArchives is more than finding aids: it has a name database (censuses, military registers, some civil
  registration). It needs a browser.
- `search.arch.be` now leads to AGATHA (`agatha.arch.be`).

## Not tested or blocked

- Blocked: `nl-online-begraafplaatsen` (429), `fr-ad-moselle` (bot check).
- `fr-anom` shows an anti-bot page to scripts (user opens it in a browser); the old ANOM host fails.
- `fr-maitron` answered HTTP 503 on the check date (worked earlier): open it in a browser or retry.
- `fr-ad-pas-de-calais`: online registers withdrawn since the October 2026 PHP security flaws.
- Not searched (user link or browser): departmental archives, Paris, AGATHA, FelixArchief, Joods Monument,
  ANLux, Luxracines, Geneanet cemeteries, FamilySearch, Filae, Moselle, Meurthe-et-Moselle.
- `fr-ad-nord`: forms for civil registers and tables decennales found; pick the commune from the list.
- Closed to robots: `fr-memorial-shoah`. CAPTCHA: `fr-memorialgenweb`. Cloudflare check:
  `nl-oorlogsgravenstichting`.
- Legal opening periods and mining company file locations above are background knowledge; confirm before relying.
