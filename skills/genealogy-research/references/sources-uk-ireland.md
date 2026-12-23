# Britain and Ireland record sources

Contents: registration history; search order; fast queries; traps; back to the Polish village; not tested.

Checked December 2026. Entry details (URL, parameters, limits) are in `../assets/sources/uk-ireland.json`; ids below
refer to it. Read them with `scripts/record_sources.py`. "Robots closed" means do not fetch: give the user the site.
Lines marked (background) are general knowledge NOT checked for this guide: confirm before relying on them.

## Registration history (background)

- England and Wales: civil registration from July 1837 (General Register Office and local register offices); parish
  registers from the 16th century, in county record offices. English, earlier Latin.
- Scotland: statutory registration from 1855; Church of Scotland registers before. Certificates are fuller than
  English ones (marriage and death entries name both parents).
- Northern Ireland: in the Irish system until 1921, then GRONI.
- Ireland: non-Catholic marriages registered from 1845, all births, marriages and deaths from 1864. Catholic parish
  registers are in Latin or English, mostly 19th century. The 1922 Public Record Office fire destroyed most
  19th-century censuses and many Church of Ireland registers and wills.
- Isle of Man, Jersey, Guernsey: own registries and archives, outside the England and Wales indexes.

## Search first (Pole in Britain, 20th century)

1. `gb-tna-naturalisation`, then `gb-tna-aliens`: the best chance of a birth date and birth place.
2. `gb-gazette`: naturalisation notices with occupation and address, fixes the date.
3. `gb-listakrzystka` (air force), `gb-cwgc` (war dead, filter `ServedWith=Polish`).
4. `gb-probate-grants` (deaths, digital from 1996), `gb-probate-calendar` (1858-1995).
5. `gb-lancashirebmd` for births with mother's maiden name; `gb-freebmd` (user searches) for all England and Wales.
6. Burials: `gb-gravestonephotos`, `gb-deceasedonline` (count only), `ie-historicgraves`.
7. Service and camps: `gb-tna-polish-resettlement`. Internment 1939-42: `gb-tna-aliens` (HO 396).

## Search first (British or Irish line)

1. Ireland: `ie-census-1901-1911`, `ie-census-1926`; then `ie-irishgenealogy` and `ie-nli-registers` (user);
   `ie-griffiths` for mid 19th century.
2. Ulster: `gb-proni-covenant` (1912), `gb-proni-wills`, `gb-groni`.
3. England and Wales: `gb-freebmd`, `gb-freereg`, `gb-freecen` (all by hand), `gb-ukbmd-regional`, `gb-gro`.
4. Scotland: `gb-scotlandspeople` (paid), `gb-scottishindexes`.
5. Courts: `gb-oldbailey`. Wills before 1996: `gb-probate-calendar`.

## Fast queries learned by testing

- TNA (`gb-tna-discovery`): narrow a common surname with `sps.recordSeries` (Kowalski: 339 all, 144 in HO 334).
  Drop Polish diacritics or keep them, the result is the same. `Kowalsk*` catches Kowalska. A birth town works as
  the search term in HO 334 and HO 396.
- Gazette: add `"Poland"` and a date range 1946-1960 (Kowalski: 973 notices, 85 in that range, 65 with Poland).
  Wait 10 seconds between requests.
- Probate grants: exact surname only, no wildcards, so run -ski, -ska and anglicised spellings separately.
- Probate calendar: one year per query. The result is a whole OCR page; find the surname in `textract:docContent`.
  Try the year of death and the next one.
- Irish census: `surname` is exact; use `surname__icontains` for O'/Mc variants. `birthplace__icontains=Poland`
  lists Polish-born residents (269 rows). The 1926 API uses `first_name`, the 1901/1911 one `firstname`.
- Lancashire BMD: one `--year` per query (required); `match=soundex` or `vague` for misspellings.
- CWGC: use `Tab=close` after `exact` finds nothing; `Size=100`.

## Traps

- FreeBMD, FreeCEN and FreeREG forbid any automated or front-end search in their terms. Never script them.
- Old probate calendar PDF links in the JSON data return 401; use the relative `/api/csp/nxfile/...` path.
- Old Bailey API ignores `name=` and returns everything; use `text=`.
- Older HO 334 descriptions have no birth date or place, only "From Poland" and residence.
- HO 405 entries often show initials only; match on the birth date.
- Names were anglicised or shortened: search the Gazette and Krzystek for former names too.
- A missing year in a regional BMD result means not transcribed, not "no birth".
- The 1926 census and BMD indexes include people who may be living: report deceased people only.
- Blocked or closed to agents: `gb-welsh-newspapers`, `gb-bna`, `ie-irishgenealogy`, `je-jersey-heritage`,
  `ie-nli-registers`, `gb-belfast-burials`. Hand the user the search to run.

## Back to the Polish village

- HO 334 (newer certificates) and HO 396 cards: date and place of birth. Search the parish or civil register there.
- HO 405 and `gb-listakrzystka`: date of birth only; combine with Geneteka or the service record for the place.
- `gb-cwgc` and `gb-listakrzystka`: service number. The family can request the service file from the UK Ministry of
  Defence, which holds Polish Forces records (check the current procedure on gov.uk).
- Marriage certificate in Britain (ordered via `gb-gro`, `gb-groni`, `gb-scotlandspeople`): father's name for both
  spouses; Scottish entries add mothers. Birth certificate of a child: mother's maiden name (background).
- Probate calendar and grants: administrators are often relatives, giving further names and addresses.
- Gravestones of Poles often carry the birth town; photos via `gb-gravestonephotos` or a local request (background).

## Not tested

- FreeBMD, FreeCEN, FreeREG searches (terms); GRO, GRONI, ScotlandsPeople, paid aggregators (login or paid).
- Regional BMD marriage and death searches and sites other than Lancashire; Scottish Indexes, Griffith's, iMuseum
  and Lives of the First World War searches.
- TNA WO 315 browsing; CWGC result download; PRONI eCatalogue and street directories.
- No entry yet: Glasnevin (site timed out), National Library of Scotland directories and maps, workhouse sites,
  city council burial searches other than Belfast, Irish war memorials, Guernsey, Sikorski Institute and other
  Polish archives in London, Polish resettlement camp sites, BillionGraves (robots closed).

## Isle of Man and Channel Islands

- Isle of Man: `im-imuseum` (user) for newspapers and BMD; wartime internment of aliens on the island also shows
  up in the HO 396 cards (`gb-tna-aliens`).
- Jersey: `je-jersey-heritage` (user; bot check). Guernsey has no entry yet.

## Added in the second pass (Checked December 2026)
- Irish land: `ie-griffiths` works from a script (surname, first name, county).
- Polish camps after 1946: `gb-polish-resettlement-camps` lists Resettlement Corps camps and their units,
  not names.
- Blocked for scripts: Manchester burial search (403), NLS digitised directories (human verification). Give links.
- Tried without result: Scottish Indexes search (error page), Glasnevin and Bradford bereavement (no answer),
  Leeds, Edinburgh and Guernsey guessed addresses (404). Glasgow was not tested.
