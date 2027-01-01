Contents: how to use · Australia · New Zealand · South Africa and Namibia · Israel and Palestine · wartime Poles
(Iran, India, Africa, Lebanon) · China (Harbin) · fast-query tricks · traps · back to a Polish village · not tested

Checked December 2026. Ids refer to `assets/sources/oceania-africa-asia.json`. Lines marked (background) are general
knowledge that was not checked on a live page.

## How to use
- Start with the name-searchable APIs; they cost one request. Then browser sources, then hand links to the user.
- Deceased people only. Cemetery and war lists contain recent births and deaths: report nothing about the living.
- Newspapers are already covered by the `trove` and `paperspast` automation; JPress covers Jewish papers.

## Australia
Registration (background): civil registration is run by each state, starting 1841 (Tasmania 1838, WA 1841, SA 1842,
Victoria 1853, NSW 1856, Queensland 1856); before that only church registers. English. Post-war Polish displaced
persons (1947-1954) have federal files at the National Archives; no nationwide BMD index exists.

Search first:
1. `au-prov-api` (Victoria: passengers, wills, probate, inquests)
2. `au-adelaide-cemeteries`, `au-gmct-melbourne` (JSON, exact birth and death dates)
3. `au-sa-genealogysa` (SA hit counts), `au-qld-qsa-opendata` (Queensland naturalisations, immigrants)
4. `au-dva-ww2-nominal-roll` (birth place and next of kin), `au-awm-people`, `world-cwgc`
5. In the browser: `au-austcemindex` (all states), `au-ryerson` (death notices)
6. By hand: `au-naa-recordsearch` (key for Polish migrants), `au-nsw-bdm`, `au-tas-names-index`,
   `au-brisbane-cemeteries`, `au-rookwood-mmp`, `au-wa-pioneers`

Not covered by an entry: Victorian and Queensland BDM certificate sites (Queensland answered 403 to curl, Victoria
did not connect; neither was tried in the browser), NT and ACT indexes, Perth cemeteries (the board's public name
search is said to cover renewal areas only), State Records NSW, State Records Office of WA.

## New Zealand
Registration (background): births and deaths compulsory for Europeans from 1848, marriages recorded from the 1850s,
Maori later. English and Maori.

Search first:
1. `nz-bdm-historical` (browser; the national index, the best single source)
2. `nz-christchurch-cemeteries` (http); other councils run their own searches (Dunedin and Auckland blocked curl)
3. `nz-cenotaph` (browser), `world-cwgc`
4. `nz-digitalnz-api` for photos, papers and finding aids; `nz-archives-collections` by hand
Pahiatua children (733 Polish orphans, 1944, background): try `nz-cenotaph`, `nz-bdm-historical`,
`world-polish-exiles-lists` and Papers Past. No name list was tested.

## South Africa and Namibia
Registration (background): civil registration is late and patchy (Cape and Natal from the 1800s for Europeans); church
registers and deceased estate files do most of the work. English, Afrikaans, German in Namibia. No free civil BMD
index was found or tested.

Search first:
1. `za-naairs` for estate files (parents, birth place), by hand
2. `za-eggsa-graves` for gravestones, baptisms and passenger lists
3. `world-familysearch` (free account) for registers and estate files
Jewish migrants from Lithuania and Poland: see the Jewish sources in the eastern-Europe files (background).
Namibia: German-era records overlap with German sources; nothing specific was tested.

## Israel and Palestine
Registration (background): Ottoman and then British Mandate registration; personal status is kept by religious courts.
Hebrew, Arabic, English. Surnames were often Hebraised: search both the old and new form.

Search first:
1. `il-gravez`, `il-billiongraves` (by hand; both behind Cloudflare)
2. `il-igra-aid` (free login; Mandate-era records)
3. `world-cwgc` for war graves; `world-polish-exiles-lists` military graves for Anders Army soldiers
Already automated elsewhere: JPress (newspapers); Yad Vashem is in the eastern-Europe catalogue.
Not tested: Jerusalem and Tel Aviv burial societies, Mount of Olives (the guessed address led to an unrelated City of
David page), Israel State Archives and Izkor (both answered 403 to curl only).

## Wartime Poles: Iran, India, East Africa, Lebanon
About 115,000 Poles left the USSR in 1942 through Iran; civilians went on to East and southern Africa (Tengeru,
Masindi, Koja and others), India (Balachadi, Valivade), Lebanon, New Zealand and Mexico (background).

Search first:
1. `world-polish-exiles-lists`: Nairobi Red Cross list 1943, India lists, Balachadi list, graves lists
2. `world-cwgc` and `au-dva-ww2-nominal-roll` / `nz-cenotaph` for later military service
3. `in-fibis-database` for Britons and Europeans in India before 1947, not for the Polish camps
Kresy-Siberia (kresy-siberia.org/won/) has a "Wall of Tribute"; its search was not tested. Its name lists are:
`int-kresy-siberia-lists` (families evacuated in August 1942, surnames A-M; Teheran; Africa).
Cemeteries at Tehran (Dulab), Tengeru, Kolhapur and Beirut have published lists elsewhere (background, not tested).
Also ask the Polish Institute and Sikorski Museum, and the UK Ministry of Defence for army files (background).

## China (Harbin)
No online name list was found or tested. Poles came with the Chinese Eastern Railway from 1898 and most left by 1949
(background). Try Polish state archives, the Russian-language emigre card files and `world-familysearch`.

## Fast-query tricks learned by testing
- `au-prov-api`: `--given`, `--from`/`--to` and `--year` work (dates are of the record, not of birth). Run
  `facet=true&facet.field=series_id` first, then add `AND series_id:N` to the URL. Wildcards work.
  Diacritics are not folded: `text:Lukasz` gave 5 hits, the Polish spelling 0.
- `au-qld-qsa-opendata`: `q=Kowal:*&plain=false` is a prefix search; `q` searches every column, not only the surname;
  rows carry a direct image download link.
- `au-adelaide-cemeteries` and `au-gmct-melbourne`: short stems match many names (Kowal), so use it for variant
  spellings, then cut with a death-year range (`--from`/`--to`; `--fetch au-gmct-melbourne` cannot send dates and
  reads only the first 50 rows).
- `au-dva-ww2-nominal-roll`: keep every parameter in the advanced URL. `nokLastName` finds relatives. A common
  surname returns every row at once: add `--given`.
- `au-awm-people`: `--fetch` lists the Roll of Honour only (20 per page, `--page`). Few requests: it answers 429.
- `nz-christchurch-cemeteries`: one year is `--from Y --to Y`; a single end of the range is ignored by the site.
- `world-cwgc`: "Download all results" gives the whole list instead of paging.
- `nz-bdm-historical`: a family name and a from date are required; 30 rows per page.
- `nz-cenotaph`: the address `search?n=NAME` works directly.

## Traps
- Surname searches in NZ BDM also return people who had the name at birth, so other surnames appear.
- Christchurch and Adelaide match "contains", so a short surname also finds double and longer names.
- Feminine surname forms are separate everywhere: search both (Kowalski and Kowalska).
- DVA's simple JSON search and detail page later returned an HTML error page after first working. Retry later.
- Ryerson and austcemindex answer curl with 429. Use the browser, one search at a time; do not retry in a loop.
- Anglicised or shortened surnames are common after arrival (Kowalski to Kovalsky or Koval): search variants.
- A migrant's "place of birth" in Australian files may be a German or Russian version of the Polish name.

## Getting back to a Polish village
1. Post-war migrants: `au-naa-recordsearch` selection and naturalisation files (birth town and date, background).
2. Wartime deportees: the detailed India list and graves lists in `world-polish-exiles-lists` (birth place,
   parents, last address).
3. Australian soldiers: `au-dva-ww2-nominal-roll` PlaceOfBirth.
4. Earlier migrants: Queensland naturalisations, Victorian wills and passenger lists (`au-prov-api`), South African
   estate files (`za-naairs`), Israeli Mandate naturalisations (`il-igra-aid`).
5. Death certificates usually name birthplace and parents (background); ordering them costs money.
Then continue with the Polish sources in the main skill.

## Not tested
- Entries with status `unverified` or `partial` had no real search. `blocked` ones show a bot wall.
- Year-range filters on `au-austcemindex` and `au-ryerson` were not tried.
- No certificate ordering, login or payment page was entered.
