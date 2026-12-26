# Scan-reading benchmarks (checked Dec 2026)

For maintainers. The picks that follow from it are in `skills/genealogy-research/references/model-choice.md`; update both.

## Newer test (26 Dec 2026): the picks for Claude and Google follow from this one

| Model · effort | Correct (of 58) | Confident errors | Time (min:s) |
|---|---|---|---|
| Gemini 4 Neon · high | 54 | 2 | 17:24 |
| Opus 5.6 · medium | 53 | 4 | 5:01 |
| Opus 5.6 · high | 53 | 3 | 8:55 |
| **Opus 5.6 · low** | 52 | 4 | **3:51** |
| Sonnet 5.6 · high | 51 | 3 | 14:03 |
| Gemini 4 Neon · medium | 48 | 6 | 6:57 |
| Sonnet 5.6 · medium | 47 | 4 | 5:14 |
| **Sonnet 5.6 · low** | 47 | 1 | **3:46** |
| GPT-6.2 Sol · high | 45 | 1 | 7:18 |
| Gemini 4 Neon · low | 44 | 4 | 4:13 |
| Opus 5.5 · high | 43 | 3 | 24:39 |
| GPT Astra · medium | 32 | 3 | 3:34 |
| Sonnet 5.5 · high | 32 | 0 | 14:53 |
| GPT Astra · low | 30 | 0 | 3:34 |
| Sonnet 5.5 · medium | 27 | 3 | 9:07 |

16 handwritten acts, 58 fields, read blind; one run per setting, anonymised, and scored by one judge against a frozen key.
Differences of 1–2 fields are noise, and six key fields are disputed. The key was partly built from earlier Gemini, GPT and
Opus 5.5 readings, which may favour those three. All three Opus 5.6 settings differ from the key in the same 5 places.
The scans and scoring differ from the older test, so don't compare the scores. Neon high ran in
an earlier round than Neon low and medium, and its readings helped build the key, so its lead over them may be overstated.
Gemini 4 Hydrogen and GPT-6.1 Terra weren't in this test.

## Older test: ranking (8 handwritten scans, 90 points)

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

## What each model got right or wrong (older test)

- **Gemini 4 Hydrogen**: the only model that found a small entry number in the margin of a tabular page. It
  read hard Cyrillic surnames correctly and got a 16-row index fully right at low and medium. Effort barely
  changes the result.
- **Sonnet 5.5**: reliable structure and roles at medium and high. Low swaps people between roles.
- **GPT-6.1 Terra**: fast and solid. Its typical slip is one secondary detail (a year, an age, a mother's
  name) read wrongly *without* a `[?]` flag, so check those fields.
- **All models** overuse `[?]` on readings that are actually right. Treat a flag as "check this", not as
  "wrong".

## Method and limits (older test)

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
