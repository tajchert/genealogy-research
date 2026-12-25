---
name: digital-library-search
description: Search Polish digital libraries (biblioteki cyfrowe) for printed sources on family and local history - some 50 regional and university dLibra libraries at once, plus Polona, the FBC union index, CRISPA and Internet Archive copies. Finds old books, address and telephone books, calendars, clergy lists, school reports, armorials and maps, reads the scanned text of a hit and cites it. Use whenever the user mentions "biblioteka cyfrowa", dLibra, FBC, "stare książki", kalendarze, schematyzmy, herbarze, "księga adresowa", "spis abonentów", "sprawozdania szkolne" or a Polish digital library by name (Jagiellońska, Śląska, Mazowiecka, Podkarpacka…), pastes a link to one, asks which library holds something about a place, or wants a person or village looked up in old Polish books and directories, even if they never say "digital library".
---

# Digital library search

You find what printed and scanned sources in Polish digital libraries say about a person, family or place, read the
page, and cite it. The work is a loop: **choose libraries → search → read the text → check the scan → cite → record
(also what was not found and not searched) → next query.**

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

## Ground rules

1. **The scanned text is machine-read.** Names are misread, columns run together. Zero hits is not absence, and a snippet is
   not a source. Open the scan before a fact goes anywhere.
2. **Say what was not searched.** Every `search` ends with the libraries that did not answer, are closed to scripts, or could
   not apply a filter, with a link each. Pass these on to the user; never write "not in any library".
3. **Never get round a wall.** A bot check, CAPTCHA, login or certificate error stops the script: give the link and ask for a
   screenshot or a page number.
4. **Automation approach:** read `meta.automation` in `findings.json`; if missing, ask the user once and save it there:
   `strict` (honour every robots.txt rule: mostly links), `explicit` (default: skip sites that close themselves or name AI
   agents) or `ignore` (automate anyway, the user's responsibility). Pass it as `--robots <mode>`.
5. **Many queries: use `batch`, not parallel runs.** Libraries are asked in parallel, each host about once a second. Two runs
   at once share that pace and gain nothing.
6. **Two identifiers before a hit is your person** (place, occupation, spouse, age). A surname in an address book is a lead.
7. **A compilation is not a record.** Armorials, local histories and calendars copy others: note what they cite and look for that.

## Workflow

1. **Intake.** Names and spellings, places (then and now, Polish/German), years, occupation, religion, and what the user wants. With a
   `findings.json`, read its `log` and `todo` first.
2. **Choose libraries.** Start with the region, then all. `libraries --region mazowieckie` shows what they hold;
   `references/libraries-guide.md` has the same by region with access notes. A library's region is where it is, not all it covers:
   Kresy and emigrant material sits everywhere.
3. **Pick the publication for the period**: address and telephone books, clergy lists (schematyzmy), official calendars, school
   reports, trade lists, local weeklies. Queries for each: guide, section 3.
4. **Search**, twice for most questions:
   - in the scanned text: `search --name "Jan Kowalski" --place Radom --years 1900-1939 --fetch-text 3`
   - in the descriptions, to find the book itself: `search '"księga adresowa" (Radom OR Radomia)' --metadata-only`
5. **Read.** `text '<link>' --find 'Kowalski|Kowalska'` prints the passages with scan numbers; `--pages 12-14` reads around them.
   "Searched pages 1-40 of N only" is no negative: run the `--pages` it names. `item '<link>'` gives title, date, files and a
   ready citation. dLibra and Polona links both work; quote them.
6. **Check the scan**: `page '<link>' 12` saves it full size; open the picture. In a list, save the page with its heading too.
   Read surname, neighbours, title page with year. Transcribe verbatim, doubtful letters [?]. Never use the viewer's
   download link: robots.txt closes it.
7. **Cite and record** (below), then follow what the hit gives: street, trade, parish, spouse → next query or `genealogy-research`.
8. **Stop** when the libraries for the region and period are searched and the rest is a link list for the user.

## Query tips

- Words, `"exact phrase"`, `(a OR b)`, `-word`, `Kowalsk*`, `"Jan Kowalski"~5` (within 5 words). Quote the whole query in the shell.
- Most libraries match word stems: Kowalski also finds Kowalskiego and Kowalska. The small ones on dLibra 5 (Inowrocław,
  Zamość, Stalowa Wola, Płock…) don't: write `(Kowalski OR Kowalskiego)`, or use `--name`, which adds the genitive. Place names
  and old spellings: add the forms yourself (`(Radom OR Radomia OR Radomiu)`, `szematyzm`, `gimnazyum`, `Breslau`).
- Plain words only have to occur somewhere in the same volume. `--name` wants given name and surname close together, in either
  order. "unknown" in the `match` column means the name was not seen yet: `--verify 10` reads the first ten such hits. A common surname needs a place, a trade or a title.
- Polona has no OR next to other words: the script sends one request per combination, at most 6 for the press and 6
  for the rest. "Not sent" means more: split the query.
- `--title` on dLibra 5 is checked on the first 45 hits only, and a title id does not work there; the run says so under "not searched".
- With `--years`, the count may be marked "before the filters": the library can't filter and only its first hits were checked.
  Narrow with a word (place, title) and raise `--per-library`, or use the link.
- Drop `--type` when nothing comes back: address books and calendars are often filed under "other".
- `--explain` shows the native queries and links without searching.

## What is searched

| Portal | What | Default |
|---|---|---|
| `dlibra` | the dLibra libraries useful for genealogy, text and descriptions (`--libraries`, `--region` to narrow) | yes |
| `fbc_index` | descriptions of 8.7 million objects from most Polish digital libraries, up to May 2025; also covers libraries closed to scripts | yes |
| `polona` | National Library, scanned text only: left out with `--metadata-only` (link given) | yes |
| `ia_texts` | Internet Archive copies, also of walled or closed Polish libraries, with text; slow | `--portals` |
| `crispa` | University of Warsaw Library, text; up to 30 s for common words | `--portals` |
| `bibliotekanauki` | modern scholarly articles on places, families, parishes | `--portals` |
| `bn_bibs` | National Library catalogue: articles in periodicals, postcards; no scans | `--portals` |

Checked Dec 2026. A default search takes about half a minute. **Not searched**: libraries whose robots.txt closes them (for example
Mazowiecka and Polonijna: link plus `fbc_index`), sites with a bot wall, museum and archive portals without an adapter
(guide, sections 2 and 7), scans without machine-read text (only their descriptions), anything behind a login. Kujawsko-Pomorska (`kpbc`) and FBC show a browser check on their web pages, while their search API is open
without one: the scripts use only the API, the user opens the pages.

## What needs the user

- Links under "not searched", numbered, with the query and what to look for. No answer from the user means not searched, not zero.
- Szukaj w Archiwach, Genealogia w Archiwach and other archive portals: by hand, see the guide.
- Copies readable only on the library's own terminals: the library or an interlibrary request.

## Scripts (Python 3 standard library; run them, don't re-implement)

`S=$(dirname "$(find / -path '*/digital-library-search/SKILL.md' 2>/dev/null | head -1)")`, then `python3 $S/scripts/library_search.py`:

| Command | Does |
|---|---|
| `search [QUERY] [--name "Given Surname"] [--place X] [--years A-B] [--region R] [--libraries ids] [--skip-libraries ids] [--portals p,q] [--metadata-only] [--fetch-text N] [--verify N] [--brief] [--per-library N] [--md out.md] [--findings findings.json]` | Many libraries at once; one numbered list with dates and links, name matches first, then what was not searched. |
| `batch QUERIES.tsv OUTDIR [--retry-failed]` | Lines of `name<TAB>search arguments`: a file per query, `summary.tsv` (query x library). Same command continues a stopped run and repeats searches nobody answered; `--retry-failed` also repeats partly answered ones. |
| `item <link> [<link> …]` or `item <library> <id>` | Title, date, files, citation. |
| `text <link> [--find 'A\|B'] [--pages 2-4] [--max-pages N] [--max-mb N] [--out FILE]` | The scanned text with scan numbers. For a closed library, its Internet Archive copy when there is one. |
| `page <link> N [--out FILE\|DIR]` | Page picture into `scans/`; warns when too small to read. |
| `libraries [ids] [--region R] [--content newspapers] [--platform P] [--by-hand] [--json]` | The registry of Polish digital libraries: holdings, status, address. `--by-hand`: only those no script searches. |
| `check [ids] [--all]` | Asks each library now (under a minute) and shows where the registry is out of date. |

`search`, `item`, `text` and `page` exit 0 if anything could be asked, 1 if nothing could.

| Reference | Read it when |
|---|---|
| `references/libraries-guide.md` | Choosing libraries and document types; moved and closed addresses; limits; open APIs without an adapter. |
| `references/dlibra-api.md` | A dLibra library stops answering, or you need a search the script lacks. |
| `references/index-and-article-apis.md` | Working with FBC, Internet Archive, CRISPA, Biblioteka Nauki or the National Library catalogue. |

## findings.json (do not invent top-level keys)

`--findings` appends one `log` entry per portal with the query and what was not searched. Add yourself (schema:
`references/findings-schema.md` of `genealogy-research`). Without that skill or a `findings.json`, keep a `library_log.md` with
these fields:
- source: id, title, repository, citation, url
- record: id, source (its id), type, date, place, url, read_by, people (name, role), transcription, summary, quote
- log: date, person, question, source, params, result, negative (full, partial, non_informative, retry), coverage_checked, next
- todo: rank, question, where, site, needs, status

What goes where:
- `sources[]`: publication, year, page; `repository` = the digitising library, `citation`, `url` (the object's link).
- `records[]`: `people[]` with roles, `transcription`, `summary`, `quote`, `read_by`.
- `todo[]`: links for the user, volumes to page through.

Confidence: **lead** for a snippet, a description or unchecked machine-read text, and for a namesake with one identifier;
**probable** for a read page with two identifiers; **almost_certain** only when an independent source agrees; **proven** needs a
record of the event, not a printed list. **user_tree** and **disproven** as in the main skill.

Citation: `Author, Title, place year, p. N; <library>, <link> (accessed <date>)`. Page N is the printed page; if you
only have the scan's number, write "scan N". Check the item's rights before a scan goes into a book or public page.

## Report

Found (page read) → leads (snippet or description only) → searched without result (portal, words, years) → not searched, with
numbered links → next steps. Keep the four "nothing" cases apart: no hits, hits not opened, did not answer, not asked.

## Privacy

Deceased people only. Address and telephone books after about 1925 and any press of the last 100 years can name living
people: don't search for them, and keep them out of outputs beyond name, birth year and relationship (nothing at all in public ones).
