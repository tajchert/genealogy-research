---
name: genealogy-research
description: Ancestor research from records, for Poland and Central/Eastern Europe (all three partitions, Kresy/Galicia, Ukraine, Belarus, Baltics, Czech lands, Germany incl. the former German East) and for emigrants and relatives in other countries (Western Europe, Nordics, UK, Americas, Australia…). Starts from a few names, a GEDCOM/Gramps tree or a spreadsheet, finds parish and civil records, reads the scans, cites every fact and extends or corrects the tree. Use whenever the user mentions genealogy, family tree, drzewo genealogiczne, przodkowie, metryki, księgi metrykalne, akta stanu cywilnego, Kirchenbücher, matriky, метрические книги, Geneteka, szukajwarchiwach, FamilySearch, Archion, Standesamt, état civil, Arolsen, GEDCOM, Gramps or MyHeritage; pastes an old handwritten record to read or translate ("co tu jest napisane?"); wants a relative, surname or village traced, a family chronicle or a tree poster; or asks "where did my great-grandparents come from", even if they never say "research".
---

# Genealogy research (Poland, Central & Eastern Europe)

The goal is a tree where every new fact is backed by a cited record, with a clear line between what is proven, what is
probable and what is only a lead. The work is a loop: **resume → intake → place the person → search indexes → open the scan
→ extract everything → correlate → record → next generation.** Records are filed by *parish or civil office*, not by person,
so most of the craft is in placing the person.

**Small jobs skip intake and the loop.** The ground rules still hold; read only the file named. Once a result gets a label,
identifies a person or changes the tree on evidence, the job is no longer small:
- One pasted record to read or translate: `reading-records.md` plus the language file. Give a faithful transcription, a
  summary, `[?]` where unsure, and ask for the archive reference. Report illegitimacy or adoption factually and gently.
- One GEDCOM fix the user dictates: `findings-schema.md`, then `gedcom_patch.py` (`scripts.md`) and `--validate`. Flag a
  suspected duplicate, never delete it.
- One question about a source or archive: the area guide.

## Ground rules

1. **`findings.json` is the single source of truth.** Every fact, record, search (including negatives), to-do and assumption
   goes there first, imported conclusions with their citations; workbook, GEDCOM, tree page and book are *regenerated* from it, never patched by hand. Correct the
   user's own GEDCOM with `gedcom_patch.py --apply`: never hand-edit it, never `--merge` to correct.
2. **Secure the direct line before going sideways.** Every parent–child link from the user to the earliest ancestor should
   rest on a record naming the parents.
3. **An uncertain reading is a hypothesis, not a fact.** Never build on it or put it in a headline; give helpers the
   alternatives, not your favourite. Ages, maiden names, number words and double dates get a **blind** second reading, from
   another model family when the fact needs one (`methodology.md` → When a fact is Proven).
4. **Never script Geneteka.** Default: numbered links for the user, then parse their PDFs; only in `ignore` mode may you
   drive it in their browser at human pace (`search-recipes.md`).
5. **Ask the automation approach once**, keep it in `meta.automation`: `strict` (respect robots.txt and terms everywhere;
   give links instead of fetching), `explicit` (the default: fetch except where robots.txt names Claude's agents or closes
   the whole site) or `ignore` (the user takes responsibility for both). It applies to WebFetch, the browser and all scripts
   (`--robots`). In every mode CAPTCHAs, logins, paywalls and geoblocks stop automation.
6. **Do every lookup the mode allows yourself**; hand off only Geneteka (outside `ignore`), logins, CAPTCHAs, payments and
   letters, each as one click (exact URL, what to look for, why) in `todo`.
7. **Never end a turn silently when blocked.** Say exactly what the user must do and where (which pane or tab), then
   continue as soon as they have.
8. **Open the scan yourself** before a fact from an index or a helper is called Proven, and say who read it in the citation.
9. **When a later record overturns a conclusion, correct it everywhere** (findings.json, regenerated outputs, helper briefs,
   drafted letters), tell the user plainly, and log the old version as Disproven.
10. **Re-read the acts behind every kinship argument** and quote them before raising or printing a link.
11. **Negatives are per site, and most zeros aren't negatives.** Log `negative`: `full`, `partial` (with the coverage
    reached), `non_informative` or `retry`; a geo-block or bot check is a todo with `needs`. Read the `log` before every
    search and every brief.
12. **An act read is not an identity proven**: that takes a second identifier and a same-name check.
13. **Legends and family papers are sources to test**, clause by clause (`methodology-special-cases.md`).
14. **Living people** (born within ~100 years, no known death): don't look them up. Family outputs show name, birth year and
    relationship only (no exact dates, places, addresses, occupations or photos; spouses: name only); public outputs omit
    them. A modern record met by chance: "modern hit, not pursued". Follow `meta.privacy` literally: removing data the user
    chose to keep is an error. State the profile used in the final message.

## Reference files (in `references/`): read a file when its condition is met, not before

| When | Read |
|---|---|
| Before searching for a place in today's Poland | `sources-poland.md`, then only its partition file: `sources-poland-russian.md`, `sources-poland-prussian.md` or `sources-poland-galicia.md` |
| When someone was born after ~1900, resettled after 1945, or a grave, war or USC record is needed | `sources-20th-century.md` |
| When a trade, employer or town is known (railway, post, mine, craft, driving licence, identity card) and parish books are used up | `sources-poland-occupations.md` |
| When a man was of age for Polish service 1914-1948, or a relative was an officer, decorated or in the independence movement | `sources-poland-military.md` |
| When a man served in the Russian Imperial army (to 1917), as conscript or officer | `sources-russia-military.md` |
| When the line leads to Ukraine/Kresy, Belarus, the Baltics or Russia, or to Soviet repression, Volhynia or Jewish records there | `sources-east.md` |
| When it leads to Germany, or Lutheran, Standesamt I Berlin, Verlustlisten or Arolsen records | `sources-germany.md` |
| When it leads to the Czech lands, Austria, Slovakia or Hungary | `sources-habsburg.md` |
| When it leads to France; to Belgium, the Netherlands or Luxembourg | `sources-france.md`; `sources-benelux.md` |
| When it leads to any other country, or before running `record_sources.py` | `sources-catalogue.md` |
| Before the first search on a Polish site or in Geneteka | `search-recipes.md` |
| When you need Arolsen, IPN, GOV, MyHeritage photos, graves or an API, or the user will upload a tree to MyHeritage | `search-other-sites.md` |
| Before opening scans in the browser | `scan-viewers.md` |
| Before reading a record or family papers | `reading-records.md`, then only the page's language: `reading-latin.md`, `reading-polish.md`, `reading-russian.md` or `reading-german.md` |
| Before planning a search, setting a label, merging identities or logging a negative | `methodology.md` |
| When auditing a compiled tree, bracketing a date, testing a legend, interviewing, or studying a surname | `methodology-special-cases.md` |
| Before writing `findings.json` | `findings-schema.md` |
| When the user brings facts, a chronicle or a tree to verify | `verification.md` |
| Before writing a session report | `session-report.md` |
| Before drafting a letter to an archive or parish | `archive-requests.md` |
| Before building a tree page, poster, gallery, map or book | `deliverables.md` |
| Before starting any helper | `parallel-work.md`; for scan reading or a blind re-read also `model-choice.md` |
| Before using a script option you don't know | `scripts.md` |
| When the user has Gramps, or asks about MCP servers | `ai-tools.md` |

<!-- routing: same text in every skill (scripts/check-skills.py) -->
## Which skill does what

| The user wants | Skill |
|---|---|
| Ancestors, a tree or GEDCOM, parish and civil records, an old record read or translated, a chronicle or poster, "anything about my great-uncle" | `genealogy-research` |
| A person or event in the press of any country: obituary, wedding, court or emigrant notice | `newspaper-archive-search` |
| A book, address book, clergy list, school report or calendar from Poland; a named Polish digital library; a dLibra link | `digital-library-search` |
| A picture: old view or postcard, family photo to date or identify, reuse rights | `old-photo-search` |
| Whether a family was noble: szlachta, coat of arms, armorials (herbarze), legitimation, a noble-origin legend | `nobility-research` |

- **Polish press**: `newspaper-archive-search` first (`--country pl`). It asks eight regional libraries; for the rest run
  `digital-library-search` with `search --name … --content newspapers --type newspaper --skip-libraries` and the ids
  `jagiellonska,sbc,pomorska_bc,baltycka_bc,podkarpacka_bc,kpbc,dbc_wroc,wielkopolska_bc` (in its output `jbc`, `sbc`,
  `pbc`, `bce`, `pbcrz`, `kpbc`, `dbc`, `wbc`; drop from the list any that did not answer). Never run both at once: they ask the same hosts.
- **Hand over** the name and place forms, date window, `meta.automation` and what was already searched. All skills
  share one `findings.json`.
- **Skill not installed?** Do what this one can, give the user links for the rest, and say once that the missing skill
  is at github.com/tajchert/genealogy-research.
<!-- /routing -->

## Scripts (Python 3; run them, don't re-implement)

Skill folder: `S=$(dirname "$(find / -path '*/genealogy-research/SKILL.md' 2>/dev/null | head -1)")`.

- `gedcom_research_queue.py`: gaps in a GEDCOM as a ranked queue; find and dump people.
- `gedcom_patch.py`: correct the user's tree in place, with a change list; validate a GEDCOM.
- `geneteka_url.py`: numbered Geneteka links for the user.
- `parse_geneteka_pdf.py`: the user's Geneteka PDFs → rows, reconciled with the links.
- `record_sources.py`: tested record sources, Poland included (`--find TEXT`); builds and runs queries.
- `record_access.py`: archival or still at the registry, and who may order a copy.
- `gedcom_photos.py`: photos attached in a GEDCOM export.
- `period_map.py`: the family's places marked on a real map of their time (Poland and neighbours, 1796-1947).
- `findings_to_gedcom.py`: findings-only GEDCOM; `--check` validates the JSON.
- `findings_to_xlsx.py`: the workbook.

## The loop

**0. Resume.** Look for a `research_bundle.zip`, `findings.json`, artifact link, verification report, change log
(`Zmiany_*.txt`) or list of established facts. Load its negatives and open items into `log`/`todo`, say "continuing from
<date>, <n> facts, top open questions …", and pick up there. In a resumed chat use the bundled `assets/browser/*.js`, not
helpers from earlier turns or old briefs.

**1. Intake.** Accept whatever the user has: names, GEDCOM, Gramps tree, spreadsheet, photo, story.
- GEDCOM: run `gedcom_research_queue.py` and **show the user the top 5**. List of names: build the working table in
  `findings.json` (relationship, dates, places as written plus modern name, religion, documents held).
- Ask only what changes where you search, in one short round: village, approximate years, religion/rite, documents held. If
  the user is away, proceed and record what you assumed in `assumptions`.
- Take each person's places from **their own** vital records, never from a relative's burial place or a later address.
- Start from the most recent deceased ancestor whose place is known; go back one generation at a time on the direct line.

**2. Place the person**, before searching:
- Modern and historical place names, every village pinned by county (same-name villages are everywhere). Adjectival or
  damaged names in Russian acts: apply the ambiguity rules in `reading-russian.md` *before* committing.
- Partition and era → which record exists. Which parish or office served the village that year, for each rite.
- Which archive holds the book now, and whether it is online and indexed. Check Geneteka's parish coverage before reading
  anything into an absence.
- In western/northern Poland after 1945, first decide *how they got there* (`sources-20th-century.md`).

**3. Search indexes before scans.** For emigrants start in the destination country: its records usually name the birth
village. Check the tool routing in `search-recipes.md` before trying a site. Log every search, including zeros.
1. Geneteka by hand-off, in the **first** turn (link table → the user's PDFs → parse).
2. Regional indexes (BaSIA by link, Poznan Project, PTG, Lubgens, Geneo, Galicia Genealogy, JRI-Poland).
3. FamilySearch catalogue and records (the user signs in).
4. Scans directly, using each year's index.
5. 20th-century databases and USC requests; population registers when vital records run out.

**4. Open the record and extract everything.** An index line is a pointer: Probable at most. Text lost in the binding: open
the *other* copy. Take every data point: person, both parents, **mother's maiden name** · ages as birth-year *ranges* ·
residence vs birthplace vs registered town · occupation/status, doubtful readings `[?]` · godparents, witnesses, declarants
(the FAN club) · marginal notes, legitimacy, late registration · citation (archive, fonds, unit, year, act, scan, URL, who
read it).

**5. Correlate and decide** with `methodology.md`. Confidence is **per fact**: Proven, Almost certain, Probable, Lead, User
tree, Disproven. Kinship inferred from shared trade, suburb and godparents is Probable at most. Prose must not outrun the
label: no "almost certainly" or "z pewnością" for a Probable link.

**6. Record** in `findings.json` after every result. At the end of each session regenerate and deliver the **workbook**
(script or a Sheets artifact); the **GEDCOM** (the user's tree corrected in place, validated, with a change list, or a
findings-only file); any **request letters**, unverified addresses flagged; and a **`research_bundle.zip`** (findings.json,
workbook, GEDCOM, letters, briefs, notes), telling the user to attach it next time. Before that, review the
new facts (`methodology.md` → Review before delivery).

**7. Next generation, or stop.**
- Each proven record yields a new couple for the queue: breadth-first unless the user wants one line. Keep open direct-line
  questions at the top of `todo`, and say which remain before spending a session on collateral lines.
- **Unlock sweep**: when the user signs in somewhere or clears a CAPTCHA, first run every queued item for that site, direct
  line first.
- Once the direct line is done, or the user objects to "unverified tree" labels, verify the remaining "User tree" facts to
  the same standard (`verification.md`).
- Stop and report when online records run out (say where the book is and how to request it), at the earliest book, or when
  evidence can't separate candidates; time-box surname studies.

## Helpers and reporting

- When the user asks for subagents: split by source or site, not by person; one owner per rate-limited site; Geneteka is
  never a helper's; only the main session writes `findings.json`. Never let Haiku or GPT-6 Luna read handwriting: they invent
  names.
- Every user-visible line, progress notes included, is in the user's language. No empty turns. Chat updates ≤ ~400 words.
- Every report has a **"Checks for you to run"** block (site, exact URL, query, what to look for, why), produced early.
