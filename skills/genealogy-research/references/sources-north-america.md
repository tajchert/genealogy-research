# Record sources: USA and Canada

Contents: registration history; search order; fast queries; blocked sites; traps; the way back to a Polish village;
not tested.

Checked December 2026; entries and lines marked Jan 2027 were checked then. Entry details (URL, query, filters,
limits) are in `assets/sources/north-america.json`; ids below refer to it. Lines marked "(background)" are general knowledge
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
4. `us-nara-numident` (Social Security, free, deceased people): town of birth and both parents, including the
   mother's maiden name. Try it for anyone alive after 1936.
5. `us-nara-ship-arrivals`: a second, partial arrival index for passengers from the Russian Empire and
   Austria-Hungary (German file for Prussian Poles).
6. Naturalisation, New York and New Jersey courts: `us-ny-ggg-naturalizations`.
7. Files held by USCIS (1940 alien registration, A-Files, C-Files): `us-uscis-genealogy`, paid, ordered by the user.
- Jewish arrivals helped by HIAS (Jan 2027): YIVO holds the arrival cards 1909-c.1978 (RG 245.4.41, by
  appointment or by writing to the archive); HIAS also takes record requests (hias.org/who/records-search-requests/).

### Deaths and graves
1. Minnesota: `us-mn-deaths`, `us-mn-births` (JSON API, mother's maiden name searchable).
2. Michigan: `us-mi-michiganology`. Washington: `us-wa-digital-archives`.
3. New York City: `us-ny-ggg-nyc-vital` (births, marriages, deaths), `us-ny-nyc-marriage-index` (licences);
   New York State outside the city: `us-ny-state-death-index`, `us-ny-state-marriage-index-ia`.
4. New Jersey: `us-nj-death-index`; `us-nj-marriage-index-ia` (scanned books on Internet Archive, page by page).
5. Connecticut: `us-ct-genealogy-index`, `us-ct-deaths-data`. Missouri: `us-mo-birth-index`, `us-mo-death-index`
   (older certificates: `us-mo-death-certificates`, blocked).
6. Cleveland: `us-oh-cleveland-necrology`. Wisconsin before 1907: `us-wi-pre1907-vital`.
7. Pennsylvania: `us-pa-ancestry-pennsylvania` (residents), `us-pa-allegheny-marriages` (paid). Maryland:
   `us-md-vital-index`. Texas: `us-tx-death-indexes`. Cook County: `us-il-cook-genealogy` (paid).
8. Graves anywhere: `int-findagrave` (worldwide catalogue; manual, the user searches). Veterans:
   `us-va-gravelocator`.
9. Blocked, give the user the link: `us-il-state-archives`, `us-oh-death-certificates`, `us-ny-nyc-vital`,
   `us-ma-archives-vital`, `us-wv-deaths`.
- Jewish burials in Queens by burial society: `us-ny-mount-hebron`. Montefiore (montefiorecemetery.org/search/,
  name search answered in Jan 2027), New Montefiore and Wellwood have similar forms (last two not searched).
- Pennsylvania miners: `us-pa-mine-accidents` (injured as well as killed, 1899-1972; Poles often entered as Austrian or Russian).

### Canada
1. Manitoba: `ca-mb-vital`. Nova Scotia: `ca-ns-vital`.
2. British Columbia, Saskatchewan: `ca-bc-vital`, `ca-sk-vital` (did not connect; ask the user).
   Burials: `ca-mb-winnipeg-burials`, `ca-ab-calgary-cemeteries`, `ca-ab-edmonton-cemeteries`,
   `ca-on-mount-pleasant-group`, `ca-canadian-headstones`; `ca-sk-sgs-cemetery-index` finds the cemetery.
   Newfoundland: `ca-nl-ngb`.
3. New Brunswick: `ca-nb-vital`. Quebec parish lines: `ca-genealogie-quebec` (paid).
4. War dead: `ca-cvwm`. Books and periodicals: `ca-canadiana`.
5. Census, passenger lists, naturalisation: `ca-lac` (blocked for automation), or `us-familysearch`.
6. Post-war arrivals by name: `ca-pier21-passengers` (partial).
- Alberta (Jan 2027): the Provincial Archives (provincialarchives.alberta.ca) offers birth, marriage and death
  indexes as PDFs per surname letter; the one opened was a scan without a text layer, so page through it.
- Jewish immigrant aid files (JIAS): cjhn.ca answered 403 to a script; the user can search it.

## Fast queries learned by testing

- `us-mn-deaths` / `us-mn-births`: POST JSON; operator `=` exact, `*` pattern (`Kowal.*`), `$` soundex.
  Soundex is very wide (Kowalski: 170 exact, 4178 soundex), so add county or a year limit.
- `ca-mb-vital`: `Kowal*` finds spelling variants; soundex exists; 100 rows per page at most. `--year` is one year,
  `--to` that year or earlier.
- `ca-ns-vital`: always send at least one of the birth, marriage, death flags, otherwise it says "No records found".
  `Kowal` (contains) 60 rows, `LastS` starts-with 41, `<>` exact 12.
- `us-pgsny-databases`: substring search; `Kowalsk` catches -ski and -ska. Father and mother columns are
  searchable. Nonce first, then POST. Crawl delay 10 s.
- `us-pgsa-*`: one GET, all hits on one page; "match first letters" works, typed wildcards returned nothing. Run -ski
  and -ska separately; diacritics are folded.
- `us-ellis-arrivals`: add `residence_place`; "Warsaw" also matched "Warschau". Only 2000 hits are shown,
  so narrow by arrival years or residence (Kowalski: 18,572 hits).
- `us-nara-aad`: request the same URL twice with cookies; the first answer is only "Please Wait".
- `us-census-1950`: machine-read names are noisy; search surname only, narrow by state and county.
- Reclaim The Records sites (`us-ny-nyc-marriage-index`, `us-nj-death-index`, `us-ct-genealogy-index`,
  `us-mo-birth-index`, `us-mo-death-index`): the best free US indexes tested. One Solr GET returns JSON;
  `X*`, `X~` and `record_surnames_bmpm:` work; `Wiśniewski` and `Wisniewski` count the same (NYC),
  but -ski and -ska are separate (use `Kowalsk*`). Some dates are garbled (NJ rows "before 1850").
- `ca-ab-calgary-cemeteries`, `ca-mb-winnipeg-burials`: SQL-like open data queries; also search maiden names.
- `us-va-gravelocator`: `--fetch` matches the surname exactly; for feminine and truncated forms use "begins with"
  (`lastNameOpt=2`) on the site.
- `ca-canadiana`: use the `/search/browsable?q0.0=` URL; `/search?q=` silently ignores the term.

## Blocked for automation (the user can try in their own browser)

`us-mo-death-certificates`, `us-ny-nyc-vital` (possibly a geoblock from Poland), `us-il-state-archives`,
`us-oh-death-certificates`, `us-ma-archives-vital`, `us-mke-catholic-cemeteries`, `us-in-hoosier-chronicles`,
`ca-lac` (its Ukrainian and Russian Empire immigrant databases too), `ca-nb-vital`, `ca-automated-genealogy`.
Refused curl only, browser not tried: `us-idnc`, `us-nys-historic-newspapers`, `us-catholic-cemeteries-chicago`.
Never work round a bot check.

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
   Search `us-nara-numident` first (free abstract). If the person is not there, order the SS-5 copy from the
   Social Security Administration for a fee; the Social Security Death Index (in `us-familysearch`) gives the number.
6. Polish Army in France recruit papers (FamilySearch collection 3023813; paid copies from the Polish Museum of
   America): birth date, birthplace, next of kin.
7. Fraternal insurance claims (`us-pgsa-prcua-insurance`), obituaries in Polish newspapers
   (`us-pgsa-dc-deaths-1890`), headstones (`int-findagrave`, manual).

For Canada: naturalisation files of 1915-1951 and passenger lists (`ca-lac`), provincial marriage and death
registrations (parents and birthplace, detail varies), and Polish parish registers.

After finding a village, identify its parish and partition before searching Polish records.

## Not tested

- No certificate image was opened on any site, and no paid or login site was searched.
- `us-wv-deaths` returned HTTP 522; `us-nara-catalog` is closed by robots.txt to automated clients.
- Entries marked partial or unverified were not searched: Pennsylvania, New Jersey State Archives (did not
  connect), Texas, Maryland surname pages, Mount Pleasant Group, Canadian Headstones (filter did not return),
  Saskatchewan and Newfoundland.
- No source established for: Philadelphia, a coal-region Polish cemetery index, Indiana (hosts blocked or did
  not connect), Prince Edward Island, BAnQ, Arizona, Kentucky, California.
- newyorkmarriageindex.com and newjerseymarriageindex.com were not working search sites.
- Also untested: Steve Morse One-Step pages (site timed out), Castle Garden, 1940 census site.
- Chronicling America and Internet Archive are automated by the newspaper skill.
