# Advanced search: one query, every portal's native syntax

`newspaper_search.py` builds one portal-neutral query (`portal_common.Query`) from the flags below. Each
adapter that has `compile_query` turns it into its own syntax and server-side filters. Whatever a portal
cannot do is checked afterwards on the hit's title, snippet and date (post-filter). Hits are marked, not dropped,
and the status line counts the marks:

```
polona: 30 hits · near, group post-checked: 6 pass, 24 fail
ddb_zeitungsportal: 2 hits
```

Adapters without `compile_query` get one plain query string in their `PORTAL["syntax"]`, plus years. The
rest is post-filtered. With `--name` alone they keep the tuned name strings.

## Flags

| Flag | Meaning |
|---|---|
| `--all T1,T2` | every term must occur; `*` / `?` wildcards allowed |
| `--any T1,T2` | at least one term of the group (repeat the flag for more groups) |
| `--phrase "…"` | exact phrase (repeatable) |
| `--not T1,T2` | terms that must not occur |
| `--near "T1 T2" --distance N` | terms with at most N words between them (Lucene slop; default 10) |
| `--fuzzy` | tolerant matching (`~1`) where the engine has it |
| `--date-from`, `--date-to` | `1925`, `1925-03` or `1925-03-10`; `--years 1900-1939` still works |
| `--title T` | newspaper title or portal-native ID (ZDB id, LCCN, ark…), repeatable, ORed |
| `--pub-place`, `--lang`, `--region` | place of publication; ISO 639-1 language; country/state code |
| `--sort` | `relevance` (default), `date_asc`, `date_desc` |
| `--raw portal=QUERY` | native query for one portal; replaces the compiled text, filters still apply |
| `--strict` | drop hits whose snippet fails a check the portal could not apply (default: keep and mark them) |
| `--explain` | print each portal's native query, request and manual URL; no search |

`--query "…"` alone is sent as is. With advanced flags it is split into words, `"phrases"` and `-exclusions`.
`--name "Given Surname"` gives up to `--max-queries` queries, most specific first: `NEAR/3(given surname)`,
the same in the genitive, the maiden name, then one `any` group of surname forms (Wróbel, Wróbla, Wróblowa…).

**Places decline too.** Notices say "zam. w Siedlcach", "z Siedlec", "pod Siedlcami", not "Siedlce". A `--near`
with the nominative misses them. Put place forms in an `--any` group (`--any "Siedlce,Siedlec,Siedlcach,Siedlcami"`),
or use a stem wildcard (`Siedl*`) on portals that declare `wildcard`. Wildcards inside a proximity phrase
generally don't work. Run `--explain` first to see what each portal will receive, then narrow: date range →
title or place of publication → proximity.

## Examples

```bash
newspaper_search.py --near "Stanisław Wróbel" --distance 3 --date-from 1925-03 --date-to 1925-04 --fetch-text 3
newspaper_search.py --any "Wróbel,Wróbla,Wróblowa" --all Siedlce --not Wróblewski --lang pl --sort date_asc
newspaper_search.py --phrase "Jana Kowalskiego" --title "Gazeta Świąteczna" --pub-place Warszawa
newspaper_search.py --name "Wilhelm Wrobel" --years 1900-1939 --explain
newspaper_search.py --raw 'ddb_zeitungsportal="Wilhelm Wrobel"~5 AND (Kattowitz OR Myslowitz)' --years 1900-1939
```

`--findings findings.json` logs, for each portal query, the native request actually sent (`params`/`body`)
and the manual URL, so anyone can repeat the search by hand.

## Post-filter

Can be checked on title + snippet: phrases, any-groups, exclusions, near distance and wildcards. Matching
ignores accents and tolerates common OCR slips. The date range is checked on the hit date and titles on the
hit title. Sort orders by hit date. Fuzzy, place of publication, language and region can't be checked: the status
line says "not applied".

A snippet is short, so a failed check is not proof. Each hit gets `extra["post_filter"]` (a `check` column in the
md table and a field in the JSONL): `pass` (every check true), `fail:<features>` (e.g. `fail:near,not`) or
`unchecked` (no snippet or no parseable date to judge). Hits are listed pass, then unchecked, then fail. When
`--fetch-text` downloads the full text of a hit, the checks are re-run on it and the mark is updated.
`--strict` drops the fails instead (also those whose fetched text fails). `--fetch-text` and the name re-check
stay the real proof.

## Capability matrix

✓ = applied by the server (proved live: the count changes as expected). pf = post-filtered.
– = not applied. Rows give the date checked.

| Portal | phrase | AND/OR/group | NOT | wildcard | fuzzy | near | dates | title | pub place | lang | region | sort |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| polona (Dec 2026) | ✓ | AND ✓; OR only as one bare-word group, otherwise stem* + pf | ✓ | ✓ | – | pf | day ✓ | ✓ | ✓ | ✓ | – | ✓ |
| ddb_zeitungsportal (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ `~1` | ✓ `"a b"~N` | day ✓ | ✓ name or ZDB id | ✓ | ✓ ISO 639-2 | – | pf (no server sort) |
<!-- EAST -->
| anno (Dec 2026) | ✓ | ✓ | ✓ | ✓ | – | ✓ `"a b"~N` | day ✓ | ✓ one title (part of name) | ✓ | ✓ ISO 639-2 | – | ✓ |
| kramerius (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ `~1` | ✓ `"a b"~N` | day ✓ | ✓ name or `uuid:` | – | – | – | ✓ |
| dlibra_fulltext (Dec 2026; dLibra 7 libraries) | ✓ | ✓ | ✓ | ✓ | ✓ `~1` | ✓ `"a b"~N` | year ✓ (day pf) | pf | pf | ✓ ISO 639-2 | – | pf |
| epaveldas (Dec 2026) | ✓ | ✓ explicit AND / OR | ✓ | – | – | pf | year ✓ (day pf) | ✓ one title | – | – | – | pf |
| libraria (Dec 2026) | ✓ | pf | pf | pf | pf | ✓ `"a b"~N` | pf | pf | pf | pf | – | pf |
| periodika (not probed) | pf | pf | pf | pf | pf | pf | pf | pf | pf | pf | – | pf |
| digar (manual) | query text only | pf | pf | pf | pf | pf | pf | pf | pf | pf | – | pf |
| jpress (manual) | query text only | pf | pf | pf | pf | pf | pf | pf | pf | pf | – | pf |
<!-- /EAST -->
<!-- WEST -->
| delpher (manual unless `--robots ignore`: robots.txt; link carries the query text only, CQL below is the syntax for the user's form) | ✓ | ✓ AND, OR, groups | ✓ | ✓ `*` | – | pf | day ✓ | ✓ PPN id only | ✓ | – | – | ✓ |
| europeana_news (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ `~1` | ✓ `"a b"~N` | day ✓ | ✓ | – | ✓ | ✓ country | ✓ |
| internet_archive (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ `~` | pf | year ✓, day pf | ✓ title or identifier | – | ✓ | – | ✓ |
| belgicapress (Dec 2026) | ✓ one phrase | AND ✓; one OR group | ✓ | – | – | pf | day ✓ | ✓ one paper id | – | ✓ nl/fr/de | – | – |
| trove (not proven live: key) | ✓ | ✓ | ✓ | ✓ | ✓ `~` | ✓ `"a b"~N` | day ✓ | ✓ title id | – | – | ✓ state | ✓ |
| chronam (not proven live: wall) | ✓ | AND, OR, groups ✓ | ✓ `-` | – | – | pf | day ✓ | ✓ LCCN | – | ✓ | ✓ state | ✓ |
| gallica (not proven live: wall) | ✓ `adj` | ✓ | ✓ | – | – | pf | day ✓ | ✓ name | – | ✓ ISO 639-2 | – | ✓ |
| paperspast (manual link only) | ✓ | AND only | – | – | – | pf | day ✓ | ✓ paper code | – | – | – | – |
<!-- /WEST -->
<!-- WORLD -->
| open_oni (Dec 2026) | ✓ one | ✓ one OR group | – | – | – | ✓ one | day ✓ | ✓ LCCN | ✓ city | – | ✓ ne nc ga sc | oldest only |
| unt_newspapers (Dec 2026) | ✓ | AND; OR = common stem | ✓ | `*` | – | – | year ✓ (≤3 years exact) | – | – | – | ✓ tx ok | – |
| udn (Dec 2026) | ✓ | ✓ | ✓ | `*` `?` | ✓ `~1` slow | ✓ `"a b"~N` | day ✓ (bisection) | – | – | – | – | ✓ date |
| contentdm_news (Dec 2026) | ✓ | ✓ | – | `*` | – | – | day ✓ | – | – | – | – | ✓ date |
| canadiana (Dec 2026) | ✓ | ✓ one word per box | ✓ `-word` | `*` | – | – | year ✓ | – | – | – | – | ✓ date |
| banq (manual) | ✓ in URL | – | – | – | – | – | – | – | – | – | – | – |
| no_nb (Dec 2026) | ✓ | ✓ | ✓ `-term` | `*` | ✓ `~` | ✓ `"a b"~N` | day ✓ | ✓ one | – | ✓ | ✓ fylke names | ✓ date |
| nz_digitalnz (Dec 2026) | ✓ | ✓ | ✓ | `*` | ✓ `~` | ✓ | day ✓ | ✓ several | – | – | – | ✓ date |
| gb_gazette (Dec 2026) | ✓ | ✓ | ✓ | – | – | – | day ✓ | – | – | – | – | ✓ date |
| fi_digi (Dec 2026) | ✓ | ✓ | ✓ | `*` | ✓ `~` | ✓ | day ✓ | ✓ ID/ISSN | ✓ | ✓ | – | ✓ date |
| se_kb (Dec 2026) | ✓ | ✓ | ✓ | `*` `?` | ✓ `~` | ✓ | day ✓, <1920 | ✓ exact name | – | – | – | – |
| lu_bnl (Dec 2026) | ✓ | AND; OR = one request per form, max 3 | – | – | – | – | day ✓ | ✓ one code | – | ✓ | – | oldest only |
| lastampa (Dec 2026) | ✓ | AND ✓; OR only as one bare group, else first form | ✓ | – | – | pf | day ✓ | ✓ one paper | – | – | – | ✓ |
| digibis (Dec 2026) | ✓ | AND ✓; no OR, groups become stem* + pf | pf | ✓ | – | pf | year ✓ (day pf) | ✓ | – | – | – | ✓ |
| hephaestus (Dec 2026) | ✓ | AND ✓; OR not tested, first form | pf | pf (not tested) | – | pf | day ✓ | pf | – | – | – | ✓ (not counted) |
| efimeris_nlg (Dec 2026) | – | OR only (any word); no AND | pf | – | – | – | day ✓ | ✓ paper pick | – | – | – | – |
| pretraziva (Dec 2026) | ✓ | AND, OR ✓; brackets do not group | ✓ | – (unreliable) | ✓ | pf | day ✓ | ✓ path slug | – | – | – | ✓ |
| dlib_si (Dec 2026) | ✓ | AND ✓; OR only alone and without date | ✓ | ✓ | – | pf | year ✓ up to 5 years; longer = whole decades, max 5, trimmed by adapter; open range by adapter (noted) | ✓ | – | ✓ | – | ✓ |
| dikda (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ `~1` | ✓ `"a b"~N` | day ✓ | ✓ | – | ✓ | – | ✓ |
| moldavica (Dec 2026) | – | AND or OR, no mix | – | – | – | pf | year by adapter (first 200 issues) | – | – | – | – | – |
| plovdiv (Dec 2026) | ✓ | AND ✓, OR `\|` alone | ✓ | ✓ | – | pf | filtered by adapter | – | – | – | – | ✓ year |
| eggsa_newspapers (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ | pf | pf (year in page title) | ✓ paper name | – | – | – | – |
| hndm (Dec 2026) | ✓ | ✓ | ✓ | ✓ `*` `?` | – | pf (no text) | day ✓ | ✓ exact title | – | es, en, fr | – | ✓ |
| dloc (Dec 2026) | ✓ only mode | pf (OR variants as separate requests, max 3); AND – | – | – | – | pf | day ✓ | ✓ part of name | – | ✓ | – | – |
| br_hemeroteca (manual) | ✓ in the form | – | – | – | – | – | decade via title id | one per link | – | – | – | – |
<!-- /WORLD -->

### Notes per portal

- **polona**: full-text API `POST /api/search-service/fulltext/polona/fulltext/{page}/{size}`.
  `searchOperator` AND|OR applies to the whole query. Phrases and `-word` work in both modes. OR of
  phrases, `|` and parentheses return 0. Titles and place of publication go in `fieldQueries`; the field
  list is in `GET /search/advanced-form`. Language uses Polish names (`niemiecki`), mapped from ISO codes.
  Sort values: RELEVANCE, OLDEST, NEWEST. The manual URL (`/objects?searchTab=fulltext&fulltextQuery=…`)
  reproduces the same request, except the title filter. Live counts are in the adapter's docstring.
- **ddb_zeitungsportal**: the Solr reference. Lucene goes in `q=plainpagefulltext:(…)`. Filters are `fq`:
  `publication_date:[… TO …]`, `paper_title:("…")` or `zdb_id:"…"`, `place_of_distribution:"…"`,
  `language:ger|pol`. `publication_date` is a spatial field, so Solr refuses to sort on it. The site URL
  carries only the query text, because its form sits behind Anubis.
<!-- EAST-NOTES -->
- **anno**: `GET /anno-suche/rest/search/complex`. Lucene text (`AND`, `OR`, `NOT`, groups, `"a b"~N`,
  `*`), plus `dateFrom`/`dateTo` (ISO day, open ends work), `title` (one title or part of its name; a second
  is ignored, so several titles are post-filtered), `place`, `language` (ISO 639-2), `sort` (`date asc|desc`).
  Fuzzy is refused (HTTP 400). The OCR snippet call gets the same query. The manual URL is the SPA fragment
  (`#searchMode=complex&text=…&dateFrom=DD.MM.YYYY`).
- **kramerius**: Solr like ddb_zeitungsportal: `q=text_ocr:(…)` on public periodical pages, `fq=datum:[…]`,
  `fq=root_title:"…"` or `root_pid:"uuid:…"`, `sort=datum asc|desc`. Pages carry no language or place field.
- **dlibra_fulltext**: the Lucene text goes to every library in "search everywhere" mode, with the language as a
  `qf` filter. Years are a server filter in the dLibra 7 libraries, DBC and WBC (plus an undated query, because the
  filter drops undated objects) and a client filter elsewhere. Exact dates, titles and place of publication are
  post-filtered (dLibra has a title filter; this adapter does not use it).
- **epaveldas**: `POST /vepis-api/internal/advancedSearch`. Bare words are ORed by the old `/find` endpoint,
  so the compiled text uses explicit `AND`. Issue dates are stored at year precision: `fromDate`/`toDate` work
  for whole years only. Wildcards and near are not applied (terms are sent plain and flagged).
- **libraria**: `GET /search/?Search=`. Phrase and near are proved by count; boolean operators are not.
- **periodika**: GWT-RPC behind a browser render. Not probed (needs Playwright), so nothing is declared.
- **digar, jpress**: manual portals behind Cloudflare. The URL carries the query text only; their own advanced
  URL parameters could not be checked (no documentation, no scripted access), so none are sent.
<!-- /EAST-NOTES -->
<!-- WEST-NOTES -->
- **delpher** (manual unless `--robots ignore` since Dec 2026: robots.txt closes `jsru.kb.nl`; `--explain` still prints the CQL): SRU CQL on `jsru.kb.nl`. Booleans need explicit `AND` / `OR` and parentheses; NOT is `a NOT b`
  (`AND NOT` is a syntax error). Dates must be full days (`dc.date>=1925-03-10`); a month-only value is ignored.
  Paper filter is `ppn=<id>` (no title-name index), place of publication `dcx.spatialCreation="…"`, sort is
  `sortby dc.date/sort.ascending|descending`. Proximity, fuzzy and language have no working index.
- **europeana_news**: Lucene `query` plus `qf` facets on `newspapers.eanadev.org`: `proxy_dcterms_issued:[a TO b]`
  (day precision; the YEAR fields match nothing), `title:(…)`, `LANGUAGE:xx`, `COUNTRY:Name`. `~` on some words can
  answer HTTP 504, so a `--fuzzy` run may need a retry. No place-of-publication field.
- **internet_archive**: `user_query` in the page_production search service; `year:[a TO b]` is year precision only
  (a `date:` range answers 400), so day dates are post-checked. A plain `OR` binds the year filter to the last
  clause, so the compile wraps the text in parentheses. `title:"…"` or `identifier:…`, `language:Dutch`.
  Unfiltered counts are capped, so compare counts inside a `year:` subset.
- **belgicapress**: the advanced form's fields `all_q`, `any_q`, `exact_q`, `none_q`, `from_d`/`to_d` (ISO days),
  `per` (one paper's idn), `per_lang` (nl|fr|de). One hit is one newspaper title with its page-hit count, not a page.
  Only one phrase, one OR group and one paper can be sent; the rest is post-filtered or reported as not applied.
- **trove, chronam, gallica, paperspast**: the site or API is behind a key or a bot wall, so the request format is
  taken from each portal's own documentation (Trove v3 OpenAPI `q` + `l-*` + `sortby`; loc.gov `q`, `dates`, `fa`,
  `sb`; BnF SRU `gallica all|adj`; Papers Past advanced-search form). Treat them as **not proven live**: use
  `--explain`, open the manual URL and compare the count by hand before relying on a filter.
<!-- /WEST-NOTES -->
- Rows between the WORLD marks (other countries): notes are in `automation-world.md`.

## Writing compile_query (for adapter authors)

`compile_query(q[, mode]) -> {"query", "params" | "body", "unsupported", "url"}` must be pure: no network.
`search(..., q=None)` sends exactly that request when `q` is given, and ignores `query`, `years` and
`place` (`q` already holds the dates and place). List in `unsupported` every feature the request does not
apply. Declare in `PORTAL["capabilities"]` only what you proved live by count comparison, and record the
counts in the adapter docstring. Use `pc.date_bounds(q)` for ISO days, `pc.common_stem(group)` for engines
without OR, and `pc.LANG3` for ISO 639-2 codes. Test the compile output as a pure function
(`tests/test_advanced_search.py`).
