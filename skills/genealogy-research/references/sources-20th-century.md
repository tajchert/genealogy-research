# 20th century: resettlement, recent records, cemeteries

Contents: 1. First question: family papers · 2. How did they get there? (post-1945 decision tree) ·
3. Records under 100/80 years (USC) · 4. Church records after 1945 · 5. Cemetery and grave sources ·
6. War, repression and military · 7. Access rules by country ·
8. Tactics for 20th-century gaps

## 1. First question: family papers

Ask before searching, every time: evacuation/repatriation card (karta ewakuacyjna), birth and marriage
certificates (odpisy), military booklets, settler land grants, Sybirak or combatant papers, emigration
passports, prayer cards and grave photos. One document often names the pre-war village that no
database will give you. Papers arrived? `reading-records.md` → Family papers.

## 2. How did they get there? (families in western and northern Poland after 1945)

Decide the migration path before choosing sources — each leaves different records:

| Path | Clues | Where to look |
|---|---|---|
| **Repatriation from the Kresy** (1944–46; second wave 1955–59) | Born in today's Ukraine/Belarus/Lithuania; Roman Catholic; evacuation card | **Lower Silesia: search the 1.5 million names of `pl-stg-pur` first**; elsewhere the PUR (State Repatriation Office) district fonds in the regional State Archive (transport and registration lists); pre-war civil/church books from the lost territories at the Warsaw civil registry (Archiwum Akt Zabużańskich) under 100/80-year rules; older books in AGAD, Polish diocesan archives (some parish books were carried west by priests), Lviv/Vilnius/Grodno archives (sources-east.md) |
| **Akcja Wisła** (1947) | Greek Catholic or Orthodox names (Teodor, Pelagia, Anastazja), Ukrainian Catholic graves abroad, family from Podkarpacie / Lublin / Przemyśl / Lemko region, destination Lower Silesia (e.g. Legnica area), Olsztyn, Szczecin, Gdańsk, Poznań regions | Transport and resettlement files in State Archives (PUR and voivodeship/county administration fonds); IPN name lists by destination (`pl-ipn-akcja-wisla`); Central Military Archive (CAW) files of Operational Group "Wisła"; home-parish **Greek Catholic** books (AP Przemyśl, AGAD, diocesan archives). After resettlement many families appear as Roman Catholic or Orthodox, sometimes with altered surname spelling |
| **Ukrainians moved from Poland to the Ukrainian SSR** (1944–46) | Ukrainian relatives who "went to Russia"; home village in Podkarpacie, Lublin or Lemko region | State Archive of Lviv Oblast, fond R-3229: lists of families and trains, property descriptions by gmina and village (`ua-dalo-r3229`; inventory online, files by order). The Ukrainian Interior Ministry archive has put deportation files online at mvs.gov.ua (browser; scripts get 403, content not checked, Jan 2027) |
| **Germans who left** Silesia, Pomerania, Prussia (1945-50) | German relatives of a family that stayed | Heimatortskartei, by home village (`de-heimatortskartei`). The archive takes only urgent requests until 1 January 2028 |
| **Voluntary settlers** from central/southern Poland | Same rite and region as relatives who stayed behind | Gmina residence registers, settler land grants (akty nadania), land registers (księgi wieczyste), the settler's home parish |
| **Returnees (reemigranci)** from France, Belgium, Germany (1946–48), Yugoslavia, Bosnia | Children born in France/Belgium; father a miner; Wałbrzych/Lower Silesian mines | Destination-country records (sources-france.md), repatriation lists, mining company files |
| **Deportees and soldiers returning** (Sybiraki, Anders Army, Polish Armed Forces in the West) | Gaps 1940–46 | Indeks Represjonowanych, Sybiraków Union branches, CAW (`sources-poland-military.md`), UK records for the Polish Armed Forces in the West (check the current request procedure) |

Don't assume "repatriated from the Kresy" just because the family lived in the Recovered Territories:
check where the earliest known record actually places them (Drohojów near Przemyśl stayed in Poland,
which points to Akcja Wisła or voluntary settlement, not repatriation).

## 3. Records under 100/80 years (civil registry, USC)

- Births younger than 100 years and marriages/deaths younger than 80 years are kept by the USC.
  Run `record_access.py --country PL --type B|M|D --year YYYY` to check.
- Who may get a full copy (odpis zupełny): the person, spouse, ascendants, descendants, siblings, and
  anyone with a legal interest. The user applies online (gov.pl / ePUAP / mObywatel) or at any USC; acts
  already migrated to the electronic register (RSC) can be issued by any USC, older paper books via the
  USC that keeps them.
- Pre-war books from the former eastern territories: Warsaw civil registry (Archiwum Akt Zabużańskich).
- Draft the request (Polish) for the user; never submit it for them. Give a field-by-field plan for gov.pl →
  "Uzyskaj odpis aktu stanu cywilnego": act type, **odpis zupełny** (33 zł; skrócony 22 zł; small online fee —
  Dec 2026), person, date, place, USC, relationship ("zstępny"), purpose, delivery (Mój GOV). Old paper acts
  must be migrated first, which takes weeks.
- **Collateral relatives** (an ancestor's siblings) are not "descendants": the user cannot get their full
  copies as of right. Ask that line's own descendants, or rely on graves/obituaries (Probable). Say this
  before drafting requests.
- Records crossing the threshold this year (e.g. 1945 deaths/marriages in 2026) are often still at the USC
  for 1–2 years: ask both the State Archive and the USC.
- Railway, post and mine employees: personal files are mostly in the directorate's or company's fonds in a State Archive; the PKP company
  archive holds only 1945-2000. Fonds and who answers: `sources-poland-occupations.md`.

## 4. Church records after 1945

- Post-war parish books stay in the parish. A baptism certificate from the parish carries marginal
  notes (marriage, sometimes death).
- **Church marriage files** (protokół przedślubny / akta małżeńskie) in the parish of marriage name each
  spouse's baptism parish and parents — often the bridge back to the pre-war home parish.
- Children's baptism books in the settlement parish give the parents' origin.
- Parishes and diocesan archives answer letters; a donation is customary.

## 5. Cemetery and grave sources

Often the only open source for deaths under 80 years; rate as derivative (Probable) — dates on stones
and in locators contain errors.

- **grobonet.com** — national search plus local subdomains, e.g. `siedlce.grobonet.com/wyszukiwarka/wyniki?name=`;
  whole family graves with exact dates. Query: `record_sources.py --show pl-grobonet` (checked Dec 2026); CAPTCHA after bursts, then hand over to the user.
- **Municipal and parish locators**: Warsaw by script (`record_sources.py --fetch pl-cmentarze-warszawa`, full dates); many
  parishes have their own (`pl-polskie-cmentarze`, browser). Search the surname alone, male and female forms. Also Find a Grave,
  BillionGraves.
- **A "ważny do" (paid until) year** near or past: tell the user. The grave can be reused, and the cemetery or parish office
  may know who pays.
- War graves and victims: national war-graves registers, IPN databases (Katyń list, veterans' graves).
- Surname distribution (nazwiska-polskie.pl) as a weak origin heuristic.
- Coverage seen: grobonet Siedlce covers three cemeteries incl. Cmentarz Centralny with plaque photos; family
  graves list in-laws and siblings (useful for collaterals). Not covered: Kazimierz Dolny, Wąwolnica; Lublin
  Lipowa has no online search. A plaque's birth date matching an act is a good third identifier.

## 6. War, repression and military

- Indeks Represjonowanych (`indeksrepresjonowanych.pl`), straty.pl, zbrodniawolynska.pl, Arolsen,
  Pamyat Naroda / OBD Memorial — see `sources-east.md`, and `search-other-sites.md` for how to query them.
- They also identify families: straty.pl gives parents incl. the mother's maiden name, IPN descriptions of Gestapo files
  parents and sometimes siblings.
  Search straty.pl by birth village too: a sibling's or child's card can give the mother's maiden name.
- Warsaw 1944: `pl-1944-biogramy` (insurgents, with parents) and `pl-1944-cywile` (civilians, with job and address). Children's camp in Łódź:
  `pl-muzeum-dzieci-polskich`.
- Military settlers and farm owners in the interwar east: `pl-kresy-stankiewicz`. Evacuated from the USSR in 1942: `int-kresy-siberia-lists`.
- Cite what you read ("IPN inventory, description of <ref>", not "the file"). Don't turn the last known camp into the place
  of death.
- IPN: a request about a deceased relative's files needs a handwritten signature (send by post). Only
  "osoba najbliższa" qualifies; others add IPN's declaration form for that case. The IPN inventory often
  returns unrelated families with the same German-origin surname — a surname match alone is not kinship.
- Indeks Represjonowanych detail pages carry archive codes — decode them for the user (sources-east.md).
- **Soldiers, officers, decorated or independence activists**: Central Military Archive (CAW, now WBH), a free database and
  scanned cards with birth date, birthplace and parents: `sources-poland-military.md`.
- Polish underground (AK) soldiers: IPN, the Warsaw Rising Museum biographies, local rosters; some in WBH.
- Prisoners of war: the museum at Łambinowice takes written queries (cmjw.pl/en/zbiory/kwerendy: name, birth date and place).
- Soviet sentences: the IPN inventory also describes copies of official replies about them. Search for the sentence or the reply, not only the person.

## 7. Access rules by country (summary — `record_access.py` encodes them)

| Country | Births | Marriages | Deaths | Older records |
|---|---|---|---|---|
| Poland | 100 years at USC | 80 years | 80 years | State Archives, open to all |
| France | 75 years restricted | 75 years | communicable at once (copie intégrale from the mairie) | Archives départementales |
| Germany | 110 years at the Standesamt | 80 years | 30 years | Stadt-/Kreis-/Landesarchiv |

Under the threshold the person (or a relative) requests the copy; above it the record is archival.

## 8. Tactics for 20th-century gaps

- **A spouse's or sibling's act brackets a death**: a widow's death act says "wdowa" or "żona"; a declarant
  who signs a death act was alive that day (a sister reporting her brother's death in 1940).
- **Family-grave composition** is evidence: who is in it and who is not. Stone dates are derivative — when
  act and stone differ, the act wins and the stone goes in a note; a stone name can settle an identity (stone
  "Anna" vs death act "Marianna", same date).
- **Annotations on old birth acts** (USC notes of later marriage or death, even decades later) give dates for people
  under privacy limits.
- **Alegaty / pre-marriage papers** survive where the marriage register is not online; an extract annotated
  with the marriage act number proves the marriage indirectly.
- **First letter to newly found relatives**: how you are related and how sure that is, something you give them, a few concrete
  questions, a request for phone photos or copies (not originals), a promise about publishing that you will keep. No private data
  about others.
- **Oral history**: first try to answer each question online; ask only what needs memory or private papers. Prepare 4–6 concrete questions for the oldest living relative (origin stories, where and
  when someone died, captioned photos, documents such as insurgent or railway papers, correct maiden names).
  Open questions, show photos, record if allowed. One answer in a real project fixed a garbled maiden name
  and opened a whole new line. For follow-ups, send a short numbered list of closed questions, each naming the
  answer sought ("Was X's mother née Y or Z?", "What does the back of the photo say?"), and keep unanswered ones
  in `todo`. Papers a relative digs out (a death notice, a grave photo) beat memories: one bundle settled a
  death that family accounts put in three different years. Handling accounts and legends:
  `methodology-special-cases.md` → family legends.
