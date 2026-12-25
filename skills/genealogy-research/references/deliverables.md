# Deliverables: workbook, GEDCOM, tree page, posters, family book, verification outputs

Contents: 1. Always · 2. Generate, don't patch (book architecture) · 3. Tree page · 4. Posters & figures ·
5. Family book (chronicle) · 6. Print rules · 7. Verification: brief, report, change log

Users of this skill have asked for: an interactive tree page, a GEDCOM to re-import, PDF family books in
Polish (and English), posters (fan chart, classic tree, ancestor list), a gallery of records, a family photo
album, a stories chapter, a verification report and a change log for whoever keeps the tree.

## 1. Always (every session)

- Workbook (`findings_to_xlsx.py` or a Sheets artifact); GEDCOM — the user's own tree corrected in place
  with `gedcom_patch.py --apply` (or a findings-only file with `findings_to_gedcom.py`); drafted letters;
  `research_bundle.zip` with findings.json.
- Validate every GEDCOM before handing it over: `gedcom_patch.py file.ged --validate` (0 problems).

## 2. Generate, don't patch (book architecture)

- One data file (findings.json, or a `book_data.json` derived from it) holds people, events, confidence,
  citations, occupations, negatives and to-dos. Narrative lives in `chapters/<nn>_<slug>.<lang>.md` with
  placeholders for facts (`{{P:I12.birth}}`, `{{CONF:I12}}`), so a corrected date changes every
  chapter, table, figure and the GEDCOM at once.
- Part, figure and chapter numbers and cross-references ("see Part 8") are assigned by the builder — hand
  renumbering happened three times in one project.
- The records catalogue, "searched without result", "what to check next", timeline and ancestor table are
  generated from data, sorted by date — never typed into the build script.
- One build command produces every edition and figure; look at page images after each build.
- **Second-language edition: ask whether it is needed before maintaining it.** A parallel edition nobody
  reads doubles every update.
- If you inherit a patched builder, migrate before the next big data round, not after: five rounds of
  string-replace patches (≈30 pairs each, twice per language) cost more than the research did.

## 3. Tree page (artifact)

Patterns the user liked: the direct line drawn as one strip (a "route" of generations, with places), record
cards with transcriptions and citations, an ancestor explorer (person + parents + grandparents, search,
breadcrumb down to the user), a colour or marker per grandparent line, confidence pills. Living people: name
and birth year only. Keep it self-contained; check one screenshot before publishing. Before a call with
relatives, a simple tree with the "to confirm" people marked worked better than a list of questions.

## 4. Posters & figures

- Fan chart and classic pedigree in Sosa (Ahnentafel) numbering. **Research posters** show an empty slot for
  each missing ancestor (the to-do made visible). **In a family book** the user preferred no "?" placeholder
  segments and no special fill for living people.
- Border/marker style by confidence; living people by name only.
- Render HTML/SVG to PDF (Playwright `page.pdf` with a CSS page size) or matplotlib/Graphviz at final size.
- Parallel figure helpers: one shared `BRIEF.md` (fonts, sizes in mm at 300 dpi, B&W rules, privacy list,
  data files) and a `LANG` switch so PL/EN come from the same script.
- Maps: mark approximate village positions as approximate; arrows show the order of places in records, not
  documented journeys.

## 5. Family book (chronicle)

- Family readers want stories first, archive detail at the back: how to read this (confidence labels,
  spellings, old/new style dates) → the story → one chapter per generation → other lines → assumptions →
  what to check next → records catalogue with clickable links → searched-without-result → glossary.
- **Stories chapter** ("Rodzinne historie"): formal but engaging ("ciekawie, ale oficjalnie"); each story
  ends with an italic confidence line; guesses only when labelled as guesses.
- **Gallery of records** (rated the most interesting part): a tight crop of each key act or signature
  (scan-viewers.md), archive reference, transliteration, translation of the key line; chronological; mark
  uncertain readings.
- **Family album** from the user's photos (`gedcom_photos.py`): people and date from captions, skip photos
  with living people, put an annotated reverse next to the front; if an annotation conflicts with what the
  photo shows, caption neutrally and say why.
- No "according to the family tree" inserts: verify those facts (verification sweep) or move them to an
  appendix with their label.
- reportlab (+ Graphviz) works. Fonts must cover Polish diacritics, Cyrillic **and** symbols — many book fonts
  lack ▲◆○□△●■✕ and print boxes; wrap symbol runs in DejaVu Sans:
  ```python
  pdfmetrics.registerFont(TTFont('DejaVuSans', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
  _SYM = re.compile('([▀-➿⬀-⯿]+)')
  def Paragraph(text, style, **kw):
      return _RLParagraph(_SYM.sub(r'<font name="DejaVuSans">\1</font>', text), style, **kw)
  ```
- State the privacy profile on the first page. Recommend a native read-through before it goes to the family.
- Printing: a test copy of each title first; 3 mm bleed; layflat binding suits tree spreads.

## 6. Print rules

- Ask whether the book will be printed in black and white. If so, encode categories by marker shape
  (● ■ ▲ ◆ ○ □ △ ✕), line style and hatching/grey fills — never colour alone.
- Design figures at final print size (A4 text block ≈170 × 257 mm; a wide fan chart rotated on its own page;
  text ≥ 8 pt).
- Glyph check covers every character used in text and captions.

## 7. Verification: brief, report, change log

### Verification brief (handing checks to a person, helper or another session)

1. Goal and what happens to results (statuses change, hedges removed, GEDCOM updated).
2. Rules: proof standard (scan or odpis read = proposed as Proven, the main session decides after opening it;
   index/grave = Probable; identity needs ≥2 identifiers),
   Gregorian dates, list of living people (do not research), Geneteka by hand-off (paced browser only in `ignore` mode), negatives count.
3. "Already established — don't search again" and "Open alternatives — don't pick one".
4. Return format, one row per fact: person (ID) | fact | in book/tree | per record | source (archive, fonds,
   unit, year, act, scan, URL) | quoted key line | verdict | confidence | notes; plus "searched without
   result (per site)" and optional record extracts for the gallery.
5. Part A: each hedge in the book; Part B: tree-only ancestors by branch; Part C: tree-only dates on
   otherwise proven people; Part D: USC copies the user must order (person, date, office, who may order it).
6. Attach the current book, the GEDCOM (`--dump` of every person into one file), and the last change log.

### Verification report (Markdown; use the commission's own format if it gives one)

```
# Weryfikacja danych z drzewa – <rodzina> – <data> (runda <n>)
Legenda: werdykt ✔ zgodne · ✎ poprawione · ✗ obalone · ⚠ tożsamość/duplikat · ⌂ offline – kwerenda
· ∅ nie znaleziono · – nie sprawdzono. Pewność: Udowodnione (skan przeczytany; kto czytał) / Prawie pewne /
Prawdopodobne (indeks, nagrobek, baza) / Trop. Daty gregoriańskie, juliańskie w nawiasie (jul.).
Skróty źródeł: SSt = <parafia, AP, zespół, wzór URL> …

## Najważniejsze zmiany (max 10, jedno zdanie każda)
1. ✎ <Osoba> ur. 13 III 1871, nie 30 III – <akt>; przyczyna: „тринадцатаго” odczytane jako „тридцатаго”.

## Tabela
| Poz. | Osoba (ID) | Fakt | W drzewie | Według aktu | Werdykt | Pewność | Źródło (akt, sygn., skan, URL) | Fragment aktu | Uwagi |

## Sprawdzono bez rezultatu (per serwis – nie „brak online”)
- <serwis> · <parafia> · <lata> · <typ> · <nazwiska/warianty> · <co obejrzano>

## Wymaga Ciebie / kwerendy
1. <link lub wzór listu> – co rozstrzygnie – kto może zamówić

## Zmiany w GEDCOM (plik <nazwa>)
Prywatność: …
```

### Change log for whoever keeps the tree (`Zmiany_od_poprzedniego_raportu.txt`)

Build it from `gedcom_patch.py --changelog changes.tsv`; take every count from the summary, never from grep.

```
AKTUALIZACJA WERYFIKACJI – <rodzina>
Data / runda: …   Dotyczy: uzupełnienie raportu <plik> z <data>
Nowy plik drzewa: <…b.ged> – zastępuje <…ged>; identyfikatory zachowane; przy każdej zmianie cytat źródła,
„Pewność: …” i „Poprzednio w drzewie: …”.
Skąd nowe dane: …   Skróty źródeł: …
A. KOREKTY WOBEC POPRZEDNIEJ RUNDY
B. NOWE FAKTY – UDOWODNIONE (skan odczytany) – osoba (ID), zdarzenie, źródło, co akt podaje
C. USTALENIA Z POPRZEDNIEJ RUNDY, KTÓRE TERAZ WESZŁY DO GEDCOM-u (tylko lista)
D. NOWE TROPY (tylko indeks – nie dodane jako powiązania)
E. NEGATYWY (sprawdzono – nie powtarzać)
F. NADAL OTWARTE (co rozstrzygnie, gdzie)
Duplikaty: oznaczone notatką, nie usunięte – decyzja należy do Ciebie.
Prywatność: …
```
