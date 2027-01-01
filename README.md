<img src="assets/icon.svg" width="64" height="64" alt="">

# Genealogy Research skill for Claude

**Trace your Polish and Central European ancestors with Claude, and get a family tree where every fact is backed by a record you can check.**

Give Claude a few names, a GEDCOM export from MyHeritage or Ancestry, or a photo of an old certificate. It works out where the records are, gives you search links to run, reads the scanned parish books in Latin, Polish, Russian and German, and adds each new generation to your tree with a citation.

> "My great-grandfather Jan Hofman was born around 1880 somewhere near Siedlce. Find his parents."
>
> "Here's my MyHeritage export. What are the biggest gaps on my direct line, and where should we look?"
>
> "Check this family chronicle against the parish records and tell me what's wrong."

## Why this one is different

Most AI genealogy help comes down to "try FamilySearch and Ancestry". This skill came out of long real research sessions and encodes what actually works for this region:

- **Built for the hard part of Eastern European research.** The same village may have been in three countries, two dioceses and four languages within 150 years. The skill places each person in the right partition, parish, rite and archive before searching, and it knows the region's sources: Geneteka, Szukaj w Archiwach, metryki.genealodzy.pl, FamilySearch, Archion, Matricula, Czech, Lithuanian and Ukrainian portals, Arolsen, French *état civil* and more.
- **Proof, not name matches.** Every fact gets a confidence label (Proven, Almost certain, Probable, Lead, User tree, Disproven) and a full citation: archive, fonds, unit, act number, scan link and who read it. An uncertain reading stays a hypothesis.
- **It reads the scans.** It covers handwritten Latin, Polish, Russian (with Julian/Gregorian dates) and German records, with vocabulary lists, name equivalents (Adalbertus = Войцех = Wojciech) and rules for ambiguous place names.
- **It never loses work between sessions.** Everything goes into one `findings.json`, including searches that found nothing. Next time you attach the research bundle and Claude picks up where it stopped.
- **You get files you can use.** It corrects your own GEDCOM in place (same IDs, old values kept as notes, plus a change log) and also produces an Excel workbook, letters to archives and, if you want, a tree page, poster, map or family book. Maps are real sheets from the ancestors' time with the family's places marked.
- **It respects the sites.** It never scripts Geneteka, which serves decoy rows to bots and throttles your IP. By default you get one-click links to run yourself, and Claude parses the PDFs you send back; with the `ignore` approach Claude may also search it slowly in your own browser, one tab at a time.
- **Privacy is built in.** It researches deceased people only, and living relatives are reduced or left out of anything you share.

**Coverage:** today's Poland (all three partitions, Upper Silesia, post-1945 resettlement), the former Kresy, Galicia, Ukraine, Belarus, Lithuania, Latvia, Estonia, Czech lands, Austria, Germany (including the former German East), and emigrants to Western Europe, the Nordics, the UK, the Americas, Australia and beyond.

## Side skills: old photos, newspapers, digital libraries and nobility

Four smaller skills ship alongside it and use the same `findings.json`, so anything they find lands in your tree with a citation. Each one also works on its own.

- **`old-photo-search`** finds photos of an ancestor's village, church, school, fire brigade or army unit in NAC, Polona, the regional digital libraries, fotopolska.eu, Europeana, Wikimedia Commons, the Bundesarchiv, the ÖNB, USHMM and others. Claude now runs the searches itself on the portals that allow it (Polona, Europeana, Wikimedia Commons, fotopolska.eu and the Bundesarchiv are the biggest) and hands you links only for the walled or robots-closed ones (Deutsche Fotothek, USHMM, Herder-Institut) (see [Automated access](#automated-access-robotstxt-and-site-terms)). It dates a family photo from its format, studio stamp, clothing and the writing on the back. It says who might be in it and on what basis, never from resemblance alone, and checks whether you may reuse a photo before it goes into a book.
  > "Find old photos of Biała Podlaska's railway station before 1939." · "Here's the front and back of a studio portrait from my grandmother. When and where was it taken?"
- **`newspaper-archive-search`** looks for obituaries, wedding notices, court reports and emigrant-press mentions in Polona and the regional digital libraries, ANNO, Deutsches Zeitungsportal, Kramerius, epaveldas, Gallica, Chronicling America, Trove, Delpher, JPress and more, plus national and state newspaper sites in some 40 other countries (`--country se,us-mi`). Claude now runs the searches itself on the portals that allow it (ANNO, Kramerius, the Deutsche Digitale Bibliothek newspaper portal and Internet Archive are the biggest) and hands you links only for the walled or robots-closed ones (Delpher, CompGen address books) (see [Automated access](#automated-access-robotstxt-and-site-terms)). It builds every form of a name you need to search for (Polish case endings such as *Kowalskiego*, pre-1936 spelling, German and pre-1918 Cyrillic forms, common OCR misreadings), reads the whole page around each hit and cites title, date, issue, page and column.
  > "Was my great-uncle Stanisław Wróbel's death in 1931 in the Siedlce papers?" · "Search the Polish-American press for my family in Chicago, 1905–1925."
- **`digital-library-search`** searches the Polish digital libraries (*biblioteki cyfrowe*) for old books, calendars, directories, school and society reports, leaflets and periodicals that mention a person or place. It keeps a registry of about 200 libraries saying how each one can be queried, whether it has an API, whether it takes parallel requests and what its `robots.txt` allows, including the ones that are dead, moved or behind a bot wall. It searches the libraries it may in parallel, together with the FBC index (metadata only) and Polona, reads the text of a hit where the library offers it, and always lists what it did not search, with a link (see [Automated access](#automated-access-robotstxt-and-site-terms)).
  > "Search the Silesian digital libraries for my family before 1939." · "Is there a school report or address book from Siedlce that names them?"

  ```bash
  python3 scripts/library_search.py search "Kowalski" --years 1900-1939
  python3 scripts/library_search.py libraries --region śląskie
  ```
- **`nobility-research`** tests whether an ancestor was noble and which document says so. It starts from the acts you already have (was the man really titled *urodzony*, and whom else did that priest call so?), then checks the village, the armorials (Boniecki, Uruski, Niesiecki, with volume lookups and links), the legitimation lists of each partition and the archives that hold the files. It takes a family legend apart clause by clause and gives a plain verdict, including "nothing points to it". It covers the Polish-Lithuanian szlachta for now; other countries can be added.
  > "Grandma said we were szlachta. Is it true?" · "Whose coat of arms is on this signet ring?"

## Automated access, robots.txt and site terms

Many of the archives and libraries these skills search don't approve automated traffic. Some say so in their `robots.txt`, some in their terms of use, and a few block Claude's agents by name. Whether to automate searches on them is **your decision**, so every skill asks once, at the start, which approach you want and saves it in `findings.json` (`meta.automation`) so all the skills follow it:

| Approach | `meta.automation` / `--robots` | What Claude does |
|---|---|---|
| Respect everything | `strict` | Follows every `robots.txt` rule and the site's terms. Mostly ready-made search links and query URLs for you to open; automation only where a site clearly allows it. |
| Automate where Claude isn't limited | `explicit` (default) | Searches automatically except where `robots.txt` names Claude's agents or closes the whole site; those get one-click links. |
| Your responsibility | `ignore` | Ignores `robots.txt` and doesn't check terms of use. You are responsible for how the sites are used. |

In every approach, CAPTCHAs, bot checks, logins, paywalls and country blocks still stop a search and you get a link instead: the skills never get round them. Geneteka is never scripted (no fetches or scripted form submits), because it serves scrambled decoy rows to scripts and throttles your IP; only with `ignore` may Claude search it at human pace in your own logged-in browser, stopping at the first CAPTCHA or throttle. Requests are always paced politely (at least 1 s per site).

## Install

### Claude Desktop / claude.ai

1. Download **[genealogy-research.skill](https://github.com/tajchert/genealogy-research/releases/latest/download/genealogy-research.skill)** from the latest release.
2. In Claude, open **Settings → Capabilities**, make sure **Code execution** is on, then under **Skills** choose **Upload skill** and pick the file.
3. Start a new chat and describe who you're looking for. The skill switches on by itself whenever you talk about ancestors, family trees, metryki, GEDCOM and similar topics.

If your Claude asks for a `.zip`, download [genealogy-research.zip](https://github.com/tajchert/genealogy-research/releases/latest/download/genealogy-research.zip) instead. It's the same file.

The side skills are separate uploads: [old-photo-search.skill](https://github.com/tajchert/genealogy-research/releases/latest/download/old-photo-search.skill) and [newspaper-archive-search.skill](https://github.com/tajchert/genealogy-research/releases/latest/download/newspaper-archive-search.skill) and [digital-library-search.skill](https://github.com/tajchert/genealogy-research/releases/latest/download/digital-library-search.skill) and [nobility-research.skill](https://github.com/tajchert/genealogy-research/releases/latest/download/nobility-research.skill) (`.zip` copies are attached to the release too).

### Claude Code, Cursor, Codex and other agents ([skills CLI](https://github.com/vercel-labs/skills))

```bash
npx skills@latest add tajchert/genealogy-research
```

This offers all five skills. The plugin below installs all five.

### Claude Code plugin marketplace

```
/plugin marketplace add tajchert/genealogy-research
/plugin install genealogy-research@genealogy-research
```

### Manual

Copy `skills/genealogy-research/` (and, if you want them, `skills/old-photo-search/`, `skills/newspaper-archive-search/`, `skills/digital-library-search/` and `skills/nobility-research/`) into your agent's skills folder, for example `~/.claude/skills/`.

**Works best with** a browser tool (Claude in Chrome, or computer use) so Claude can page through archive scans, and Python 3 for the bundled scripts. Both are optional: without a browser, Claude hands you links and reads the screenshots or PDFs you send back. Playwright (`pip install playwright && python -m playwright install chromium`) is optional too; it lets the side-skill runners search the browser-only portals such as NAC and periodika.lv.

---

## How a session goes

```
resume → intake → place the person → search indexes → open the scan → extract everything → correlate → record → next generation
```

1. **Resume.** Claude looks for an earlier `research_bundle.zip` or `findings.json` so it doesn't repeat searches.
2. **Intake.** It takes names, a GEDCOM, a spreadsheet, documents or a family story. With a GEDCOM it builds a research queue and shows the top 5 gaps on your direct line.
3. **Place the person.** It pins down the village by county, the partition and era, which parish or civil office served it that year (for each rite), and which archive holds the book now.
4. **Search indexes first.** You get a numbered table of Geneteka links to open in your own browser. Regional indexes and FamilySearch come next, then the scans themselves.
5. **Extract everything.** From each record it takes the parents, the mother's maiden name, ages, godparents and witnesses, marginal notes and a full citation.
6. **Decide and record.** Confidence is set per fact, and findings go into `findings.json`.
7. **Deliver.** You get the workbook, the corrected GEDCOM, letters, a "checks for you to run" list and the research bundle for next time.

It also has a **verification mode** for checking someone else's tree or chronicle against the records. Each item gets a verdict (✔ confirmed, ✎ corrected, ✗ refuted, ⚠ identity, ⌂ offline, ∅ not found).

## Which model should read the scans

Picks from two reading tests (Dec 2026):

| Task | Model |
|---|---|
| Quick search: find the act, read indexes | Claude Sonnet 5.6 · low |
| Detailed or critical reading | Claude Opus 5.6 · low |
| That failed, or the document is very important | Claude Opus 5.6 · medium |
| Triage of what is still in doubt, only when absolutely needed | Gemini 4 Neon · high |

Without Claude: Gemini 4 Neon · high or GPT-6.2 Sol · high.

Haiku 5.5 and GPT-6 Luna invent names and records, so don't use them for reading. Full results:
[`scan-model-benchmark.md`](docs/scan-model-benchmark.md).

## What's inside

```
skills/genealogy-research/
├── SKILL.md                 # the workflow and ground rules
├── references/              # loaded only when needed
│   ├── sources-poland.md              # national sources, which partition file to open
│   ├── sources-poland-<partition>.md  # russian, prussian (with Upper Silesia), galicia
│   ├── sources-20th-century.md        # post-1900, resettlement, USC requests, cemeteries
│   ├── sources-poland-occupations.md  # railway, post, mines, crafts, licences, residents' cards
│   ├── sources-poland-military.md     # WBH/CAW: soldiers, officers, decorations, card index
│   ├── sources-russia-military.md     # Russian Imperial army to 1917: officers, WWI losses
│   ├── sources-east.md                # Ukraine, Belarus, Baltics, Russia, Jewish lines
│   ├── sources-germany.md             # Germany and Switzerland
│   ├── sources-habsburg.md            # Czech lands, Austria, Slovakia, Hungary
│   ├── sources-france.md              # France, incl. Polish emigrants
│   ├── sources-benelux.md             # Belgium, Netherlands, Luxembourg, Monaco
│   ├── sources-catalogue.md           # tested sources: how to query them, which guide to open
│   ├── sources-<region>.md            # the other regional guides, from the Nordics to Oceania
│   ├── search-recipes.md              # Polish core sites, Geneteka hand-off, name variants
│   ├── search-other-sites.md          # 20th-century databases, MyHeritage photos and uploads, APIs
│   ├── archive-requests.md            # letters that get answered
│   ├── scan-viewers.md                # reading scans in the browser
│   ├── reading-records.md             # formats by era, checklist, reading rules
│   ├── reading-<language>.md          # latin, polish, russian, german: vocabulary, templates
│   ├── methodology.md                 # identity, confidence labels, conflicts, citations
│   ├── methodology-special-cases.md   # compiled trees, legends, surname studies
│   ├── findings-schema.md             # the findings.json format
│   ├── verification.md                # checking a tree: workflow and templates
│   ├── session-report.md              # report format
│   ├── deliverables.md                # tree page, poster, period maps, book
│   ├── parallel-work.md               # running research with subagents
│   ├── model-choice.md                # which model/effort reads scans best
│   ├── scripts.md                     # script options
│   └── ai-tools.md                    # Gramps/GEDCOM/WikiTree MCP servers
├── scripts/                 # Python 3, standard library only (extras optional)
├── assets/sources/          # catalogue of record sources worldwide (JSON, one file per region)
└── assets/browser/          # JS helpers for archive scan viewers

skills/old-photo-search/
├── SKILL.md
├── references/              # sources by region, search recipes, dating & identifying, handling & rights
└── scripts/                 # photo_search.py, photo_search_links.py, photo_catalog.py, portals/

skills/newspaper-archive-search/
├── SKILL.md
├── references/              # portal routing, sources (Poland & East, West & diaspora, world), OCR & names, citing
└── scripts/                 # newspaper_search.py, name_forms.py, newspaper_links.py, portals/

skills/digital-library-search/
├── SKILL.md
├── references/              # libraries by region, dLibra API, index and article APIs
├── assets/libraries.json    # the registry of Polish digital libraries
└── scripts/                 # library_search.py, registry.py, dlibra_client.py, portals/

skills/nobility-research/
├── SKILL.md
└── references/              # Poland-Lithuania: status words and law, armorials and databases, archives by partition
```

### Scripts

| Script | What it does |
|---|---|
| `gedcom_research_queue.py` | Turns a GEDCOM into a research queue: generations from the root person, each gap with year windows and Geneteka region |
| `gedcom_patch.py` | Corrects your own GEDCOM from findings: same IDs, old values kept as notes, idempotent, with change log and validation |
| `findings_to_gedcom.py` | Builds a findings-only GEDCOM 5.5.1 with sources, witnesses and godparents |
| `findings_to_xlsx.py` | Builds the findings workbook (People, Records, Research log, To-do, Assumptions) |
| `geneteka_url.py` | Generates numbered Geneteka search links for you to open |
| `parse_geneteka_pdf.py` | Parses your Geneteka print-to-PDFs back into rows |
| `record_sources.py` | Finds and queries record sources in Poland and abroad (births, marriages, deaths, cemeteries, migration, war and persecution), most without an account; `--check` re-tests them live |
| `record_access.py` | Says whether a record is archival or still at the civil registry, and who may order it |
| `gedcom_photos.py` | Lists photos attached in a GEDCOM export, with the people on them |
| `period_map.py` | Marks places on a real map from the time (16 series covering Poland and its neighbours, 1796–1947) and writes an SVG for a book or poster. The maps are for non-commercial use |

**Side skills:**

| Script | What it does |
|---|---|
| `photo_search.py` | Runs the automatable photo portals for a place and years in parallel and prints one numbered, cited hit list; walled portals get a one-click link |
| `newspaper_search.py` | Runs the automatable newspaper portals for a name and years, marks name matches, and saves the OCR of the top hits. Advanced search (phrase, proximity, boolean, wildcards, exact date range, title, place of publication, language, sort) is translated into each portal's own syntax; `--explain` shows it; `--country` picks the portals of a country or US state |
| `photo_search_links.py` | Numbered photo-search links across portals for a place (old and new names) and years; `--fetch` adds Europeana and Commons hits |
| `photo_catalog.py` | Lists a folder of your scanned photos, pairs fronts with backs, and reads scan dates and sizes |
| `gov_places.py` | Historical names of a place (German, Polish, Russian…) from the GOV gazetteer; used by `newspaper_search.py --place-forms` |
| `name_forms.py` | Every form of a name to search for: case endings, maiden names, old spellings, German and Cyrillic forms, OCR misreadings |
| `newspaper_links.py` | Numbered newspaper-search links across portals with reachability notes; `--fetch` queries Europeana's newspaper collection |
| `library_search.py` | Searches Polish digital libraries, the FBC index and Polona for a name or phrase and years, reads item text, lists the libraries in the registry and checks which are reachable |

Optional extras: `openpyxl` for `.xlsx` output (without it the workbook is written as CSV files), and `pdftotext` (poppler) or `pdfplumber` for parsing PDFs.

### Privacy

- Claude researches deceased people only. Anyone born within about 100 years with no known death is treated as possibly living and is not looked up.
- In family-facing outputs, a living person appears as name, birth year and relationship only.
- In anything public, living people are left out entirely.

## Development

```bash
./scripts/build-skill.sh       # builds dist/<skill>.skill (+ .zip) for every skill in skills/
claude plugin validate .       # checks the plugin marketplace manifest
./scripts/check.sh             # every offline check, also run by CI
```

Pushing a `v*` tag runs `.github/workflows/release.yml`, which smoke-tests the scripts, builds the bundles and attaches them to the GitHub release. The download links above point there.

Contributions are welcome, especially source notes for regions the skill covers thinly, corrections to archive URLs that have moved, and lessons from your own research sessions. Please keep changes to `SKILL.md` short: detail belongs in `references/`.

## Disclaimer

This project is not affiliated with Geneteka / PTG, the Polish State Archives, FamilySearch, MyHeritage, Ancestry or any archive mentioned. Follow each site's terms of use. Claude can misread handwriting, so check every key fact against the scan, which is exactly what the skill's citations are for.

## License

[MIT](LICENSE)
