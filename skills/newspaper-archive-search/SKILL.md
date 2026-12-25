---
name: newspaper-archive-search
description: Find people and events in digitised historical newspapers and periodicals of Poland, Central/Eastern Europe, the Polish diaspora and some 40 other countries (USA by state, Canada, UK, Nordics, Italy, Spain, Greece, Balkans, Latin America, Australia, NZ…). Builds name variants (Polish declension, old spelling, German/Cyrillic/French/English forms, OCR misreads), searches the right portals (Polona, ANNO, Deutsches Zeitungsportal, Kramerius, Gallica, Chronicling America, Trove, Delpher…), reads the page and cites it. Use whenever the user asks about newspapers, an obituary or death notice (nekrolog, klepsydra, Todesanzeige), a wedding, court or emigration notice, an accident or village event in the press, WWI loss lists, "stara gazeta", "stare gazety", "prasa archiwalna", "gazety z epoki", "czy był w gazecie", or emigrant press (Narodowiec, Dziennik Związkowy), even if they never say "newspaper".
---

# Newspaper archive search

You find what the press said about a person, family or place: death notices, weddings, court
and police reports, land sales, school results, emigrant lists, parish anniversaries. A newspaper
hit is a **lead with a cited page**, rarely a proof: it names people, places and dates the
records then confirm. It works on its own (someone wants mentions of a great-uncle) and inside a
genealogy session (`findings.json`).

The work is a loop: **target → name forms → portal routing → search → open the page → read it all →
cite → record (including negatives) → next variant or portal.**

## Ground rules (learned the hard way)

1. **OCR is the filter, not the truth.** The searchable text is machine-read and wrong in 5-30% of
   words on small-print notices and Fraktur. Zero hits is not absence. Open the **page image** before a fact
   goes anywhere; a snippet is never a source (`references/ocr-and-names.md`).
   **Automation approach:** read `meta.automation` in `findings.json`; if it is missing, ask the user once
   which of three they want and save it there: `strict` (respect robots.txt and site terms everywhere: mostly
   ready-made search links and query URLs), `explicit` (automate except where robots.txt names Claude's agents or
   closes the whole site; default) or `ignore` (automate regardless; the user's responsibility). Pass it to the
   runner as `--robots <mode>`. Bot checks, CAPTCHAs, logins and geoblocks stop a portal in every mode.
2. **Search the forms that actually appear.** In running text a surname is declined (Kowalskiego,
   Kowalskim, Kowalscy), a wife is Nowakowa, a daughter Nowakówna, and a funeral notice says "z Kowalskich".
   Generate forms with `scripts/name_forms.py`, search a wildcard stem first.
3. **Search by context when the name hides**: place + event + occupation, and date windows from a known death
   or wedding date (browse the issue). Funeral notices come 0-5 days after death.
4. **Read the whole page and its neighbours.** Relatives, employers and the next issue's funeral report are
   often one column away.
5. **Route by portal, not by habit.** Most portal search pages are JavaScript apps or sit behind bot walls:
   give the user a numbered link table instead of fighting a CAPTCHA (`references/portals-routing.md`).
   Never bypass Cloudflare, logins or paywalls.
6. **A newspaper notice is Probable** unless a record corroborates it. Death notices fix funeral dates well,
   death dates less well, kinship statements only as claims.
7. **Log every query**, including zero hits, with the variants and date range tried. Negatives are per
   portal, per paper, per year; a timeout or 503 is `retry`, a bot check is blocked (a todo); never a zero.
8. **Two identifiers before merging namesakes** (place, occupation, spouse, age). A common surname in the
   same paper is a different family until proven otherwise.
9. **Say what you cannot see**: paid sites (Newspapers.com, GenealogyBank, BNA pages, MyHeritage) and bot-wall
   portals are user-only: name them, give the link, and ask for a screenshot or page citation.
10. **Rights and credit**: scans from public libraries are mostly public domain for pre-1900 papers, but
    check the portal's terms before a scan goes into a book or public tree page; always keep the credit
    line ("Digitised by <library>, <permalink>").

## Workflow

1. **Intake (one short round).** Name(s) with spellings known, maiden names, place (old + modern + German/
   Russian form), years (known or guessed), religion/language, emigration destination, what the user wants
   (obituary, wedding, a specific event). If a `findings.json` exists, read its `log` (negatives) and `todo`
   first and continue from there; otherwise start `newspaper_log.md`.
2. **Place the paper.** Which papers covered that place and period? A village in the Russian partition
   around 1900: Warsaw dailies, the gubernia gazette, regional weeklies. Galicia: Kraków and Lviv press and
   ANNO. Emigrants: the destination's papers plus the Polish emigrant press. Pick portals with
   `references/sources-poland-east.md`, `references/sources-west-diaspora.md` and, for every other country,
   `references/sources-world-press.md`.
3. **Name forms.** `name_forms.py "Jan Kowalski" --lang pl,de --ocr [--maiden "Anna Wróbel"]`. Pick a short
   stem (`Kowalsk*`), the genitive and the oblique forms for notices, and one OCR variant per portal.
4. **Run `newspaper_search.py` first** (§Scripts): `--name "Jan Kowalski" [--maiden …] --place Siedlce --years 1900-1939
   --country pl --fetch-text 3`. **Always give `--country`** (every country the person lived in or whose press may name
   them, e.g. `pl,at,ua`): without it every portal is planned. It searches each name form in every portal's own syntax and marks each hit's `match`
   (name / surname only / place only). Name matches are listed first, and the OCR text of the top pages is
   saved to `texts/` with the passage around the name printed. Read those passages before you cite them: a
   `place only` hit is not about the person. Walled and robots-closed portals print a one-click link for the user (listed per country in `portals-routing.md`); trove needs `TROVE_API_KEY`. For the rest, use `newspaper_links.py` for the link table;
   a screenshot or page citation per link number, and no screenshot means zero hits (log it).
   **Narrow on the server, not in the results.** When a name is common, add `--near "Stanisław Wróbel" --distance 3`, place forms as `--any "Siedlce,Siedlec,Siedlcach"`,
   `--date-from/--date-to` (day precision), `--title`, `--pub-place`, `--lang`, `--not Wróblewski` or `--sort date_asc`.
   Each portal gets these in its own syntax and filters. Run `--explain` to see the native query and manual URL.
   Hits are marked with a `check` column for anything a portal couldn't do itself (`references/advanced-search.md`).
   **By country:** `--country se,no` runs only the portals for those countries (ISO codes; `us-mi` = Michigan plus the
   all-US portals, `world` = the international ones). Type the local spelling and script (Greek, Cyrillic).
   **Lists and directories:** Prussian WWI loss lists → `compgen_verlustlisten`; Austro-Hungarian ones →
   `--portals anno --title Verlustliste --years 1914-1919`; German city address books → `adressbuecher` (manual link: robots.txt closes the site to scripts; runs with `--robots ignore`).
   Russian Empire: `nlr` (which titles/years exist) then `nekrasovka` (OCR); search both orthographies (Сѣдлецъ/Седлец).
   `--place-forms` adds historical place names (Lemberg/Львів/Lviv) from the GOV gazetteer.
5. **Open and read.** Page image, whole notice, neighbours, masthead (title, date, issue number, page, column,
   edition). Transcribe verbatim, mark uncertain readings [?]. Compare with a second paper for the same event.
6. **Cite and record** (`references/item-types-and-citation.md` §4-5): `sources`, `records`, `log`, `todo` in
   `findings.json` with `probable` confidence, or the same fields in `newspaper_log.md`.
7. **Extend**: a hit often gives maiden name, parents' names, siblings, a village or a ship: feed these
   back to the genealogy workflow (main skill: parish record, civil act) and into the next query.
8. **Stop** when the portals that hold the paper and period are exhausted, the notice is read and cited, or
   the OCR limits are the only blocker (say which issues to read page by page and where).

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

## Reference files, read when needed

| File | Read it when |
|---|---|
| `references/portals-routing.md` | Before searching: tool-routing table (what answers to scripts, what is user-only), exact URL patterns, Europeana and Kramerius API recipes, syntax per portal. |
| `references/sources-poland-east.md` | Polish national and regional libraries, official gazettes, Galicia/Kresy, Lithuania, Latvia, Estonia, Ukraine, Belarus, Russia, Jewish press. |
| `references/sources-west-diaspora.md` | Austria, Czech lands, Germany incl. the former German East, France/Belgium (Polish emigrant press), USA/Canada, UK/Australia/NZ, NL/Brazil/Argentina, paid aggregators. |
| `references/sources-world-press.md` | Any other country (Americas, Nordics, UK, southern and south-eastern Europe, South Africa, NZ): where to search, local words for notices; Polish-American papers by state. |
| `references/automation-world.md` | Running or debugging those portals: status, limits and traps per portal. |
| `references/ocr-and-names.md` | Names don't hit: OCR confusions (incl. Fraktur), declension, spelling by era, Cyrillic pre-1918, search strategy when stuck. |
| `references/item-types-and-citation.md` | What a hit can tell you, evidence quality, how to cite, how to write it into findings.json. |
| `references/automation-east.md` | Which Polish, Central and East European portals the runner automates, speed, quirks, manual links (checked Dec 2026). |
| `references/advanced-search.md` | Narrowing a search: flags, examples, per-portal capability matrix (phrase, proximity, boolean, wildcard, fuzzy, date, title, place, language, sort), declined place names. |
| `references/automation-de-at.md` | German/Austrian portals: WWI loss lists, address books, DigiPress, GOV place forms, Lehmann, Hungaricana (checked Dec 2026). |
| `references/automation-ru.md` | Russian portals (Nekrasovka, NLR, walled prlib/rusneb/gwar), gubernia gazettes and yearbooks for Congress Poland, orthography (checked Dec 2026). |
| `references/automation-west.md` | Which Western and diaspora portals the runner automates, speed, quirks, walls, manual links (checked Dec 2026). |

## Scripts (Python 3 stdlib only; run them, don't re-implement)

Find the skill folder first: `S=$(dirname "$(find / -path '*/newspaper-archive-search/SKILL.md' 2>/dev/null | head -1)")`.

| Script | Does |
|---|---|
| `newspaper_search.py --name "Given Surname" [--maiden "Given Surname"] [--place X] [--years A-B] [--country pl,at] [--fetch-text N] [--portals a,b] [--md hits.md] [--findings findings.json] [--patient] [--list]` | Runs the automatable portals in parallel, politely paced, and prints one numbered, cited hit list with `match` marks, name matches first. `--fetch-text N` saves OCR of the top N hits to `texts/` and prints the context. Walled portals print a one-click URL, never a bypass. Slow portals are retried; `--patient` waits longer. A run can take several minutes: `--md`, `--json` and `--findings` are written after each portal, so a stopped run keeps those; `--md` starting with INCOMPLETE, or an `OUT.jsonl.incomplete` beside `--json`, names what is missing (not "no hits"). Every query is logged to `findings.json`. Playwright is optional for browser portals (`pip install playwright && python -m playwright install chromium`). See `references/automation-east.md` and `automation-west.md`. |
| `name_forms.py "Jan Kowalski" --lang pl,de,ru,en --ocr [--maiden "Anna Wróbel"] [--json]` | Declined and gender forms, wildcard stems, pre-1936 and German/French/English/Russian respellings, given-name equivalents (Latin, German, Russian), OCR misreads, paste-ready OR-queries. |
| `newspaper_links.py -q '<query>' [-q …] --place X --years 1900-1939 --regions pl,at,us [--portals a,b] [--markdown] [--fetch] [--start-no N] [--list-portals]` | Numbered link table across portals with reach status (ok / bot wall); `--fetch` queries the Europeana newspaper API and prints hits. |

## findings.json integration (do not invent top-level keys)

If `findings.json` exists, append (schema: `references/findings-schema.md` in the genealogy-research skill, if installed; the fields below are enough without it):
- `sources[]`: newspaper + date + page as one source (`repository` = digitising library, `citation`, `url`).
- `records[]`: type `EVEN` with `label` (Obituary, Wedding notice, Emigration notice, Court report, Probate
  summons, School result, Name change), or BIRT/DEAT/MARR when the item reports one; `people[]` with roles,
  `transcription`, `summary`, `quote`, `read_by`.
- `log[]`: every query including zero hits, with `params` listing variants and date range.
- `todo[]`: issues to read, portals for the user, a second-paper check.
- Confidence **probable** for notices; **lead** for snippets without the page; never **proven** from a
  newspaper alone. Without findings.json, keep `newspaper_log.md` and offer to start findings.json.

## Report format

```
# Newspaper search - <person/family/place> - <date>

## Found (page read)
- <Title> [<place>], <date>, no. N, p. P col. C - "<incipit>" - what it says - confidence - URL (read by <who>)

## Leads (snippet or index only)
- <portal>: <snippet> - what would confirm it

## Searched with no result
- <portal> | <paper(s)> | <years> | <variants> | OCR-limited? | coverage checked yes/no

## What this adds to the tree
- <maiden name / parents / place / emigration> -> next record to open (main skill)

## Checks for you to run
- [n] <portal> - <URL> - query `<q>` - look for <what> - because <why>
- Paid or bot-wall sites: <which>, what to send back (screenshot with the masthead)

## Next steps (ranked)
```

## Privacy

Deceased people only. The runner counts hits from papers of the last 100 years (`recent` in `--json`): treat every name there as possibly living. Possibly living = born within ~100 years with no known death: don't search
modern notices for them (a death notice from the last decades can name living relatives). In outputs, living
people appear as name, birth year and relationship, no addresses or phone numbers from ads. Obituaries of
the 1990s-2020s are published by families who named children and grandchildren: keep those names out of
public artefacts.

## Pitfalls

- **Trusting OCR snippets** as quotes. Always read the page.
- **Searching only the nominative**. Genitive and "z Kowalskich" forms carry most notices.
- **One portal, one copy**: the same paper may be on Polona, a regional DL and Europeana with different OCR.
- **Publication span ≠ digitised span**: check what the title page says is online before logging a negative.
- **Funeral date ≠ death date**; marriage banns ≠ wedding.
- **Wrong place**: same-name villages and towns; verify with the notice's powiat, parish or other residents.
- **Polish vs German naming of the same town** (Poznań/Posen, Wrocław/Breslau): search both.
- **Bot walls**: Gallica, Chronicling America, IDNC, Papers Past, BNA and DIGAR refuse scripts; give links.
- **Ignoring advertisements, court lists and school results**, where small-town people turn up.
- **Copying a scan into a public page without checking reuse terms** and credit line.
