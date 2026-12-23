# Record sources: USA and Canada

Contents: registration history; search order; fast queries; blocked sites; traps; the way back to a Polish village;
not tested.

Checked December 2026. Entry details (URL, query, filters, limits) are in
`../assets/sources/north-america.json`; ids below refer to it. Lines marked "(background)" are general knowledge
that was not tested in this check.

## Registration history

### USA (background)
- No national civil registration: each state, county or city started its own, mostly between the 1850s and 1915;
  early coverage is thin. Records are in English.
- Catholic immigrants are often better documented in parish registers (Latin, Polish) than in civil records.
- Access limits for recent records differ by state; certificates of living people are closed.

### Canada (background)
- Provinces register, not the federation; start dates range from the 1860s (Ontario, Nova Scotia) to the Prairies
  around 1900. Records are in English or French.
- Quebec relied on parish registers as civil records until the 1990s.
- Public access follows rolling cut-offs (roughly 100 years for births, less for marriages and deaths).

## Search first

Start with the place where the person lived. Then go in this order.

### Immigrant in a Polish parish colony (USA)
1. Chicago: `us-pgsa-dc-deaths-1890`, `us-pgsa-dc-deaths-1930`, `us-pgsa-chicago-marriages`,
   `us-pgsa-chicago-births`, `us-pgsa-prcua-insurance`.
2. Buffalo and Western New York: `us-pgsny-databases` (parish baptisms, marriages, deaths, newspaper notices).
3. Surname with no known city: `us-pgsa-jubilee-books` (which parish and town).
4. Milwaukee, Toledo, Minnesota, Indiana indexes: `us-pgsa-other-indexes` (returned nothing without membership).
5. Served in the Polish Army in France 1917-1919: `us-pgsa-hallers-army`, also inside `us-pgsny-databases`.

### Arrival and census
1. `us-ellis-arrivals` (free, no account; Ellis Island, New York, Baltimore and other ports).
2. `us-census-1950`. Earlier censuses (1900-1940) need `us-familysearch` or `us-ancestry`.
3. `us-nara-aad` for WWII Army enlistment (birth year and state or country of birth).

### Deaths and graves
1. Minnesota: `us-mn-deaths`, `us-mn-births` (JSON API, mother's maiden name searchable).
2. Michigan: `us-mi-michiganology`. Washington: `us-wa-digital-archives`.
3. Any state: `us-findagrave`; veterans: `us-va-gravelocator`.
4. Missouri, Illinois, Ohio, New York City, West Virginia: see Blocked; give the user the link
   (`us-mo-death-certificates`, `us-il-state-archives`, `us-oh-death-certificates`, `us-ny-nyc-vital`,
   `us-wv-deaths`).

### Canada
1. Manitoba: `ca-mb-vital`. Nova Scotia: `ca-ns-vital`.
2. British Columbia, Saskatchewan: `ca-bc-vital`, `ca-sk-vital` (did not connect; ask the user).
3. New Brunswick: `ca-nb-vital`. Quebec parish lines: `ca-genealogie-quebec` (paid).
4. War dead: `ca-cvwm`. Books and periodicals: `ca-canadiana`.
5. Census, passenger lists, naturalisation: `ca-lac` (blocked for automation), or `us-familysearch`.

## Fast queries learned by testing

- `us-mn-deaths` / `us-mn-births`: POST JSON; operator `=` exact, `*` pattern (`Kowal.*`), `$` soundex.
  Soundex is very wide (Kowalski: 170 exact, 4178 soundex), so add county or a year limit.
- `ca-mb-vital`: `Kowal*` with Match Any finds spelling variants; soundex exists; 100 rows per page at most.
- `ca-ns-vital`: always send at least one of the birth, marriage, death flags, otherwise it says "No records found".
  `Kowal` (contains) 60 rows, `LastS` starts-with 41, `<>` exact 12.
- `us-pgsny-databases`: substring search; `Kowalsk` catches -ski and -ska. Father and mother columns are
  searchable. Nonce first, then POST. Crawl delay 10 s.
- `us-pgsa-*`: one GET, all hits on one page; "match first letters" works, typed wildcards returned nothing.
- `us-ellis-arrivals`: add `residence_place`; "Warsaw" also matched "Warschau". Only 2000 hits are shown,
  so narrow by arrival years or residence.
- `us-nara-aad`: request the same URL twice with cookies; the first answer is only "Please Wait".
- `us-census-1950`: machine-read names are noisy; search surname only, narrow by state and county.
- `us-findagrave`: curl is refused, a normal browser works.
- `us-va-gravelocator`: use "begins with" to catch feminine and truncated forms.
- `ca-canadiana`: use the `/search/browsable?q0.0=` URL; `/search?q=` silently ignores the term.

## Blocked for automation (the user can try in their own browser)

`us-mo-death-certificates`, `us-ny-nyc-vital` (possibly a geoblock from Poland), `us-il-state-archives`,
`us-oh-death-certificates`, `ca-lac`, `ca-nb-vital`, `ca-automated-genealogy`. Refused curl only, browser not
tried: `us-idnc`, `us-nys-historic-newspapers`, `us-catholic-cemeteries-chicago`. Never work round a bot check.

## Traps

- Surnames change: feminine endings dropped or kept, `w` to `v`, `ł` to `l`, `sz` to `sh`, clipped or translated
  names. Search stems and soundex, and check the parish spelling.
- Given names are anglicised (Wojciech to Albert or George, Stanisław to Stanley); search surname plus place.
- Birthplace in US records is usually a country or partition ("Russia", "Austria", "Germany Poland"), and the
  informant on a death certificate may guess. Prefer what the person stated themselves.
- A missing hit in a volunteer or OCR index proves nothing. Log coverage with the result.
- Indexes are leads: open the image or order the record before marking a fact proven.
- Recent records name living people: keep those reduced as the project privacy rule requires.

## The way back to a Polish village

In rough order of usefulness (record contents are background unless an id says otherwise).
1. Polish parish marriage in America: often names each spouse's home parish (`us-pgsa-chicago-marriages`,
   `us-pgsny-databases`, then the parish register or diocesan archive).
2. Naturalisation after September 1906: petition and declaration give town of birth, birth date, spouse,
   children and arrival. Find them via `us-familysearch`, `us-ancestry`, or the county court or NARA
   (`us-nara-catalog`).
3. Passenger manifest (`us-ellis-arrivals`): last residence; from about 1907 also the nearest relative left
   behind and, on the same manifest, birthplace.
4. Draft cards: the 1917-1918 and 1942 registrations sometimes give the town of birth.
5. SS-5, the Social Security application: the person's own statement of birthplace and both parents' names.
   It is ordered from the Social Security Administration for a fee, for deceased people. The free Social Security
   Death Index (in `us-familysearch`) gives only dates and last residence, and is where to find the number.
6. Polish Army in France recruit papers (FamilySearch collection 3023813; paid copies from the Polish Museum of
   America): birth date, birthplace, next of kin.
7. Fraternal insurance claims (`us-pgsa-prcua-insurance`), obituaries in Polish newspapers
   (`us-pgsa-dc-deaths-1890`), headstones (`us-findagrave`).

For Canada: naturalisation files of 1915-1951 and passenger lists (`ca-lac`), provincial marriage and death
registrations (parents and birthplace, detail varies), and Polish parish registers.

After finding a village, identify its parish and partition before searching Polish records.

## Not tested

- No certificate image was opened on any site, and no paid or login site was searched.
- `us-wv-deaths` returned HTTP 522; `us-nara-catalog` is closed by robots.txt to automated clients.
- No working source was established for Pennsylvania, New Jersey, Massachusetts, Connecticut, Wisconsin,
  Indiana, Maryland, Texas, Ontario, Alberta, Prince Edward Island or Newfoundland. Candidate state archive
  sites there are worth a WebSearch for the current database URL.
- Also untested: Steve Morse One-Step pages (site timed out), Canadian Headstones search, BAnQ, Castle Garden,
  1940 census site, Cleveland Necrology File, Arizona, Kentucky and California indexes, Reclaim The Records.
- Chronicling America and Internet Archive are automated by the newspaper skill.
