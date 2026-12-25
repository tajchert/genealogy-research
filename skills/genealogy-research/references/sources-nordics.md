# Nordic record sources

Contents: how to use, Poles in the Nordics, Sweden, Denmark, Norway, Finland, Iceland, back to Poland, not tested.

Checked December 2026. Entry details (URLs, filters, access) are in `../assets/sources/nordics.json`; ids below
refer to it. Read them with `scripts/record_sources.py`. "Robots closed" means do not fetch: give the user the link.

Registration-history lines marked (background) are general knowledge, NOT checked for this guide; confirm before
citing them as fact.

## Poles in the Nordics: search first

1. `se-riksarkivet-births` by `fathers_name` and `mothers_name`, no other filter.
2. `no-fanger` (nationality Polen) and `no-krigsseilerregisteret` (nationality pl) for 1939-45.
3. `dk-ddd-census` county Maribo for Polish beet workers on Lolland-Falster (about 1893-1930).
4. `se-svenskagravar`, `is-gardur` for post-war arrivals and their relatives.
5. `no-nb-newspapers` for any mention in Norway.

## Sweden

Registration (background): the state church kept births, marriages, deaths and household examination rolls until
1991; other faiths appear in their own registers or in civil notes. Swedish, older entries partly Latin.
Recent records are closed.

Order: `se-riksarkivet-births`, `se-riksarkivet-marriages`, `se-riksarkivet-records`, `se-svenskagravar`,
`se-riksarkivet-site` (manual), `se-arkivdigital` (paid), `se-emiweb` (paid), `se-tidningar-kb`.

Fast queries:
- The indexed births are mostly Skåne and Blekinge. Zero elsewhere means "not indexed", not "not born".
- Births have no child-surname filter: search the parents. Stored as "Surname, Given".
- w and v are folded, ö and o are not: repeat with each spelling (Lindstrom 4, Lindström 1948).
- Marriage `county` needs the full "... län" form; `parish` must match exactly.
- To read a parish volume: `se-riksarkivet-records` with "<parish> husförhörslängder" and
  `only_digitised_materials=true`, then the IIIF manifest and images at lbiiif.riksarkivet.se.

Traps:
- Births stop at 1929; marriages after 1920 are few.
- The open API did not find the censuses (folkräkningar); they are on the robots-closed web site.

## Denmark (incl. Faroes, Greenland, Schleswig)

Registration (background): parish registers kept by the state church are the main birth, marriage and death record
in most of Denmark; North Schleswig (German 1864-1920) used German civil registry offices, so search German
Standesamt sources there. Faroes and Greenland kept parish registers. Danish, German in Schleswig.

Order: `dk-ddd-census`, `dk-kbharkiv` (Copenhagen), `dk-rigsarkivet` (parish scans, manual), `dk-link-lives`,
`dk-danishfamilysearch`, `dk-gravsten`, `is-timarit` for Faroese and Greenlandic papers.

Fast queries (`dk-ddd-census`):
- County is compulsory; leave herred and parish empty (`alle` caused HTTP 500).
- Polish names are often misspelled: search the given name (Stanisl, Marianna) or the ending `ska`.
- Three characters minimum, substring match. Do not send `%` or `_`.
- Wait 30 s between requests. The server was slow or failing late in testing; retry later.
- Lolland and Falster are county Maribo.

Traps: transcriptions are incomplete per year and county; women appear under maiden or garbled surnames.
No online name list of the Polish workers' residence books (opholdsbøger) was found by web search; ask the
Lolland-Falster local archive. The Polish barrack museum (Polakkasernen, Tågerup) covers these workers.

## Norway

Registration (background): state-church parish books are the main source through the 19th and most of the 20th
century; dissenter and civil registers cover others. Norwegian; Sami and Kven names vary.

Order: `no-digitalarkivet` (robots closed, user only: the key source), `no-histreg`, `no-nb-newspapers`,
`no-fanger`, `no-krigsseilerregisteret`, `no-slektogdata-graves` (user only).

Fast queries:
- `no-nb-newspapers`: quote the full name; add `filter=date:[...]` or county. Snippets contain only the hit word,
  so read the ALTO page text for context. Page images of restricted titles are not viewable.
- `no-krigsseilerregisteret`: fuzzy, so check every name; filter years yourself.
- `no-fanger`: typo tolerant; `nationalities:Polen` lists every Pole. Records link to Digitalarkivet scans.

Trap: the fanger.no key is the one its own page sends; if it stops working, use the site URL.

## Finland (incl. Åland)

Registration (background): Lutheran and Orthodox parishes kept the registers; civil population registers came in
the 20th century for people outside those churches. Church records are in Swedish, later Finnish; Orthodox and
Russian-era material may be in Russian. Åland is Swedish-speaking.

Order: `fi-hiski` (robots closed, user only), `fi-sshy` and `fi-astia` (scans, user), `fi-warsampo` (war dead),
`fi-digi` (newspapers).

Fast queries:
- `fi-warsampo`: labels are "Surname, Given", so `STRSTARTS(STR(?l),"Virtanen,")` is exact-surname search.
- Older rural names are patronymics or farm names: search parish plus given name, not only surname.
- `fi-digi`: 1821 onwards seen; it has an open JSON search (checked Dec 2026; `record_sources.py --show fi-digi`).

## Iceland

Registration (background): parish registers and censuses; people use patronymics, not surnames.

Order: `is-gardur` (open API), `is-manntal` (censuses, robots closed), `is-timarit` (CAPTCHA for scripts),
`is-islendingabok` (login).

Fast queries: search given name plus patronymic with Icelandic letters. Rows include national ID numbers: never
store or repeat them, and report deceased people only.

## Back to a Polish village

- Swedish birth detail (`_links.self` on a `se-riksarkivet-births` hit): the note can give the parents'
  birthplaces, for example "Fadern är från Jaroslau i Galizien". Also try `text=Galizien` on
  `se-riksarkivet-records`.
- Danish census (`dk-ddd-census`): `Fødested` is often only "Polen". Use the parish and year to find the marriage
  or child's baptism in the Danish parish register, which is where a village is more likely (not tested).
- Norway: `no-fanger` and `no-krigsseilerregisteret` give full birth date; then search Polish birth indexes by
  date and surname. Church-book marriage entries for foreigners may name a birthplace (not tested).
- Copenhagen: police register cards record birthplace of adult residents (`dk-kbharkiv`; not searched in testing).

## Added in the second pass (Checked December 2026)
- Poles who worked in Denmark: `dk-immibas` first (beet workers, residence books; origin country, birth date, farm).
- Emigration through Copenhagen 1868-1920: `dk-emigrant-protocols` (birthplace and last residence filters).
- Danish newspapers: `dk-mediestream` (user only: robots.txt closes it to scripts, checked Dec 2026). Stockholm graves: `se-hittagraven-stockholm` (browser).
- Still down from the test machine: Link-Lives, DanishFamilySearch, sa.dk, Astia, DDSS, Rotemansarkivet.
- Copenhagen City Archives pages are behind a bot check; their open API gives no name search that we found.

## Not tested or blocked

- Robots closed, never fetched: Digitalarkivet, sok.riksarkivet.se, HisKi, manntal.is.
- Blocked to scripts: `is-timarit` (CAPTCHA), `no-slektogdata-graves` (403).
- Timed out: link-lives.dk, sa.dk, astia.narc.fi, danishfamilysearch.com; also DDSS (ddss.nu) and the Finnish war
  dead site at kronos.narc.fi, which have no entry.
- `no-histreg`, `se-tidningar-kb`: searches returned nothing in the automated browser, even for common names.
- Not looked at: Danish emigration database, Mediestream, Danish war databases, Dansk Vestindien, POPUM, Rötter,
  Swedish Death Index, rotemansarkivet, Lokalhistoriewiki, Finnish Institute of Migration, Geni.
- norwayheritage.com: the passenger name search is `no-norwayheritage`, in the worldwide data file.
