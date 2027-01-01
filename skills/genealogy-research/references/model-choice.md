# Choosing a model for reading scans

Which model, and at which effort, should read handwritten register scans when you hand them to a helper
(subagent, delegate or another provider's agent). Two tests, checked Dec 2026.

## Picks

Start at the lowest step that fits. With a Claude subscription:

| Step | When | Model | Effort |
|---|---|---|---|
| 1 | Quick search: find the act, read indexes and page headers | **Sonnet 5.6** | **low** |
| 2 | Detailed or critical reading: transcriptions, any fact for the tree | **Opus 5.6** | **low** |
| 3 | Step 2 failed or left doubts, or the document is very important | **Opus 5.6** | **medium** |
| 4 | Only when absolutely needed, if the user has it: triage what step 3 left in doubt | **Gemini 4 Neon** | **high** |

- Why (16 acts, 58 fields, one run each): Opus 5.6 low got 52 right in 3:51, against 54 in 17:24 for the best result (Gemini 4 Neon high). Opus 5.6 medium
  got 53 in 5:01. Don't use Opus 5.6 high: also 53, but in 8:55. Sonnet 5.6 got 47 at both low and medium.
  Use Neon at high only: medium got 48 with 6 confident errors, low got 44. High is slow, so send it only the doubtful fields.
- Opus 5.6 low, medium and high differed from the answer key in the same 5 places: agreement between them doesn't settle a
  doubtful letter.
- A step 1 reading is a lead: it says where the act is. Facts come from step 2 or higher.
- Step 4 is needed when a key field is still in doubt after step 3, or when a fact fails the one-provider conditions in
  `methodology.md` → When a fact is Proven (it overturns a value in the tree, settles a conflict or chooses between namesakes).

Without Claude, use the best model the user has:

| Provider | Model | Effort | Note |
|---|---|---|---|
| Google (Gemini / Antigravity) | **Gemini 4 Neon** | **high** | Best result of the newer test, but slow. Its medium and low are clearly worse. Gemini 4 Hydrogen low is the fast option: 92% in the older test. |
| OpenAI (Codex) | **GPT-6.2 Sol** | **high** | 45 right in 7:18, the best GPT result of the newer test. GPT-6.1 Terra medium is the fast option: 72% in the older test. Astra got only 30–32. |

- Set the model and effort explicitly on every helper. Don't use Sonnet 5.5 or Opus 5.5 for reading any more: both
  scored below Sonnet 5.6 low and took longer.
- **Don't let Haiku 5.5 or GPT-6 Luna read handwriting** at any effort. They invent names, years and even
  record types (one turned a death record into a birth). They are still fine for chores that don't involve
  reading: file renaming, link tables, catalogue lookups.
- Key facts get a second, blind reading (two independent readings catch different errors); step 4 says when it must come
  from another provider. The main session still re-opens the scan before marking it Proven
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
  shared 15 errors, so a 2-of-3 majority from one family settles nothing (one-provider conditions: `methodology.md`). The best pair is
  Opus 5.6 + Gemini 4 Neon.
- **Literal first**: letter-by-letter transcription with `[?]`, no normalising and no inference. Matching the
  reading to a person happens afterwards, in the main session.
- **Decision rule**: if every reader agrees, accept, except a name that carries an identity: the judge checks that too. Any split, or a disagreement with the earlier reading,
  goes to a judge (the strongest model available, with full context, normally the main session). The judge
  re-reads the full page itself, writes its own letter-by-letter transcription of the field, compares the
  writer's other letters and numerals on the page, and then rules. Fields still unresolved stay `[?]` with the
  alternatives.
- **Agreement can still be wrong.** In a re-read of 34 acts two strong models of different families gave the same wrong name twice, once
  because a stroke hanging down from the line above looked like a capital. For a name that carries an identity, check each doubtful letter against the same
  letter elsewhere on the page, and the lines above and below for strays.
- Record every reading in the record's `read_by` (e.g. `"main; blind: opus-low, neon-high; judge: main"`),
  and check it before ordering another re-read of the same act. Save each reader's literal output beside the scan
  (`<scan>.<reader>.txt`): the session's log is gone later.

## Typical slips per model

- **GPT-6.1 Terra**: one secondary detail (a year, an age, a mother's name) read wrongly *without* a `[?]` flag, so check
  those fields. Seen in the older test; in the newer one GPT-6.2 Sol made 1 confident error.
- **Opus 5.6** (3–4 confident errors in 58 fields) and **Sonnet 5.6** (1–4): Opus low gave a wrong year as certain, so check
  years against the page header and neighbouring acts.
- **All models** overuse `[?]` on readings that are actually right. Treat a flag as "check this", not as "wrong".

Full ranking, method and limits: docs/scan-model-benchmark.md in the skill's GitHub repository.
