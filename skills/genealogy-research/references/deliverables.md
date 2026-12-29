# Deliverables: workbook, GEDCOM, tree page, posters, family book

Contents: 1. Always · 2. Generate, don't patch (book architecture) · 3. Tree page · 4. Posters & figures ·
5. Family book (chronicle) · 6. Print rules

Users of this skill have asked for: an interactive tree page, a GEDCOM to re-import, PDF family books in
Polish (and English), posters (fan chart, classic tree, ancestor list), a gallery of records, a family photo
album, a stories chapter. Verification report and change log: `verification.md`.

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
- Timelines: birth, dated events, undated events (marked "no date"), death, burial. An undated marriage or job never comes
  after the death.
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
- **Put places on a map of their time, not on a drawn sketch.** An outline with a few rivers and dots tells the family
  little, and a user rejected it. For Poland and neighbours `period_map.py` (`scripts.md`) marks places on georeferenced
  sheets from 1796 to 1947:
  - Pick the sheet by the years of the chapter (`--layers --at LAT,LON`) and by size: printed place names are readable
    only near the sheet's own scale. For an area within about 50 km use `chrzanowski` (1859), `tkkp` or `wig300`; for
    half the country `wig500` as a background, where only your labels are readable.
  - Compare every marker with the printed names. On `chrzanowski` the places we checked lay 2-7 km from their modern
    coordinates: use `--pin` to move the marker to the printed symbol, and don't change the coordinates in your data.
  - Caption: map title and year, and the credit the script prints. The service page says CC BY-NC 4.0; the project's main
    page says CC BY-ND 4.0 for content and CC BY-NC 4.0 for data; the server asks to be contacted before use in an
    external web map (checked Dec 2026). A private family book is non-commercial; before anything is sold or published
    online the user asks atlasfontium@ihpan.edu.pl.

## 5. Family book (chronicle)

- Family readers want stories first, archive detail at the back: how to read this (confidence labels,
  spellings, old/new style dates) → the story → one chapter per generation → other lines → assumptions →
  what to check next → records catalogue with clickable links → searched-without-result → glossary.
- **Stories chapter** ("Rodzinne historie"): formal but engaging ("ciekawie, ale oficjalnie"); each story
  ends with an italic confidence line; guesses only when labelled as guesses. Several people of one name in a story: put a
  three-generation strip beside it with them marked. Cite oral testimony as "from the recollections of <name>, <year>" (a living
  witness in a public edition: "a family member"), without
  calls, recordings or tools.
- **Gallery of records** (rated the most interesting part): a tight crop of each key act or signature
  (below), archive reference, transliteration, translation of the key line; chronological; mark
  uncertain readings.
- **Images for the gallery**: render the act with `V.view(src,{w:3000,x,y,filter:'grayscale(1) contrast(1.15)'})`
  (`scan-viewers.md`), take a screenshot at scale 1, copy the newest `/tmp/claude-tool-results/*/…blob-*.jpg`
  (`command ls -t | head -1`; `command` skips a shell alias) into the working folder and crop with PIL (≈200–380 dpi on A4). Don't move images as base64 through
  javascript_tool output: large results get cut off. Building a gallery is also a re-read: check every name again.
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
