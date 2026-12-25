# Record sources: catalogue and tool

Contents: use it · which guide · which record leads back to Poland · reading results honestly · fields · adding a source.
Checked December 2026.

`assets/sources/<region>.json` holds tested sources: query templates, filters, wildcards, paging, limits, access.
`scripts/record_sources.py` (R below) reads them. Newspapers with an adapter are in `newspaper-archive-search` instead.

## Use it

```bash
R=scripts/record_sources.py
python3 $R --list --country PL --region poland         # poland.json; --country PL adds those in other files
python3 $R --find "katyn cemetery"                     # words in id, name or coverage; accents ignored
python3 $R --list --country US --type death            # what exists, best reachable first
python3 $R --list --country NL,BE,DE --auto            # only what a script can query, no login
python3 $R --show de-arolsen                           # filters, wildcards, limits, traps: read before the first query
python3 $R --fetch de-arolsen --surname Kowalski --given Stanislaw
python3 $R --urls --country GB --surname Nowak         # links for the browser or the user
python3 $R --check de-arolsen,nl-openarchives          # is the site still working as described?
```

1. Pick the country guide below, then `--list` for that country. Start with a name index, then open the act itself.
   With `--country`, sources whose home is that country come first.
2. `--show` before the first query. Use the narrowest filter the source has (birthplace, parents, district) before
   adding spellings.
3. Pass the user's `meta.automation` choice as `--robots`. `manual` and `blocked` sources: give the user the link.
   Geneteka is never requested by the tool, in any mode (also not by `--check`); use `geneteka_url.py`.
4. Space queries 1-2 s apart per site, longer where `robots` or `limits` says so.
5. Log every query, with filters, in `findings.json`.

## Which guide

| Person went to / came from | Guide | Data (`--region`) |
|---|---|---|
| Poland (incl. Polish-held records of the lost east) | `sources-poland.md` | poland |
| Czech lands, Slovakia, Austria, Hungary, Slovenia, Croatia, Romania | `sources-habsburg.md` | habsburg |
| Germany (incl. Ruhr Poles), Switzerland | `sources-germany.md` | germany-swiss |
| Lithuania, Latvia, Estonia, Ukraine, Belarus, Russia, Moldova; Jewish sources | `sources-east.md` | east |
| France | `sources-france.md` | benelux-france |
| Belgium, Netherlands, Luxembourg | `sources-benelux.md` | benelux-france |
| Sweden, Denmark, Norway, Finland, Iceland | `sources-nordics.md` | nordics |
| United Kingdom, Ireland | `sources-uk-ireland.md` | uk-ireland |
| USA, Canada | `sources-north-america.md` | north-america |
| Brazil, Argentina, Italy, Spain, Portugal, Greece | `sources-latin-south.md` | latin-south |
| Australia, New Zealand, southern Africa, Israel, wartime camps in Africa, India and Iran | `sources-oceania-africa-asia.md` | oceania-africa-asia |
| Unknown, or prisoner, forced labourer, soldier; cemeteries and parishes near a village | `sources-worldwide.md` | worldwide |


## Which record leads back to Poland

An index row rarely names the village. Look for the record that usually does, then order or open it: church marriage or
burial in the Polish parish abroad; naturalisation file; passenger list with last residence; camp or displaced-person
card; military file; death notice; child's birth or baptism. The country guide says which of these exist there.

## Reading results honestly

- `--fetch` prints the raw answer (`--out FILE` for long ones). Exit code 1 (`wall`, `robots`, `refused`, `HTTP 5xx`, `error`) is `retry` or blocked, never "not found".
- `--from`/`--to` is a range, `--year` one exact year. `ignored by this source: --to` on stderr means the answer is wider
  than you asked: `--year` becomes a one-year range where the site knows only ranges. For the rest, filter it yourself or use a parameter from `filters`.
- Many indexes list women under the feminine form: search the stem (`Kowalsk`) where prefixes work, else -ski and -ska.
- Zero hits is a negative only within the entry's `coverage`. Repeat with a common surname to see that the source answers.
- A huge hit count usually means the site ignored a filter. Compare with the count without it.
- The same name abroad is a lead. Tie it to the family by birth date plus birthplace, or by parents (`methodology.md`).
- Some death databases run to the present day: use them for deceased relatives only and leave out ID numbers and addresses.

## Fields

`status`: verified (tested as described) · partial (works in part, see the notes) · blocked (bot check, geoblock or down) ·
unverified (known, not tested). `automation`: api, http (`--fetch` works) · browser (page needs JavaScript) · manual (the user
opens it). `login`: what searching needs; `partial` = search is free, images or details need an account; `unknown` = not tested.
`query.url`/`body`: `{surname} {given} {place} {year} {from} {to} {page}`, `[[optional part]]` dropped when its value is missing.
`query.defaults` may only set `page`; `query.error` is a pattern for refusals sent with HTTP 200.
`query.page_size` gives `{offset}` = (page - 1) x size, for sites that count rows. In a JSON body `{"$if": "given", ...}` is sent
only with `--given`.
`query.steps`: requests sent first in one cookie session; `grab` captures a form token or the page's own public key.
`test`: a known name and a pattern that must match a result row; `--check` repeats it with a nonsense surname, which must
not match.

## Adding a source

Add an object to the region file, run `--validate` and `--check <id>`, set `checked`. Confirm each filter by the change in the hit
count: many sites silently ignore unknown parameters. Never store keys or personal data in the file.
