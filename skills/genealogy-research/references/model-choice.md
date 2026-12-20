# Choosing a model for reading scans

Which model, and at which effort, should read handwritten register scans when you hand them to a helper
(subagent, delegate or another provider's agent). Benchmark checked Dec 2026.

## Picks (one per provider)

Users have different AI subscriptions, so use the best model the user actually has:

| Provider | Use for scan reading | Effort | Why this effort |
|---|---|---|---|
| Google (Gemini / Antigravity) | **Gemini 4 Hydrogen** | **low** | Best reader at any effort. Low scores within 1 pt of medium and takes 72 s instead of 103 s. High is worse and 3× slower. |
| Anthropic (Claude) | **Sonnet 5.5** | **medium** | Only 1.5 pts behind high and 2.4× faster. Low puts people in the wrong roles (godparent read as father). |
| OpenAI (Codex) | **GPT-6.1 Terra** | **medium** | Its best setting and the fastest good reader (34 s for 8 scans). High scored lower; low misses about 10 pts. |

- Default to **low or medium**. In this test high effort never paid off: it took 1.4–3× longer, and only
  Sonnet got a gain from it (+1.5 pts).
- Use **high** only for a one-off hard scan: German Kurrent, a faded or crossed-out entry, or a final re-read
  of a fact that is about to become Proven.
- **Don't let Haiku 5.5 or GPT-6 Luna read handwriting** at any effort. They invent names, years and even
  record types (one turned a death record into a birth). They are still fine for chores that don't involve
  reading: file renaming, link tables, catalogue lookups.
- If two providers are available, have a second model re-read every key fact (two independent readings
  catch different errors). The main session still re-opens the scan before marking it Proven
  (`parallel-work.md`). For identity-critical fields, follow the blind protocol below. With **one provider
  only**, the blind second read uses a different model or effort from the same family; the value is capped at
  Almost certain, or flagged in `read_by` as `same-family` (one family shares errors, see below).

## Blind double reading (identity-critical fields)

In one project a blind re-read of 65 acts that had already been "read" changed 13 of them. The worst errors
were a spelled-out age (27 read as 21) and a double date. Either one would have changed an ancestor's birth
year or ruled out the true father.

- **Which fields**: mother's maiden name, ages, birth date and birthplace, parents' names, spelled-out
  numerals ("dwudziestego siódmego", "двадцать семь") and double Julian/Gregorian dates. These always get a
  second reader, and one reading never makes them Proven (the Proven definition in `methodology.md`).
- **Blind means blind**: neutral file names (`F01.jpg`, not `1871_Nowak_birth.jpg`), no tree values, no
  earlier reading, no helper brief and no expected surname or first words in the prompt. Give only the locator
  (act number, year, page) and the list of fields to copy. A reader who knows the family name "corrects" the scan toward
  it, and one copied an age from the tree (77 for a written 57).
- **The reader confirms the act heading first** (number, year, page header) and reports any mismatch. One
  blind reader landed on the wrong frame and transcribed an act from another year with full confidence.
- **Different model families.** Two readers from one family are not independent: two runs of the same model
  shared 15 errors, so a 2-of-3 majority from one family settles nothing (single-provider fallback above). The best first pair was Gemini + GPT,
  with Sonnet as a cheap third reader that honestly marks `[?]`.
- **Literal first**: letter-by-letter transcription with `[?]`, no normalising and no inference. Matching the
  reading to a person happens afterwards, in the main session.
- **Decision rule**: if every reader agrees, accept. Any split, or a disagreement with the earlier reading,
  goes to a judge (the strongest model available, with full context, normally the main session). The judge
  re-reads the full page itself, writes its own letter-by-letter transcription of the field, compares the
  writer's other letters and numerals on the page, and then rules. Fields still unresolved stay `[?]` with the
  alternatives.
- Record every reading in the record's `read_by` (e.g. `"main; blind: gemini-low, gpt-medium; judge: main"`),
  and check it before ordering another re-read of the same act.

## Ranking (8 handwritten scans, 90 points)

| # | Model · effort | Score | Confident errors | Time for 8 scans |
|---|---|---|---|---|
| 1 | Gemini 4 Hydrogen · medium | 84 (93%) | 0 | 103 s |
| 2 | **Gemini 4 Hydrogen · low** | 83 (92%) | 0 | **72 s** |
| 3 | Gemini 4 Hydrogen · high | 80.5 (89%) | 0 | 232 s |
| 4 | Sonnet 5.5 · high | 65.5 (73%) | 0 | 129 s |
| 5 | **GPT-6.1 Terra · medium** | 65 (72%) | 0 | **34 s** |
| 6 | **Sonnet 5.5 · medium** | 64 (71%) | 0 | **54 s** |
| 7 | GPT-6.1 Terra · high | 60.5 (67%) | 0 | 45 s |
| 8= | Sonnet 5.5 · low | 55.5 (62%) | 2 | 41 s |
| 8= | GPT-6.1 Terra · low | 55.5 (62%) | 0 | 29 s |
| 10 | Haiku 5.5 · high | 32.5 (36%) | 3 | 102 s |
| 11 | Haiku 5.5 · medium | 24.5 (27%) | 7 | 53 s |
| 12 | Haiku 5.5 · low | 21.5 (24%) | 7 | 38 s |
| 13 | GPT-6 Luna · high | 8 (9%) | 5 | 82 s |
| 14 | GPT-6 Luna · medium | 1.5 (2%) | 15 | 66 s |
| 15 | GPT-6 Luna · low | −6.5 | 17 | 123 s |

"Confident errors" are wrong readings with no `[?]` flag. They do the most harm, because they slip into a
tree unnoticed. Times are wall-clock times for the whole 8-scan task in one helper. Each Claude run used about
90–105k tokens, mostly image input; token counts for the other providers weren't reported.

## What each model got right or wrong

- **Gemini 4 Hydrogen**: the only model that found a small entry number in the margin of a tabular page. It
  read hard Cyrillic surnames correctly and got a 16-row index fully right at low and medium. Effort barely
  changes the result.
- **Sonnet 5.5**: reliable structure and roles at medium and high. Low swaps people between roles.
- **GPT-6.1 Terra**: fast and solid. Its typical slip is one secondary detail (a year, an age, a mother's
  name) read wrongly *without* a `[?]` flag, so check those fields.
- **All models** overuse `[?]` on readings that are actually right. Treat a flag as "check this", not as
  "wrong".

## Method and limits

- Eight crops of real registers: a Latin tabular baptism (1899) and death (1896), Polish narrative marriages
  (1824, 1841), Russian marriages (1905, and a Moscow parish 1914), a German Kurrent Standesamt death on a
  printed form (1905), and a birth index (1807–08).
- Each run got the same prompt and only the images. Outputs were anonymised and scored blind against an
  answer key verified by humans: 1 point per correct field, 0.5 for flagged or partial, 0 for missing,
  −1 for a confident wrong reading, −0.5 for each invented extra.
- Each configuration ran once, on 8 scans, so differences of about 2 pts are noise. Printed pages and
  typescript weren't tested; every model reads those far more easily.
- How the helpers were started: Claude through the Agent tool (`model`, `effort`); Gemini and GPT as T3 Code
  delegate tasks (Antigravity `thought_level`, Codex `reasoningEffort`). The provider's own CLI or app
  should behave the same at the same effort setting.
- Re-run the benchmark when a new model generation ships; rankings change quickly.
