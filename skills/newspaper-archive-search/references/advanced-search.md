# Advanced search: one query, every portal's native syntax

`newspaper_search.py` builds one portal-neutral query (`portal_common.Query`) from the flags below. Each
adapter that has `compile_query` turns it into its own syntax and server-side filters. Whatever a portal
cannot do is checked afterwards on the hit's title, snippet and date (post-filter) and named in its status line:

```
polona: 6 hits · near, group post-filtered (24 dropped)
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
| `--explain` | print each portal's native query, request and manual URL; no search |

`--query "…"` alone is sent as is. With advanced flags it is split into words, `"phrases"` and `-exclusions`.
`--name "Given Surname"` gives up to `--max-queries` queries, most specific first: `NEAR/3(given surname)`,
the same in the genitive, the maiden name, then one `any` group of surname forms (Wróbel, Wróbla, Wróblowa…).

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
hit title. Sort orders by hit date. A hit without a snippet or a parseable date is kept, because it can't be
judged. Fuzzy, place of publication, language and region can't be checked: the status line says
"not applied". A snippet is short, so `--fetch-text` and the name re-check stay the real proof.

## Capability matrix

✓ = applied by the server (proved live: the count changes as expected). pf = post-filtered.
– = not applied. Rows give the date checked.

| Portal | phrase | AND/OR/group | NOT | wildcard | fuzzy | near | dates | title | pub place | lang | region | sort |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| polona (Dec 2026) | ✓ | AND ✓; OR only as one bare-word group, otherwise stem* + pf | ✓ | ✓ | – | pf | day ✓ | ✓ | ✓ | ✓ | – | ✓ |
| ddb_zeitungsportal (Dec 2026) | ✓ | ✓ | ✓ | ✓ | ✓ `~1` | ✓ `"a b"~N` | day ✓ | ✓ name or ZDB id | ✓ | ✓ ISO 639-2 | – | pf (no server sort) |
<!-- EAST -->
<!-- /EAST -->
<!-- WEST -->
<!-- /WEST -->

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
<!-- /EAST-NOTES -->
<!-- WEST-NOTES -->
<!-- /WEST-NOTES -->

## Writing compile_query (for adapter authors)

`compile_query(q[, mode]) -> {"query", "params" | "body", "unsupported", "url"}` must be pure: no network.
`search(..., q=None)` sends exactly that request when `q` is given, and ignores `query`, `years` and
`place` (`q` already holds the dates and place). List in `unsupported` every feature the request does not
apply. Declare in `PORTAL["capabilities"]` only what you proved live by count comparison, and record the
counts in the adapter docstring. Use `pc.date_bounds(q)` for ISO days, `pc.common_stem(group)` for engines
without OR, and `pc.LANG3` for ISO 639-2 codes. Test the compile output as a pure function
(`tests/test_advanced_search.py`).
