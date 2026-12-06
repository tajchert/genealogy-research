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
- **Proof, not name matches.** Every fact gets a confidence label (Proven, Almost certain, Probable, Lead, Disproven) and a full citation: archive, fonds, unit, act number, scan link and who read it. An uncertain reading stays a hypothesis.
- **It reads the scans.** It covers handwritten Latin, Polish, Russian (with Julian/Gregorian dates) and German records, with vocabulary lists, name equivalents (Adalbertus = Войцех = Wojciech) and rules for ambiguous place names.
- **It never loses work between sessions.** Everything goes into one `findings.json`, including searches that found nothing. Next time you attach the research bundle and Claude picks up where it stopped.
- **You get files you can use.** It corrects your own GEDCOM in place (same IDs, old values kept as notes, plus a change log) and also produces an Excel workbook, letters to archives and, if you want, a tree page, poster or family book.
- **It respects the sites.** It never scrapes Geneteka, which serves decoy rows to bots and throttles your IP. Instead you get one-click links to run yourself, and Claude parses the PDFs you send back.
- **Privacy is built in.** It researches deceased people only, and living relatives are reduced or left out of anything you share.

**Coverage:** today's Poland (all three partitions, Upper Silesia, post-1945 resettlement), the former Kresy, Galicia, Ukraine, Belarus, Lithuania, Latvia, Estonia, Czech lands, Austria, Germany (including the former German East), and Polish emigrants to France, Belgium and Germany.

## Install

### Claude Desktop / claude.ai

1. Download **[genealogy-research.skill](https://github.com/tajchert/genealogy-research/releases/latest/download/genealogy-research.skill)** from the latest release.
2. In Claude, open **Settings → Capabilities**, make sure **Code execution** is on, then under **Skills** choose **Upload skill** and pick the file.
3. Start a new chat and describe who you're looking for. The skill switches on by itself whenever you talk about ancestors, family trees, metryki, GEDCOM and similar topics.

If your Claude asks for a `.zip`, download [genealogy-research.zip](https://github.com/tajchert/genealogy-research/releases/latest/download/genealogy-research.zip) instead. It's the same file.

### Claude Code, Cursor, Codex and other agents ([skills CLI](https://github.com/vercel-labs/skills))

```bash
npx skills@latest add tajchert/genealogy-research
```

### Claude Code plugin marketplace

```
/plugin marketplace add tajchert/genealogy-research
/plugin install genealogy-research@genealogy-research
```

### Manual

Copy `skills/genealogy-research/` into your agent's skills folder, for example `~/.claude/skills/`.

**Works best with** a browser tool (Claude in Chrome, or computer use) so Claude can page through archive scans, and Python 3 for the bundled scripts. Both are optional: without a browser, Claude hands you links and reads the screenshots or PDFs you send back.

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

## What's inside

```
skills/genealogy-research/
├── SKILL.md                 # the workflow and ground rules
├── references/              # loaded only when needed
│   ├── sources-poland.md            # by voivodeship, partition, religion; Upper Silesia
│   ├── sources-20th-century.md      # post-1900, resettlement, USC requests, cemeteries
│   ├── sources-east.md              # Ukraine, Belarus, Baltics, Russia, Jewish lines
│   ├── sources-germany-central.md   # German, Czech, Austrian, Slovak/Hungarian lines
│   ├── sources-france.md            # Polish emigrants to France and Belgium
│   ├── search-recipes.md            # tool routing, Geneteka hand-off, name variants
│   ├── scan-viewers.md              # reading scans in the browser
│   ├── reading-records.md           # formats by era, vocabulary, place-name ambiguity
│   ├── methodology.md               # identity, confidence labels, conflicts, citations
│   ├── findings-schema.md           # the findings.json format
│   ├── deliverables.md              # tree page, poster, book, report templates
│   ├── parallel-work.md             # running research with subagents
│   └── ai-tools.md                  # Gramps/GEDCOM/WikiTree MCP servers
├── scripts/                 # Python 3, standard library only (extras optional)
└── assets/browser/          # JS helpers for archive scan viewers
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
| `record_access.py` | Says whether a record is archival or still at the civil registry, and who may order it |
| `gedcom_photos.py` | Lists photos attached in a GEDCOM export, with the people on them |

Optional extras: `openpyxl` for `.xlsx` output (without it the workbook is written as CSV files), and `pdftotext` (poppler) or `pdfplumber` for parsing PDFs.

### Privacy

- Claude researches deceased people only. Anyone born within about 100 years with no known death is treated as possibly living and is not looked up.
- In family-facing outputs, a living person appears as name, birth year and relationship only.
- In anything public, living people are left out entirely.

## Development

```bash
./scripts/build-skill.sh       # builds dist/genealogy-research.skill (+ .zip) for Claude Desktop
claude plugin validate .       # checks the plugin marketplace manifest
```

Pushing a `v*` tag runs `.github/workflows/release.yml`, which smoke-tests the scripts, builds the bundle and attaches it to the GitHub release. The download links above point there.

Contributions are welcome, especially source notes for regions the skill covers thinly, corrections to archive URLs that have moved, and lessons from your own research sessions. Please keep changes to `SKILL.md` short: detail belongs in `references/`.

## Disclaimer

This project is not affiliated with Geneteka / PTG, the Polish State Archives, FamilySearch, MyHeritage, Ancestry or any archive mentioned. Follow each site's terms of use. Claude can misread handwriting, so check every key fact against the scan, which is exactly what the skill's citations are for.

## License

[MIT](LICENSE)
