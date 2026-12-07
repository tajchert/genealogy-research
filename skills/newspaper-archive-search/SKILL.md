---
name: newspaper-archive-search
description: Search digitised historical newspapers for ancestors, family events and places in Poland, Central and Eastern Europe, and emigrant communities. Use for obituaries and death notices (nekrolog, klepsydra, Todesanzeige), weddings, court notices, gazettes, "stara gazeta", "prasa archiwalna", press mentions and emigrant newspapers such as Narodowiec and Dziennik Związkowy. Routes through Polona, dLibra, ANNO, Gallica, Chronicling America and other regional portals, searches name variants and OCR, then reads and cites the page.
---

# Newspaper archive search

You find what the press said about a person, family or place: death notices, weddings, court
and police reports, land sales, school results, emigrant lists, parish anniversaries. A newspaper
hit is a **lead with a cited page**, rarely a proof: it names people, places and dates the
records then confirm. It works on its own (someone wants mentions of a great-uncle) and inside a
genealogy session using its existing research record.

The work is a loop: **target → name forms → portal routing → search → open the page → read it all →
cite → record (including negatives) → next variant or portal.**

## Ground rules (learned the hard way)

1. **OCR is the filter, not the truth.** The searchable text is machine-read and wrong in 5-30% of
   words on small-print notices and Fraktur. Zero hits is not absence. Open the **page image** before a fact
   goes anywhere; a snippet is never a source (`references/ocr-and-names.md`).
   **Automation approach:** reuse the project preference or `meta.automation` in `findings.json`. If
   neither records a preference, ask once and save the choice in the research record: `strict`
   (respect robots.txt and site terms everywhere: mostly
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
   portal, per paper, per year.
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
   (obituary, wedding, a specific event). Resume from the project's search log and open items, or
   `findings.json` → `log` and `todo`. For standalone press research, use `newspaper_log.md`.
2. **Place the paper.** Which papers covered that place and period? A village in the Russian partition
   around 1900: Warsaw dailies, the gubernia gazette, regional weeklies. Galicia: Kraków and Lviv press and
   ANNO. Emigrants: the destination's papers plus the Polish emigrant press. Pick portals with
   `references/sources-poland-east.md` and `references/sources-west-diaspora.md`.
3. **Name forms.** `name_forms.py "Jan Kowalski" --lang pl,de --ocr [--maiden "Anna Wróbel"]`. Pick a short
   stem (`Kowalsk*`), the genitive and the oblique forms for notices, and one OCR variant per portal.
4. **Run `newspaper_search.py` on the portals likely to hold the paper** (see `--list` and `--portals`).
   Example: `--name "Jan Kowalski" [--maiden …] --place Siedlce --years 1900-1939
   --fetch-text 3`. It searches each name form in every portal's own syntax and marks each hit's `match`
   (name / surname only / place only). Name matches are listed first, and the OCR text of the top pages is
   saved to `texts/` with the passage around the name printed. Read those passages before you cite them: a
   `place only` hit is not about the person. Walled and robots-closed portals (chronam, gallica, paperspast, digar, jpress, prlib, rusneb, gwar, lehmann,
   hungaricana; delpher and adressbuecher unless `--robots ignore`) print a
   one-click link for the user; trove needs `TROVE_API_KEY`. For remaining manual searches, use
   `newspaper_links.py`. Ask for a screenshot or page citation for hits and link numbers for confirmed
   zeroes. Unreported links stay open.
   **Narrow on the server, not in the results.** When a name is common, add `--near "Stanisław Wróbel" --distance 3`, place forms as `--any "Siedlce,Siedlec,Siedlcach"`,
   `--date-from/--date-to` (day precision), `--title`, `--pub-place`, `--lang`, `--not Wróblewski` or `--sort date_asc`.
   Each portal gets these in its own syntax and filters. Run `--explain` to see the native query and manual URL.
   Hits are marked with a `check` column for anything a portal couldn't do itself (`references/advanced-search.md`).
   **Lists and directories:** Prussian WWI loss lists → `compgen_verlustlisten`; Austro-Hungarian ones →
   `--portals anno --title Verlustliste --years 1914-1919`; German city address books → `adressbuecher` (manual link: robots.txt closes the site to scripts; runs with `--robots ignore`).
   Russian Empire: `nlr` (which titles/years exist) then `nekrasovka` (OCR); search both orthographies (Сѣдлецъ/Седлец).
   `--place-forms` adds historical place names (Lemberg/Львів/Lviv) from the GOV gazetteer.
5. **Open and read.** Page image, whole notice, neighbours, masthead (title, date, issue number, page, column,
   edition). Transcribe verbatim, mark uncertain readings [?]. Compare with a second paper for the same event.
6. **Cite and record** (`references/item-types-and-citation.md` §4–5). Log the page, claim, reader and
   confidence in the research record. Carry material interrupted and unresolved searches into the to-do list.
7. **Extend**: a hit often gives maiden name, parents' names, siblings, a village or a ship: feed these
   back to the genealogy workflow (main skill: parish record, civil act) and into the next query.
8. **Stop** when the portals that hold the paper and period are exhausted, the notice is read and cited, or
   the OCR limits are the only blocker (say which issues to read page by page and where).

## Reference files, read when needed

| File | Read it when |
|---|---|
| `references/portals-routing.md` | Before searching: tool-routing table (what answers to scripts, what is user-only), exact URL patterns, Europeana and Kramerius API recipes, syntax per portal. |
| `references/sources-poland-east.md` | Polish national and regional libraries, official gazettes, Galicia/Kresy, Lithuania, Latvia, Estonia, Ukraine, Belarus, Russia, Jewish press. |
| `references/sources-west-diaspora.md` | Austria, Czech lands, Germany incl. the former German East, France/Belgium (Polish emigrant press), USA/Canada, UK/Australia/NZ, NL/Brazil/Argentina, paid aggregators. |
| `references/ocr-and-names.md` | Names don't hit: OCR confusions (incl. Fraktur), declension, spelling by era, Cyrillic pre-1918, search strategy when stuck. |
| `references/item-types-and-citation.md` | What a hit can tell you, evidence quality, how to cite, how to write it into findings.json. |
| `references/automation-east.md` | Which Polish, Central and East European portals the runner automates, speed, quirks, manual links (checked Dec 2026). |
| `references/advanced-search.md` | Narrowing a search: flags, examples, per-portal capability matrix (phrase, proximity, boolean, wildcard, fuzzy, date, title, place, language, sort), declined place names. |
| `references/automation-de-at.md` | German/Austrian portals: WWI loss lists, address books, DigiPress, GOV place forms, Lehmann, Hungaricana (checked Dec 2026). |
| `references/automation-ru.md` | Russian portals (Nekrasovka, NLR, walled prlib/rusneb/gwar), gubernia gazettes and yearbooks for Congress Poland, orthography (checked Dec 2026). |
| `references/automation-west.md` | Which Western and diaspora portals the runner automates, speed, quirks, walls, manual links (checked Dec 2026). |

## Scripts (Python 3 stdlib only; run them, don't re-implement)

Run scripts from the directory of the loaded `SKILL.md`.

| Script | Does |
|---|---|
| `newspaper_search.py --name "Given Surname" [--maiden "Given Surname"] [--place X] [--years A-B] [--fetch-text N] [--portals a,b] [--md hits.md] [--findings findings.json] [--patient] [--list]` | Runs the selected portals in parallel and prints a cited hit list with `match` marks. `--fetch-text N` saves OCR to `texts/`. Manual or challenged routes return links. `--patient` waits longer on slow portals. `--findings` appends query logs to a findings file. Playwright is optional for browser portals. See `references/automation-east.md` and `automation-west.md`. |
| `name_forms.py "Jan Kowalski" --lang pl,de,ru,en --ocr [--maiden "Anna Wróbel"] [--json]` | Declined and gender forms, wildcard stems, pre-1936 and German/French/English/Russian respellings, given-name equivalents (Latin, German, Russian), OCR misreads, paste-ready OR-queries. |
| `newspaper_links.py -q '<query>' [-q …] --place X --years 1900-1939 --regions pl,at,us [--portals a,b] [--markdown] [--fetch] [--start-no N] [--list-portals]` | Numbered link table across portals with reach status (ok / bot wall); `--fetch` queries the Europeana newspaper API and prints hits. |

## findings.json integration (do not invent top-level keys)

Use the project's documented research record when present. If it uses `findings.json`, append to
the keys below. Where helpers share a research record, give each helper its own report for integration.
- `sources[]`: newspaper + date + page as one source (`repository` = digitising library, `citation`, `url`).
- `records[]`: type `EVEN` with `label` (Obituary, Wedding notice, Emigration notice, Court report, Probate
  summons, School result, Name change), or BIRT/DEAT/MARR when the item reports one; `people[]` with roles,
  `transcription`, `summary`, `quote`, `read_by`.
- `log[]`: every query including zero hits, with `params` listing variants and date range.
- `todo[]`: issues to read, portals for the user, a second-paper check.
- Confidence **probable** for notices; **lead** for snippets without the page.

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

Deceased people only. Possibly living = born within ~100 years with no known death: don't search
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
