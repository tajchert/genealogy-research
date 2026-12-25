# Reading the records

Contents: which file next · formats by partition and era · dates · why the tree differs · ages and names · transcription
checklist · reading rules · indexes, margins, alegaty · places and denomination.

**Read next, only for the language on the page:** `reading-latin.md` · `reading-polish.md` · `reading-russian.md` ·
`reading-german.md` (vocabulary, months, occupations, act templates, book layout).

## Formats by partition and era

| Period / area | Kept by | Language & format | Where now |
|---|---|---|---|
| Before 1808, all lands | Parish | Latin, free-text or simple columns; early books sparse (deaths often missing before the 1631 Piotrków ritual made them compulsory) | Parish / diocesan archive; FamilySearch microfilm |
| Duchy of Warsaw 1808–1825 | Civil registrar (often the parish priest) | Polish narrative acts (Napoleonic model) | State Archives (duplicates) → szukajwarchiwach |
| Congress Poland 1826–1867 | Parish as civil-religious registry | Polish narrative acts "Działo się…" | Duplicates in State Archives; originals in parishes |
| Congress Poland 1868–~1917 | Same | **Russian**, same narrative structure; Julian + Gregorian dates | Same |
| Interwar & after (former Russian part) | Parish (civil-religious) until 1945 | Polish | State Archives if >100/80 years |
| Prussian partition, church | Parish | Latin (Catholic), German (Lutheran); columns | Parish / diocesan archive; EZA Berlin / Archion; some lost |
| Prussia, from 1 Oct 1874 (whole German Empire 1876) | **Standesamt** (civil office) | German, printed forms, Kurrent/Sütterlin handwriting | State Archives or USC |
| Galicia (Austrian), from 1784 | Parish | Latin, **tabular** (columns for house no., name, religion, sex, legitimacy, parents, godparents) — easiest to read; later Polish | Parishes, diocesan archives; East Galicia duplicates in AGAD / Lviv |
| Greek Catholic | Parish | Latin, Ukrainian or Polish | Przemyśl (AP), AGAD, Lviv |
| Jewish | Civil registration district | Polish/Russian narrative (Congress Poland), German (Prussia), tabular Polish/German (Galicia) | State Archives, AGAD |

Marriage acts name bride and groom with age, birthplace, residence, both sets of parents (and whether they are living),
banns dates and witnesses. Death acts: two declarants (often relatives, so note them), the deceased's age, parents (for
children and young adults), surviving spouse.

## Dates

- **Russian-partition double dates** (e.g. "1/13 stycznia 1870"): first is Julian, second Gregorian.
  Difference 12 days in the 19th century, 13 from March 1900. Record the Gregorian date.
- Narrative acts give the *registration* date first, then the birth date ("wczoraj", "dnia dzisiejszego",
  "onegdaj" = day before yesterday). Don't confuse them.

## Why the tree differs (check before calling it wrong)

- Registration date taken instead of event date.
- Julian date taken as Gregorian, or 12 vs 13 days applied in the wrong century.
- Number-word misreads (13/30, 12/20; look-alikes in the language file). Read the word, not the digits.
- Baptism or late registration (father away, registered months later) taken as birth.
- Grave plaque / database vs act (±1 day, age off by one, birth year computed from age).
- A death registered in the home-town book though it happened in another parish's village ("z miasta X
  pochodzący", died in a village of the neighbouring parish).

## Ages and names

- Ages at death are often rounded or wrong by 5–10 years for adults; at marriage usually within 1–3;
  children's ages at death (years, months, days) are reliable. Express derived birth years as ranges.
- Status and occupation words help distinguish same-named men.
- Children were often named for the saint of the birth/baptism day, and for grandparents: a strong hint, not proof.
- Surnames copied from acts in the genitive plural must go back to the nominative: "z Nowakowskich" →
  Nowakowska, "z Kowalskich" → Kowalska, "z Wróblów" / Вробловна → Wróbel (Wróblówna). Trees often store the
  genitive as the surname.

## Transcription checklist (per record)

```
Source: <archive>, <fonds/parish>, <book: type + year>, act <no.>, scan <no.>, <URL>
Record type / date of record / date of event (Gregorian):
Principal(s): name, age, residence, birthplace, status/occupation
Father: name, age, occupation, living/deceased
Mother: given name, maiden name, age, living/deceased
Spouse (marriage): …; their parents …
Godparents / witnesses / declarants (with ages, residences, relationships if stated):
House number:
Marginal notes:
Language and anything uncertain (mark [?] or give alternatives):
```
Always give the user both a faithful transcription (original language, spelling as written) and an
English summary. Mark illegible parts instead of guessing.

- **Confirm you are on the right act** first: act number, year and page header against the index or
  locator. Then transcribe literally; normalising spellings and matching to a person come afterwards.
- **Full page as well as the crop.** Save both and cite the scan number. An age read as "40" on a crop was
  "49" on the full page. For a decisive letter or numeral, compare the same writer's hand elsewhere on the
  page (his "l" vs "h", his 4 vs 9).
- **Calibrate before reading an absence.** Before concluding anything from a missing word (no "deceased"
  beside a parent, no "widow"), check another act in the same register for whether this clerk wrote it at all.
- **OCR is for print only.** Handwriting is read from the image; identity-critical fields get a blind second
  reading (`model-choice.md`). Even on print, check OCR numbers, ages and place names against the image: an
  OCR hit put a business in the wrong town, and an OCR number differed from the page.

## Indexes, margins, alegaty

- Find an act fast: read the index under the letter, then estimate the scan from the act number by
  ratio ("act 265 on scan 100 → act 290 ≈ scan 109"); signatures above the next "№" end the previous act.
- **Marginal notes** on baptisms record later marriages even far away (e.g. Moscow, 1914), deaths and
  civil-registry annotations — always read and transcribe them (rotate the image if vertical). Read the
  whole note and work out **whose** event it records before using it: a helper took a note giving the
  parents' marriage and the mother's death as the child's own birth date.
- **Confirm the parish inside the volume** (title page, headers) before reading: films and units are
  sometimes catalogued under the wrong parish.
- **Late registration**: the act can come years after the birth ("born 1892", act of 1894) — search the
  next years' indexes too.
- **Alegaty** (marriage supporting documents) are separate archive units, often only for some years;
  they hold baptism extracts naming the parents of a groom or bride born elsewhere — the way past a
  marriage that doesn't name a birthplace.

## Places and denomination

- **Damaged or gutter-hidden words:** write only the legible part ("Ворон[…]"), list every candidate
  village in every candidate county (Słownik geograficzny, Geneteka parish list, map), rank by distance
  from where the person lived and by road/railway links, and open the cheapest candidate parish first.
  Check the *other copy* of the book (state duplicate vs parish original) — the gutter differs.
  Don't complete the word in titles, diagrams, GEDCOM places or helper briefs until a record confirms it.
- Suburbs share names with towns: "na Piaskach" in Lublin cathedral acts = przedmieście Piaski (Lublin),
  not the town Piaski (Świdnik county). Check which parish wrote the act.
- **A place that won't resolve** in any gazetteer is probably a misreading (S/B, M/N and r/z are easily confused
  in cursive). Compare the scribe's letter shapes in other words, check the neighbouring parishes' villages,
  and keep it as "[?]" and a weak lead until a second record names it.
- **Denomination comes from the act's wording and the book's fonds, not from a surname**: костелъ vs кирка
  (Catholic church vs Lutheran church), a Catholic priest's title, the fonds name. A German surname married in
  a Catholic church is common.
- Post-war **USC annotations** on archival birth acts give death (and marriage) dates with the USC act
  number ("zmarła dnia 14 maja 1998 r. w Radomiu. Akt zgonu nr 321/1998 USC Radom" — invented example). Transcribe
  them; they are official (primary for the date; the Proven conditions in `methodology.md` still apply) and give the reference for an odpis.
