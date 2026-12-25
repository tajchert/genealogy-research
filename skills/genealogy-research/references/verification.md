# Verification: checking a tree or chronicle against records

Contents: workflow · brief template · report template · change-log template.

Read when the user brings a list of facts to verify (a "zlecenie", a chronicle, a tree someone else maintains), or for a
sweep of the remaining "User tree" facts. Typical compiled-tree errors: `methodology-special-cases.md`.

## Workflow

1. **Parse the commission into items** (keep its numbering, e.g. A1…D); map each person to tree IDs
   (`gedcom_research_queue.py --find`), dump all of them into one file helpers read (`--dump a,b,c`).
   If the commission prescribes an output table, use it verbatim in the brief and the report.
2. **Brief = "already established (don't search again)" + "open alternatives (don't pick one)"**.
   Conflicts often dissolve when both versions are true (a mother's name put on her daughter; a
   suburb vs a town of the same name). Route each record to the site that holds it before assigning it.
3. **Two labels per item — verdict and confidence.** Verdict: ✔ confirmed · ✎ corrected (give the old
   value) · ✗ refuted · ⚠ identity/duplicate (decision left to the tree keeper) · ⌂ offline (book exists,
   not online: archive + fonds + letter) · ∅ not found (where searched, per site) · – not checked.
   Confidence of the act-based value: Proven / Almost certain / Probable / Lead.
4. **Diagnose each discrepancy** before calling the tree wrong (`reading-records.md` → Why the tree differs). The main
   session re-reads every scan that *changes* a tree value first. A confirmation only a helper has read stays
   Almost certain, with "read by helper" in the citation, until the main session has opened the scan. Overturning a tree
   value is never risk-free: one agent's reading isn't enough for Proven (`methodology.md` → When a fact is Proven).
5. **Don't restructure someone else's master tree on weak evidence.** Corrections and proven additions
   go into the GEDCOM; index-only leads go to the change log's "leads" section and a note, not as linked
   people. Never delete a suspected duplicate — flag it.
6. **Deliver every round, unasked**: the report; the user's full GEDCOM corrected with
   `gedcom_patch.py` (same IDs, version suffix `…b.ged`, old values as notes, validated); a plain-text
   change log since the previous delivery for whoever keeps the tree; the research bundle with
   findings.json. Ask once who keeps the tree and in which program.
7. **Rounds**: append a dated UPDATE to the same brief; new helpers read previous helpers' notes; each
   change log has "corrections to the previous round" and "negatives — don't repeat".
8. Check who may order missing civil records (`record_access.py`) before planning requests: a descendant
   can't order a great-uncle's acts.

## Verification brief (handing checks to a person, helper or another session)

1. Goal and what happens to results (statuses change, hedges removed, GEDCOM updated).
2. Rules: proof standard (scan or odpis read = proposed as Proven, the main session decides after opening it, by `methodology.md` → When a fact is Proven;
   index/grave = Probable; identity needs ≥2 identifiers),
   Gregorian dates, list of living people (do not research), Geneteka by hand-off (paced browser only in `ignore` mode), negatives count.
3. "Already established — don't search again" and "Open alternatives — don't pick one".
4. Return format, one row per fact: person (ID) | fact | in book/tree | per record | source (archive, fonds,
   unit, year, act, scan, URL) | quoted key line | verdict | confidence | notes; plus "searched without
   result (per site)" and optional record extracts for the gallery.
5. Part A: each hedge in the book; Part B: tree-only ancestors by branch; Part C: tree-only dates on
   otherwise proven people; Part D: USC copies the user must order (person, date, office, who may order it).
6. Attach the current book, the GEDCOM (`--dump` of every person into one file), and the last change log.

## Verification report (Markdown; use the commission's own format if it gives one)

```
# Weryfikacja danych z drzewa – <rodzina> – <data> (runda <n>)
Legenda: werdykt ✔ zgodne · ✎ poprawione · ✗ obalone · ⚠ tożsamość/duplikat · ⌂ offline – kwerenda
· ∅ nie znaleziono · – nie sprawdzono. Pewność: Udowodnione (skan przeczytany; kto czytał) / Prawie pewne /
Prawdopodobne (indeks, nagrobek, baza) / Trop. Daty gregoriańskie, juliańskie w nawiasie (jul.).
Skróty źródeł: SSt = <parafia, AP, zespół, wzór URL> …

## Najważniejsze zmiany (max 10, jedno zdanie każda)
1. ✎ <Osoba> ur. 13 III 1871, nie 30 III – <akt>; przyczyna: „тринадцатаго” odczytane jako „тридцатаго”.

## Tabela
| Poz. | Osoba (ID) | Fakt | W drzewie | Według aktu | Werdykt | Pewność | Źródło (akt, sygn., skan, URL) | Fragment aktu | Uwagi |

## Sprawdzono bez rezultatu (per serwis – nie „brak online”)
- <serwis> · <parafia> · <lata> · <typ> · <nazwiska/warianty> · <co obejrzano>

## Wymaga Ciebie / kwerendy
1. <link lub wzór listu> – co rozstrzygnie – kto może zamówić

## Zmiany w GEDCOM (plik <nazwa>)
Prywatność: …
```

## Change log for whoever keeps the tree (`Zmiany_od_poprzedniego_raportu.txt`)

Build it from `gedcom_patch.py --changelog changes.tsv`; take every count from the summary, never from grep.

```
AKTUALIZACJA WERYFIKACJI – <rodzina>
Data / runda: …   Dotyczy: uzupełnienie raportu <plik> z <data>
Nowy plik drzewa: <…b.ged> – zastępuje <…ged>; identyfikatory zachowane; przy każdej zmianie cytat źródła,
„Pewność: …” i „Poprzednio w drzewie: …”.
Skąd nowe dane: …   Skróty źródeł: …
A. KOREKTY WOBEC POPRZEDNIEJ RUNDY
B. NOWE FAKTY – UDOWODNIONE (skan odczytany) – osoba (ID), zdarzenie, źródło, co akt podaje
C. USTALENIA Z POPRZEDNIEJ RUNDY, KTÓRE TERAZ WESZŁY DO GEDCOM-u (tylko lista)
D. NOWE TROPY (tylko indeks – nie dodane jako powiązania)
E. NEGATYWY (sprawdzono – nie powtarzać)
F. NADAL OTWARTE (co rozstrzygnie, gdzie)
Duplikaty: oznaczone notatką, nie usunięte – decyzja należy do Ciebie.
Prywatność: …
```
