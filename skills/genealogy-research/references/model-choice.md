# Choosing a model for reading scans

Which model, and at which effort, should read handwritten register scans when you hand them to a helper
(subagent, delegate or another provider's agent). Benchmark on 8 scans, checked Dec 2026.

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
  only**, use a different model or effort from the same family for the blind second read, and apply the stricter
  one-provider conditions in `methodology.md` → When a fact is Proven.

## Blind double reading (identity-critical fields)

In one project a blind re-read of 65 acts that had already been "read" changed 13 of them.

- **Which fields**: mother's maiden name, ages, birth date and birthplace, parents' names, spelled-out
  numerals ("dwudziestego siódmego", "двадцать семь") and double Julian/Gregorian dates. These always get a
  second reading, and one reading never makes them Proven (`methodology.md` → When a fact is Proven).
- **Blind means blind**: neutral file names (`F01.jpg`, not `1871_Nowak_birth.jpg`), no tree values, no
  earlier reading, no helper brief and no expected surname or first words in the prompt. Give only the locator
  (act number, year, page) and the list of fields to copy. A reader who knows the family name "corrects" the scan
  toward it.
- **The reader confirms the act heading first** (number, year, page header) and reports any mismatch.
- **Different model families.** Two readers from one family are not independent: two runs of the same model
  shared 15 errors, so a 2-of-3 majority from one family settles nothing (one-provider conditions: `methodology.md`). The best first pair was Gemini + GPT,
  with Sonnet as a cheap third reader that honestly marks `[?]`.
- **Literal first**: letter-by-letter transcription with `[?]`, no normalising and no inference. Matching the
  reading to a person happens afterwards, in the main session.
- **Decision rule**: if every reader agrees, accept. Any split, or a disagreement with the earlier reading,
  goes to a judge (the strongest model available, with full context, normally the main session). The judge
  re-reads the full page itself, writes its own letter-by-letter transcription of the field, compares the
  writer's other letters and numerals on the page, and then rules. Fields still unresolved stay `[?]` with the
  alternatives.
- Record every reading in the record's `read_by` (e.g. `"main; blind: gemini-low, gpt-medium; judge: main"`),
  and check it before ordering another re-read of the same act. Save each reader's literal output beside the scan
  (`<scan>.<reader>.txt`): the session's log is gone later.

## Typical slips per model

- **GPT-6.1 Terra**: one secondary detail (a year, an age, a mother's name) read wrongly *without* a `[?]` flag, so check
  those fields. **Sonnet 5.5** at low effort swaps people between roles.
- **All models** overuse `[?]` on readings that are actually right. Treat a flag as "check this", not as "wrong".

Full ranking, method and limits: docs/scan-model-benchmark.md in the skill's GitHub repository.
