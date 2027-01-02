# France (and Polish emigrants there)

Contents: routine for a Polish emigrant · registration and search order · tricks and traps · core records · indexes &
platforms · machine-readable · military · Polish emigration to France · back to Poland · not tested or blocked.
Checked December 2026. Ids refer to `assets/sources/benelux-france.json` (URLs, parameters, access). Belgium,
Netherlands, Luxembourg, Monaco: `sources-benelux.md`.

## Routine for a Polish emigrant

1. Search the surname in several spellings. Clerks dropped diacritics and wrote what they heard
   (Wojciechowski / Woyciechowski, Kowalski / Kowalsky, feminine -ska kept or changed).
2. Death index first (`fr-matchid`): it gives a birth date.
3. Open the underlying act (marriage best, then death): birthplace and parents.
4. War, census and naturalisation sources fill gaps (`fr-memoire-des-hommes`, `fr-francearchives-names`).
5. Take village + birth year + parents to the Polish sources; do not attach a namesake on the name alone.

## Registration and search order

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
   `fr-surete-fichier` - name index of ~600,000 police files 1870-1940, many on foreigners (download once, grep every spelling).
   `fr-denaturalises` - 15,045 people stripped of nationality 1940-44, with the naturalisation file's shelfmark.
7. `fr-maitron` (down on the check date), `fr-bddm` (plain POST by surname), `fr-memorial-shoah`, `fr-memorialgenweb` - persecution,
   resistance, war memorials.
8. Press: the gallica entry of the newspaper skill; RetroNews is partly paid (not tested).
9. Deported from France, a Jew or Rom with a Belgian link: `be-kazerne-dossin`.
10. Came as a refugee: OFPRA keeps protection files, consulted on site (ofpra.gouv.fr/dossier/nos-fonds-darchives,
    checked Jan 2027).

## Tricks and traps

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

## Core records

- **Archives départementales (AD)**: parish registers (pre-1792) and état civil (from 1792) for every
  commune. Records older than 75 years are in departmental or municipal archives; younger ones are still at
  the mairie. Almost every département has put them online for free — FranceArchives keeps a map of which
  (francearchives.gouv.fr/map/223682/). Use the **tables décennales** (10-year name indexes) from 1792;
  before 1792 indexes are rare. Viewers are JavaScript-heavy → browser.
- **FranceArchives** (francearchives.gouv.fr; browser): national portal for finding aids of national, departmental
  and municipal archives, with research guides, and a name database (censuses, military registers, some civil
  registration).
- **Recensements** (censuses, every 5 years 1836–1936) on AD sites — households with birthplaces and
  nationality; essential for foreign workers.

## Indexes & platforms

- **Geneanet** (geneanet.org): Ancestry subsidiary since 2021; free trees, optional Premium; Genealogy Library
  with 3B+ indexed individuals; collections mostly French plus Belgium, Germany, Spain, Switzerland, Canada.
  Trees are leads, not sources.
- **Filae** (filae.com, paid): name index of French état civil built from departmental scans (~200M acts) —
  fastest way to locate an act, then open the free AD scan.
- **MyHeritage – France, Names & Stories in Newspapers**: 731M records extracted from French newspapers;
  search free, full details need a subscription.
- **INSEE deaths file** via **matchID** (deces.matchid.io): everyone who died in France since 1970, with
  birth date and place (often "Pologne" + town) — open data with a public API.

## Machine-readable

- **Gallica (BnF)**: SRU search API (`https://gallica.bnf.fr/SRU?version=1.2&operation=searchRetrieve&query=…`),
  Document API and IIIF image API — newspapers (incl. Polish emigrant press), yearbooks, gazetteers, lists.
- matchID API (above).

## Military

- **Mémoire des hommes** (www.memoiredeshommes.defense.gouv.fr; its JSON search needs no browser): "Morts pour la France" WWI/WWII, incl.
  foreign volunteers; also records of the **Polish Army in France (Haller's Army, 1917–19)** — many
  volunteers came from the US and Canada.

## Polish emigration to France

### Not only miners: farm workers and Lorraine
- In the 1920s Polish workers were also placed on farms all over France (often single men and women on
  contracts), and in Lorraine (Meurthe-et-Moselle, Moselle) in iron mines, steelworks and agriculture.
- Nominal censuses 1921–1936 on the AD sites list them by household with birthplace and nationality.
- **Tables des successions et absences** (enregistrement, série Q at the AD) list deaths with heirs —
  a good death-finder for migrants who died single or far from family.
  "Certificat de carence" there means no estate was declared: no succession file to look for.
- **Not in the census index?** Read the commune's whole list (Dec 2026: one man turned up this way in 69 views, lodging on a farm under a misspelt name).
  Meurthe-et-Moselle lists 1926-36 are in series 6 M on archives.meurthe-et-moselle.fr (browser). Suburbs keep registers of their own, apart from the city.
- Prefecture foreigners' files (dossiers d'étrangers), registres des étrangers in town halls,
  naturalisation files (Archives nationales).
- Access: état civil over 75 years at the AD (often online); death records are communicable at once —
  ask the mairie for a *copie intégrale*, which usually gives parents, birth date and birthplace.
- A Galician or Polish man born c. 1880–1910 who "vanishes" between the wars: check France, Belgium and
  the USA before declaring him lost.
- When the user supplies French record images, ask for the cote, view number and URL so they can be cited.

### Mining migration

- A 1919 Franco-Polish labour agreement brought mass migration: ~507,800 Poles in France by 1931, mostly in
  the Nord and Pas-de-Calais coalfields (plus "Westphalians" — Poles who moved on from the Ruhr).
- Where to look: **AD Nord and AD Pas-de-Calais** (foreigners' registers, naturalisation files, census),
  **Archives nationales** (naturalisation decrees), **Archives nationales du monde du travail (ANMT,
  Roubaix)** (mining-company personnel files), **Bibliothèque polonaise de Paris**, **La contemporaine**
  (Polish emigrant press), Polish Catholic Mission parish books in mining towns.
- Strategy: the French marriage/death act, naturalisation file or mine record usually names the Polish birth
  village and parents → switch to Geneteka/szukajwarchiwach for the next generation.

## Back to Poland

The marriage act names birthplace and parents (both spouses); death acts often do, less reliably;
a child's birth act gives parents' ages and sometimes birthplaces; censuses 1926-1936 give year and village;
naturalisation dossiers (Archives nationales, found through the decrees) are the richest, ordered or read on
site (not tested here). The mairie can send a full copy of a younger act to direct descendants.

## Not tested or blocked

- Blocked: `fr-ad-moselle` (bot check).
- `fr-anom` shows an anti-bot page to scripts (user opens it in a browser); the old ANOM host fails.
- `fr-maitron` answered HTTP 503 on the check date (worked earlier): open it in a browser or retry.
- `fr-ad-pas-de-calais`: online registers withdrawn since the October 2026 PHP security flaws.
- Not searched (user link or browser): departmental archives, Paris, Geneanet cemeteries, FamilySearch, Filae, Moselle, Meurthe-et-Moselle.
- `fr-ad-nord`: forms for civil registers and tables decennales found; pick the commune from the list.
- Closed to robots: `fr-memorial-shoah`. CAPTCHA: `fr-memorialgenweb`.
- Legal opening periods and mining company file locations above are background knowledge; confirm before relying.
