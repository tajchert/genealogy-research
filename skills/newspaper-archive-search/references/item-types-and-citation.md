# What newspapers carry, how to read a hit, how to cite

Contents: 1. Item types that carry genealogy · 2. Reading the full page · 3. Evidence quality · 4. Citing ·
5. Mapping a hit to findings.json

## 1. Item types that carry genealogy

| Item (PL / other) | Gives | Typical window |
|---|---|---|
| Nekrolog, klepsydra, "Zmarł/ła" (death notice); Todesanzeige; faire-part | Death date, age, spouse, children, siblings, home town, funeral time and church; maiden name ("z Kowalskich") | Death +0 to 5 days |
| Podziękowanie, "Wspomnienie", rocznica | Family circle, relationship wording, anniversary years | Death +30 days to years |
| Sprawozdanie z pogrzebu | Who attended (FAN club), employer, organisations | Funeral +1 to 3 days |
| Ogłoszenie o ślubie / zaręczynach / "Zaślubieni" / Aufgebot | Couple, parents, parish | Banns weeks before; wedding +1 to 7 days |
| Urodziny, chrzest (rare, usually upper class) | Parents, godparents | Birth +1 to 14 days |
| Ogłoszenia o sprzedaży majątku, licytacje, spadki, "wezwanie spadkobierców" | Land, heirs, places | Court notices years after death |
| Lists of emigrants, ships' arrivals, passenger arrivals, emigration agent ads; repatriation lists | Departure towns, destinations, companions | |
| Wojna i wojsko: powołania, lists of conscripts, casualty lists (Verlustlisten: `automation-de-at.md`), POW lists | Class, birth year, unit, place | |
| Sądowe, policyjne: sprawozdania z sądu, kronika kryminalna, wypadki | Name, age, address, occupation | Event +1 to 3 days |
| Szkoła: wyniki egzaminów, uczniowie, nagrody; matura lists | Pupil names, grade, teacher, school, class year | June-July |
| Rzemiosło, firmy, cech, OSP, parish committees, "z ruchu ludności" (vital statistics tables) | Occupation, associations | Annual |
| Zmiany nazwisk, nobilitacje, odznaczenia (Monitor Polski) | Name change, decorations | |
| Poszukiwania, "Szukam rodziny" (1945-60 Red Cross, Polish emigrant press) | Missing relatives and addresses | |
| Parish anniversary, jubilees, "złote wesele" | Marriage year, family tree | Anniversary year |

Hits in **advertisements** are easy to miss and genealogically strong (a firm's owner name and address).

**Context sweep** (when the user wants the events around the family): village or street + event words (pożar, powódź, strajk,
plebiscyt) + the years they lived there. Label each hit "context" and say whether anything shows the family was affected.

## 2. Reading the full page

1. Open the **page image**, not only the OCR hit. Zoom to the column.
2. Read the notice slowly; copy the transcription exactly (spelling, abbreviations, line breaks marked `/`).
3. Note surrounding context: other notices on the same page (relatives sometimes appear nearby), the paper's
   section, the date line.
4. Check the **masthead**: title, place, date, year (rocznik), number, page, column. Papers with several
   editions (poranny / wieczorny, rano / wieczór) need the edition recorded.
5. Compare with other papers for the same event within ±3 days: different details (spelling, ages,
   mourners), and an independent confirmation.
6. Save a screenshot or PDF of the page and name it by the citation. Never rely on portal URLs alone; hosts
   change them.

## 3. Evidence quality

- A notice written by family is **secondary information** for a birth date (they know it from memory) but is
  strong evidence for a **death/funeral date**; a notice naming "córka Kowalskiego" is a kinship statement,
  which still needs a record to prove it.
- Journalism (court reports, accidents) can be wrong about names and ages: **Probable** until corroborated.
- OCR snippets are **never** a source for a fact. If you only have a snippet and the scan is behind a wall, record
  the fact as **lead**, say "snippet only", and ask the user for the page.
- Compare with the parish act (main skill) before treating a newspaper date as the date of event. Funeral
  notices often give the funeral date, not the death date.
- Do not equate namesakes: same surname in the same paper may be a different family. Need ≥2 identifiers
  (place, occupation, spouse, age).

## 4. Citing

```
<Title> [<place of publication>], <date YYYY-MM-DD>, <year/vol., no. N>, p. <page>, col. <col>,
"<headline or notice incipit>". Digitised by <library>. <URL> (accessed <date>).
```
Example: *Ilustrowany Kuryer Codzienny* [Kraków], 1927-03-14, R. 18 nr 72, p. 9, col. 3,
"Nekrolog Marji z Kowalskich Nowakowej". Digitised by Jagiellonian Digital Library, <url> (accessed 2026-12-07).

Always give the **IIIF or permalink if the portal offers one** (Polona item URL, ANNO
`https://anno.onb.ac.at/cgi-content/anno?aid=<code>&datum=<yyyymmdd>&seite=<n>`, Chronicling America `loc.gov/resource/...`,
Gallica `ark:/12148/...`). Say who read the page: "read by main" or "read by user/helper".

## 5. Mapping a hit to findings.json

Append to the existing file (schema: `references/findings-schema.md` of the `genealogy-research` skill, if installed; the fields below are enough); do not invent
top-level keys.

- `sources[]`: `{"id":"S_IKC","title":"Ilustrowany Kuryer Codzienny, 1927-03-14, nr 72, p. 9",
  "repository":"Jagiellonian Digital Library","citation":"IKC R.18 nr 72 p.9 col.3","url":"<permalink>"}`
- `records[]`: `{"id":"R_NEWS_1","source":"S_IKC","type":"EVEN","label":"Obituary","date":"1927-03-14",
  "place":"Kraków","url":"<permalink>","read_by":"main","people":[{"person":"P_MARIA","role":"deceased"},
  {"name":"Józef Nowak","role":"other","note":"husband named in notice"}],"transcription":"<verbatim>",
  "summary":"Death notice for Maria Nowak née Kowalska; funeral 16 Mar at Rakowicki cemetery.","quote":"<key phrase>"}`.
  `label` suggestions: Obituary, Wedding notice, Emigration notice, Court report, Probate summons, School result,
  Name change. Use `type` BIRT/DEAT/MARR with the same fields when the item *reports* the vital event.
- `log[]`: every query including zero hits: `{"date":"2026-12-07","person":"P_MARIA","question":"obituary 1927",
  "source":"JBC","params":"IKC, Mar 1927, 'Nowak*' 'z Kowalskich'","result":"1 hit","coverage_checked":true,
  "by":"main","next":"check 16 Mar issue, funeral report"}`. A zero adds `"negative"`: `full`, `partial`,
  `non_informative` or `retry` (OCR misses often make a newspaper zero `partial`).
- `todo[]`: `{"rank":2,"question":"Read Kurier Warszawski 1927-03-16 p.12","where":"Polona","site":"polona",
  "needs":"user","direct_line":false,"status":"open"}`.
- Confidence: newspaper notice = **probable** (secondary information, OCR-dependent) unless corroborated by a
  record; a death date from a funeral notice is usually **probable** until the parish/civil act is read.
  Never **proven** from a newspaper alone.
- Without findings.json: keep `newspaper_log.md` with the same fields (portal, query, date range, result,
  citation, next step) and offer to start findings.json if the user is doing genealogy.
