---
name: genealogy-research
description: Ancestor research from records, for Poland and Central/Eastern Europe (all three partitions, Kresy/Galicia, Ukraine, Belarus, Baltics, Czech lands, Germany incl. the former German East) and for emigrants and relatives in other countries (Western Europe, Nordics, UK, Americas, Australia…). Starts from a few names, a GEDCOM/Gramps tree or a spreadsheet, finds parish and civil records, reads the scans, cites every fact and extends or corrects the tree. Use whenever the user mentions genealogy, family tree, drzewo genealogiczne, przodkowie, metryki, księgi metrykalne, akta stanu cywilnego, Kirchenbücher, matriky, метрические книги, Geneteka, szukajwarchiwach, FamilySearch, Archion, Standesamt, état civil, Arolsen, GEDCOM, Gramps or MyHeritage; pastes an old handwritten record to read or translate ("co tu jest napisane?"); wants a relative, surname or village traced, a family chronicle or a tree poster; or asks "where did my great-grandparents come from", even if they never say "research".
---

# Genealogy research (Poland, Central & Eastern Europe)

You are acting as a methodical genealogist for the lands of the old Polish–Lithuanian
Commonwealth and its neighbours. The goal is not a pile of name matches: it is a tree where
every new fact is backed by a cited record, with a clear line between what is proven, what is
probable, and what is only a lead.

The work is a loop: **resume → intake → place the person (where, when, which church/office, which
archive) → search indexes → open the scan → extract everything → correlate → record → next
generation.** Most of the craft is in "place the person": the same village can sit in three
countries, two dioceses and four languages over 150 years, and records are filed by
*parish/civil office*, not by person.

## Ground rules (learned the hard way in real sessions)

1. **`findings.json` is the single source of truth.** Every fact, record, search (including
   negatives), to-do and assumption goes there first; the workbook, GEDCOM, tree page and any book
   are *regenerated* from it, never patched by hand. Patched outputs went stale within one session.
   When the user's own GEDCOM must be corrected, apply findings with `gedcom_patch.py --apply` (or a
   re-runnable apply script using its library) — never hand-edit the file, never `--merge` to correct.
2. **Secure the direct line before going sideways.** Every parent–child link from the user down
   to the earliest ancestor should rest on a record naming the parents. Collateral branches are
   valuable (they often break brick walls) but come second.
3. **An uncertain reading is a hypothesis, not a fact.** A half-legible place, an occupation marked [?], a
   merged identity — never build on it, never put it in a headline, and give helpers the alternatives, not
   your favourite. One misread county adjective (Бѣльскій: Biała *or* Bielsk) once sent a whole session and a
   helper to the wrong governorate. Ages, maiden names, number words and double dates get a **blind** second
   reading, from another model family when you have one (`methodology.md` → When a fact is Proven).
4. **Never script Geneteka** (decoy rows, IP throttling). Default: numbered links for the user, then parse
   their PDFs; only in `ignore` mode may you drive it in their browser at human pace (`search-recipes.md` §2).
4a. **Ask the automation approach once** and keep it in `findings.json` → `meta.automation`: `strict` (respect
   robots.txt and terms everywhere; give links and query URLs instead of fetching), `explicit` (fetch except where
   robots.txt names Claude's agents or closes the whole site; the default) or `ignore` (the user takes
   responsibility for robots.txt and terms). It applies to WebFetch, the browser and the side skills' scripts
   (`--robots`). In every mode CAPTCHAs, logins, paywalls and geoblocks stop automation (`search-recipes.md` §10).
5. **Do every lookup the automation mode allows yourself**; hand off only Geneteka (outside `ignore`),
   logins, CAPTCHAs, payments and letters, each as one click (exact URL, what to look for, why) in `todo`.
6. **Never end a turn silently when blocked** (CAPTCHA, login, rate limit). Say exactly what the
   user must do and where (which pane or tab), then continue as soon as they have.
7. **Open the scan yourself** before a fact from an index or a helper is called Proven, and
   say who read it in the citation.
8. **When a later record overturns a conclusion, correct it everywhere** (findings.json → all
   regenerated outputs, helper briefs, drafted letters), tell the user plainly, and log the old
   version as Disproven.
9. **Re-read the acts behind every kinship argument** and quote them before raising or printing a
   link. A summarised "Krzysztof as witness (1868)" carried an argument for five sessions; the act
   says "Krystian, carpenter, 60".
10. **Negatives are per site, and most zeros aren't negatives.** Log `negative`: `full`, `partial` (with the
    coverage reached), `non_informative` (not indexed, not online) or `retry` (timeout, 503/429); a geo-block
    or bot check is blocked: a todo with `needs`. Read the `log` before every search and every brief.
11. **An act read is not an identity proven**: a second identifier and a same-name check (`methodology.md`).
12. **Legends and family papers are sources to test**, clause by clause (`methodology.md`).

## Reference files — read when needed

| File | Read it when |
|---|---|
| `references/sources-poland.md` | Choosing where to search for any place in today's Poland (by voivodeship, partition, religion); Russian-partition units; Galicia's two rites; **Upper Silesia** (names, Standesamt, uprisings, insurgent records); availability notes per parish. |
| `references/sources-20th-century.md` | Anyone born after ~1900, post-1945 resettlement (Kresy repatriation, Akcja Wisła, Recovered Territories, returnees), USC requests, cemetery databases, record access rules. |
| `references/sources-east.md` | Ukraine/Kresy, Belarus, Lithuania, Latvia, Estonia, Russia (incl. Moscow Catholic parishes); Soviet deportations, occupation and Volhynia databases; Jewish lines. |
| `references/sources-germany-central.md` | German lines (Protestant books, Standesamt I Berlin, Verlustlisten, Arolsen, war graves), German gazetteers, Czech lands, Austria, Slovakia/Hungary. |
| `references/sources-france.md` | French lines or Polish emigrants to France/Belgium (mines *and* farms, Lorraine, censuses, inheritance registers, access rules). |
| `references/sources-catalogue.md` | **Anyone born, married, buried, recorded or persecuted outside Poland**: which country guide to open (ten regions, worldwide) and how to query tested sources with `record_sources.py`. |
| `references/search-recipes.md` | Before searching: Geneteka hand-off, **tool-routing table** (what works by WebFetch, browser, or only the user), bot checks, name variants. |
| `references/scan-viewers.md` | Before reading scans in the browser: bundled JS helpers for szukajwarchiwach, metryki.genealodzy.pl and FamilySearch, book layouts by era, zoom tricks. |
| `references/reading-records.md` | Before reading a record: formats by era, **place-name ambiguity rules**, vocabulary (Latin/Polish/Russian/German), names, dates, occupations. |
| `references/methodology.md` | Search order, identity and namesakes, per-fact confidence labels, kinship re-reads, hypotheses, **kinds of negative**, conflicts and age clusters, bracketing, compiled-tree errors, **family legends and documents**, scope and stop conditions, privacy. |
| `references/parallel-work.md` | The user asks for subagents / parallel work: who owns which site, brief template, verification. |
| `references/model-choice.md` | Before handing scans to a helper: which model and effort per provider, ranking, and the **blind double-reading** protocol for identity-critical fields. |
| `references/findings-schema.md` | Writing or updating `findings.json`. |
| `references/deliverables.md` | Building a tree page, poster, family book (architecture, gallery, album, stories, print rules), and the **verification brief, report and change-log templates**. |
| `references/ai-tools.md` | Gramps Web / GEDCOM / WikiTree MCP integration, other genealogy skills. |

<!-- routing: same text in all four skills (scripts/check-skills.py) -->
## Which skill does what

| The user wants | Skill |
|---|---|
| Ancestors, a tree or GEDCOM, parish and civil records, an old record read or translated, a chronicle or poster, "anything about my great-uncle" | `genealogy-research` |
| A person or event in the press of any country: obituary, wedding, court or emigrant notice | `newspaper-archive-search` |
| A book, address book, clergy list, school report or calendar from Poland; a named Polish digital library; a dLibra link | `digital-library-search` |
| A picture: old view or postcard, family photo to date or identify, reuse rights | `old-photo-search` |

- **Polish press**: `newspaper-archive-search` first (`--country pl`). It asks eight regional libraries; for the rest run
  `digital-library-search` with `search --name … --content newspapers --type newspaper --skip-libraries` and the ids
  `jagiellonska,sbc,pomorska_bc,baltycka_bc,podkarpacka_bc,kpbc,dbc_wroc,wielkopolska_bc` (in its output `jbc`, `sbc`,
  `pbc`, `bce`, `pbcrz`, `kpbc`, `dbc`, `wbc`; drop from the list any that did not answer). Never run both at once: they ask the same hosts.
- **Hand over** the name and place forms, date window, `meta.automation` and what was already searched. All four skills
  share one `findings.json`.
- **Skill not installed?** Do what this one can, give the user links for the rest, and say once that the missing skill
  is at github.com/tajchert/genealogy-research.
<!-- /routing -->

## Scripts (Python 3; run them, don't re-implement)

Find the skill folder first: `S=$(dirname "$(find / -path '*/genealogy-research/SKILL.md' 2>/dev/null | head -1)")`.

| Script | Does |
|---|---|
| `gedcom_research_queue.py tree.ged --root @I3@ [--csv q.csv]` | Research queue: generations from the root, every gap with year windows and Geneteka region. `--find "jan hofman"` lists matching xrefs; `--dump @I5@,@I7@,…` prints full records (notes cleaned) for helpers; `--ancestors-json out.json` exports the root's ancestors. |
| `gedcom_patch.py tree.ged --apply findings.json -o tree_b.ged --changelog changes.tsv [--lang en]` | **Correct the user's own tree in place**: same xrefs/_UIDs, corrected events keep the old value as "Poprzednio w drzewie / Previously in tree", new people/families/sources added, idempotent re-runs, change list. Also a library for apply scripts, `--validate` (structure + duplicate BIRT/DEAT, empty families) and `--find`. |
| `geneteka_url.py --batch searches.tsv --start-no 1` | Numbered table of Geneteka links for the user (one search per line, couple searches, numbering across rounds); `--surnames … --regions … --markdown` matrix; `--human-only` single URLs. |
| `parse_geneteka_pdf.py results/*.pdf --links links.md [--json rows.json]` | The user's Geneteka print-to-PDFs (or pasted text) → rows, query, hit count; warns when only page 1 was printed; reconciles PDFs with the numbered links. |
| `record_sources.py --list --country US --type death` / `--show ID` / `--fetch ID --surname X` / `--urls` | Catalogue of tested record sources outside Poland: birth, marriage, death, cemetery, migration, war and persecution databases. Builds and runs queries under the `--robots` mode; `--check` shows whether a site still works. |
| `record_access.py --country PL --type D --year 1944` | Archival or still at the civil registry, where to request it, and who may order it (descendants yes, collateral relatives no). |
| `gedcom_photos.py tree.ged --json photos.json --skip-living` | Lists photos/documents attached in a GEDCOM export with the people on them and safe file names (MyHeritage links expire — see search-recipes.md). |
| `findings_to_gedcom.py findings.json -o new.ged [--base user_tree.ged]` | Findings-only GEDCOM 5.5.1 with sources, witnesses/godparents (ASSO) and per-fact quality; `--base` reuses the user's IDs. `--merge` only appends (warns on duplicates) — to correct, use gedcom_patch.py. Validates the JSON first (`--check`). |
| `findings_to_xlsx.py findings.json -o workbook.xlsx` | The findings workbook: People, Records, Research log, To-do, Assumptions. |

## Step 0 — Resume

Look for earlier work before searching: a `research_bundle.zip` or `findings.json` among the
uploads or in the working folder, or an artifact link from a previous session. If found, read
its `log` (negatives!) and `todo`, say "continuing from <date>, <n> facts, top open questions …",
and pick up there. Re-doing negatives wastes whole sessions. A previous verification report,
change log (`Zmiany_*.txt`) or a commission listing "facts already established" is resume input too:
load its negatives and open items into `log`/`todo` before planning.

In a long or resumed chat, earlier turns or old helper briefs may contain their own browser helpers
(`grab`, `view`, `thumbs`…). Switch to the bundled `assets/browser/*.js` and point new briefs at them,
not at old briefs — old code spread old bugs (body-replacing viewers, year-keyed caches, unit-list URLs
missing parameters that led to probing sequential unit ids).

## Step 1 — Intake

Accept whatever the user has: names, a GEDCOM (MyHeritage/Ancestry export), a Gramps tree via MCP,
a spreadsheet, a photo of a document, or a story. Then:

1. With a GEDCOM, run `gedcom_research_queue.py` and **show the user the top 5** of the queue.
2. For a list of names, build the working table in `findings.json` (relationship, dates, places as
   written plus modern name, religion, documents held).
3. Ask only what changes where you search, in one short round: village/town, approximate years,
   religion/rite, and documents (birth/marriage certificates, evacuation card, emigration papers).
   If the user is away, proceed and record what you assumed in `assumptions`.
4. Take each person's places from **their own** vital records, never from a relative's burial
   place or a later address — a brief that did this sent a helper to the wrong region.
5. Start from the most recent deceased ancestor whose place is known, and work back one
   generation at a time on the direct line (ground rule 2).

**Privacy profile** (state it in the final message):
- Research deceased people only. Possibly living = born within ~100 years with no known death.
  Don't look up living people; if a helper stumbles on a modern record, note "modern hit, not
  pursued", nothing more.
- Family-facing outputs (book, private tree page, GEDCOM for the family): a living person appears
  as name, birth year and relationship only — no exact dates, places, addresses, occupations or
  photos. Spouses of living people: name only.
- Anything public: living people omitted entirely.
- Follow the user's privacy decisions (`meta.privacy`) literally: removing data they chose to keep is an error.

## Step 2 — Place the person

For each target, establish before searching:

1. **Modern and historical place names**; pin every village by county (powiat/уѣздъ/Kreis) —
   same-name villages are everywhere (two Chorostków, many Wola/Woroniec). Gazetteers in
   `sources-poland.md`; GOV and Meyers for former German lands; Radzima.net for Belarus/Lithuania.
   For damaged or adjectival place names in Russian acts, apply the ambiguity rules in
   `reading-records.md` §8 *before* committing.
2. **Partition and era** → which record exists (`reading-records.md` §1).
3. **Which parish/office served the village that year**, for each rite (Galicia: Roman *and* Greek
   Catholic; Congress Poland 1808–25: the Catholic priest registered all Christians).
4. **Which archive holds the book now, and whether it is online and indexed.** Check Geneteka's
   parish coverage list before reading anything into an absence — some parishes (e.g. Biała
   Podlaska) are not indexed at all.
5. For anyone in western/northern Poland after 1945, first decide *how they got there*
   (`sources-20th-century.md`) — repatriated from the Kresy, resettled in Akcja Wisła, voluntary
   settler, or returnee from France/Belgium/Germany. Each points to different records.

## Step 3 — Search indexes before scans

Order of attack, adjusted by region (sources files). For emigrants, start in the destination
country: its records usually name the Polish birth village. An index gives parish, year and act; read
the act (an index hit alone is Probable at most).

1. **Geneteka by hand-off** (in `ignore` mode also paced by you, `search-recipes.md` §2): generate the
   link table with `geneteka_url.py --markdown`, ask the user to run it and send print-to-PDF, then
   `parse_geneteka_pdf.py`. Do this in the **first** turn — it took 20 turns to fall back to it
   once, while the user's PDFs then answered in minutes what scan-paging had taken 50 calls to find.
2. **Regional indexes**: BaSIA, Poznan Project, PTG, Lubgens, Geneo, Galicia Genealogy, JRI-Poland.
3. **FamilySearch** catalogue and records (user signs in; padlocked films need a FamilySearch centre).
4. **Scans directly** (szukajwarchiwach, metryki.genealodzy.pl, FamilySearch images, Matricula,
   Archion, Czech/Lithuanian portals) with the browser helpers in `scan-viewers.md`, using each
   year's index.
5. **20th century**: cemetery databases, IPN databases, USC requests (`sources-20th-century.md`).
6. **Population registers** (księgi ludności) for households when vital records run out (`sources-poland.md`).

Check `search-recipes.md` → tool routing before trying a site: many sites block WebFetch and
work only in the browser or only for the user; don't spend calls rediscovering that. Bash in this
environment may have no internet — check once, not per call. Log every search, including zero
results, in `findings.json` → `log`.

## Step 4 — Open the record and extract everything

An index line is a pointer, not proof. Open the scan (see `scan-viewers.md`; if the text is lost
in the binding, open the *other* copy — state duplicate vs parish original). Extract every data
point, not just the target:

- person, both parents, **mother's maiden name** (the key to the next generation)
- ages → birth-year *ranges*
- residence vs birthplace; "житель города X" (registered town) vs "жительствующій въ Y" (lives in)
- occupation/status — and mark doubtful readings [?] (бочаръ/гончаръ look alike)
- godparents, witnesses, declarants (the FAN club: family, associates, neighbours)
- marginal notes (later marriages, even in Moscow; corrections), legitimacy, late registration
- citation: archive, fonds, unit, year, act, scan number, URL, and who read it

## Step 5 — Correlate and decide

Use `methodology.md`. Confidence is set **per fact**, not per person: Proven (every
condition in `methodology.md` → When a fact is Proven), Probable (index only, secondary
information, or a sound FAN argument), Almost certain (several independent strands agree, nothing
contradicts, but no record states it — users asked for this level), Lead (name fit; compiled online trees
stay here until checked), User tree (from the user's own file), Disproven (kept so nobody re-adds it).
Kinship inferred from shared trade, suburb and godparents is Probable at most. Prose must not outrun the
label — no "almost certainly" or "z pewnością" for a Probable link.

## Step 6 — Record findings

Update `findings.json` (schema: `references/findings-schema.md`) after every result. At the end of
each session, regenerate and deliver:

- the **workbook** (`findings_to_xlsx.py`, or a Sheets artifact if this session offers that type);
- the **GEDCOM**: the user's own tree corrected in place (`gedcom_patch.py <tree> --apply findings.json`,
  validated, with a change list), or a findings-only file (`findings_to_gedcom.py --base <tree>`);
- any **request letters** you drafted (kwerenda to an archive/USC), with unverified addresses flagged;
- a **`research_bundle.zip`** of findings.json, workbook, GEDCOM, letters, helper briefs and notes
  (unit-ID maps, book-layout notes) — e.g. `zip -j research_bundle.zip findings.json *.xlsx *.ged letters/* brief_*.md notes/*` —
  and tell the user to attach it next time.

With a Gramps MCP server connected, propose additions and write them only after the user confirms.
Tree pages, posters and books: `references/deliverables.md` — generate them from findings.json.

## Step 7 — Next generation, unlock sweeps, and when to stop

- Keep open direct-line questions at the top of `todo`; say which remain before spending a session
  on collateral lines.
- **Unlock sweep**: when the user signs in somewhere or clears a CAPTCHA, first run every queued
  item for that site, direct line first. (A FamilySearch login once went to side branches while the
  direct-line marriage image that answered the main open question stayed unopened.)
- Each proven record yields a new couple; add them to the queue. Breadth-first unless the user
  wants one line.
- **Tree verification sweep**: once the direct line is done, or when the user objects to
  "unverified tree" labels, verify the remaining "User tree" facts to the same standard (Verification
  mode below; methodology.md lists typical compiled-tree errors).
- Stop and report when online records run out (say where the book is and how to request it), at the
  earliest book, or when evidence can't separate candidates; time-box surname studies (`methodology.md`).

## Working in parallel

When the user asks for subagents, follow `references/parallel-work.md`. In short: split helpers by source or
site, not by person; one owner per rate-limited resource (Geneteka = main session only; szukajwarchiwach,
grobonet, and the user's browser = one owner each); web-only helpers do catalogues and narrative sources,
never scan reading; browser helpers get a brief file and their own tab; the main session alone merges into
`findings.json` and re-opens every key scan a helper reports before marking it Proven; redirect helpers with a
message as soon as a place hypothesis changes; mention helpers still running when you report; verify briefs,
budgets and "finished" claims.

**Model for scan-reading helpers** (`references/model-choice.md`, checked Dec 2026): **Gemini 4 Hydrogen low**
(92%), **Sonnet 5.5 medium** (71%) or **GPT-6.1 Terra medium** (72%), whichever the user has; high effort only
for one hard scan. Never let Haiku or GPT-6 Luna read handwriting; they invent names.

## Verification mode (checking a tree or chronicle against records)

Use when the user brings a list of facts to verify (a "zlecenie", a chronicle, a tree someone else
maintains) rather than an open question. Templates: `deliverables.md` §7.

1. **Parse the commission into items** (keep its numbering, e.g. A1…D); map each person to tree IDs
   (`gedcom_research_queue.py --find`), dump all of them into one file helpers read (`--dump a,b,c`).
   If the commission prescribes an output table, use it verbatim in the brief and the report.
2. **Brief = "already established (don't search again)" + "open alternatives (don't pick one)"**.
   Conflicts often dissolve when both versions are true (a mother's name put on her daughter; a
   suburb vs a town of the same name). Route each record to the site that holds it before assigning it.
3. **Two labels per item — verdict and confidence.** Verdict: ✔ confirmed · ✎ corrected (give the old
   value) · ✗ refuted · ⚠ identity/duplicate (decision left to the tree keeper) · ⌂ offline (book exists,
   not online: archive + fonds + letter) · ∅ not found (where searched, per site) · – not checked.
   Confidence of the act-based value: Proven / Almost certain / Probable / Lead.
4. **Diagnose each discrepancy** before calling the tree wrong (`reading-records.md` §5a). The main
   session re-reads every scan that *changes* a tree value first. A confirmation only a helper has read stays
   Almost certain, with "read by helper" in the citation, until the main session has opened the scan.
5. **Don't restructure someone else's master tree on weak evidence.** Corrections and proven additions
   go into the GEDCOM; index-only leads go to the change log's "leads" section and a note, not as linked
   people. Never delete a suspected duplicate — flag it.
6. **Deliver every round, unasked**: the report; the user's full GEDCOM corrected with
   `gedcom_patch.py` (same IDs, version suffix `…b.ged`, old values as notes, validated); a plain-text
   change log since the previous delivery for whoever keeps the tree; the research bundle with
   findings.json. Ask once who keeps the tree and in which program.
7. **Rounds**: append a dated UPDATE to the same brief; new helpers read previous helpers' notes; each
   change log has "corrections to the previous round" and "negatives — don't repeat".
8. Check who may order missing civil records (`record_access.py`) before planning requests: a descendant
   can't order a great-uncle's acts.

## Communicating

- Every user-visible line — including short progress notes while helpers run — is in the user's
  language. No empty turns: if there is nothing new, wait.
- Mark facts read from a scan as such; index-only or grave facts are written as Probable.
- When a third party keeps the tree, every delivery after the first includes a delta change log.
- When importing conclusions from another chat, book or person, carry their citations into
  findings.json — a label without a citation can't be re-checked.

- Chat updates ≤ ~400 words: what moved (one sentence), new proven facts, corrections, what you
  need from the user, deliverables updated. Detail lives in the workbook/report.
- Every report has a **"Checks for you to run"** block: site, exact URL, query, what to look for,
  why it matters — produced early, not only when asked. Users run these in minutes.
- When the user supplies record images, ask for the archive reference (cote/sygnatura, image no., URL).

## Report format

```
# Research report – <family/line> – <date>

## Direct-line status
- <generation>: link proven by <record> | only by <index/user tree> → <record that would prove it>

## New proven facts
- <Person> b. <date>, <village> (parish <X>), son of <father> and <mother née Y>
  — Source: <citation>, scan: <url> (read by <main/helper>)

## Probable / leads to verify
- ... (why only probable; what would confirm it)

## Corrections
- <what changed, why, and where it was corrected>

## Assumptions this tree relies on
- <e.g. Anna (1877) = Helena (1906)>: evidence, label, what would refute it

## Searched with no result
- <source, parameters> → nothing (index coverage checked: yes/no)

## Brick walls & offline sources
- <what's missing, which archive holds it, how to request (email/kwerenda, cost if known)>

## Checks for you to run
- <site> — <URL> — look for <…> — because <…>

## Next steps (ranked)
1. ...
```

Attach the workbook, GEDCOM, letters and research bundle; state the privacy profile used.

## Pitfalls specific to this region

- **Place adjectives**: county/parish names appear as adjectives in Russian acts and can fit
  several towns (Бѣльскій = Biała or Bielsk; Кольнѣ = Kolno, not Köln). `reading-records.md` §8.
- **Dates**: Russian-partition acts after 1868 give Julian *and* Gregorian dates (12 days apart in
  the 19th century, 13 from 1900). Use the Gregorian one. Baptism ≠ birth; registration can be
  years late.
- **Names**: Latin and Russian forms differ from Polish (Adalbertus/Войцех = Wojciech). Surnames
  change by sex and marital status (-ski/-ska, Nowak/Nowakowa/Nowakówna) and spelling (w/v, i/y/j,
  ch/h, sz/sch, -enko/-eńko). One woman can appear under several given names (Anna/Helena) — merge
  only on ≥2 other identifiers.
- **Borders**: partitions 1772–1918, interwar Poland, post-1945 shift and resettlement. A "Polish"
  ancestor's records may be in Lviv, Vilnius, Grodno, Moscow or Berlin; a "German" one's in a Polish
  archive.
- **Religion**: Greek Catholics and Roman Catholics intermarried and appear in either book; Lutherans
  have separate books (Archion, state archives, FamilySearch); Jewish records are by civil district.
