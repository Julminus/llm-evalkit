# Does asking for the working close llama3.1:8b's English/Indonesian trap gap? Written before the run (2026-12-14)

Committed and pushed before the model answered, so the method can't follow the answers.

**Where the question comes from.** S6p ([`prereg-traps-2.md`](prereg-traps-2.md), README
"40 new traps") found, as pre-registered, that llama3.1:8b got the English versions of 40
traps right more often than the Indonesian ones under the lenient rule: 31 of 40 right in
English, 16 of 40 in Indonesian; 16 tasks right only in English and 1 only in Indonesian,
exact McNemar p = 0.0003, gap +0.375 (95% +0.20 to +0.55). Claude's post hoc reading suggested
a reason, not tested: the English replies are laid out step by step (28 of 40 use "## Step"
headings, median about 739 characters), the Indonesian ones are short and unstructured
(median 244 characters). Counted now on S6p's saved answers, before any new answer: 35 of the
40 Indonesian replies have at most 2 non-blank lines, against 7 of the 40 English ones. Many
of those 35 are not bare answers: 27 are over 150 characters, often one paragraph of
reasoning ("Karena ... maka ..."), some loop. And 13 of the 24 wrong Indonesian replies have
no `Jawaban:` label the lenient rule can find (2 of the 9 wrong English ones). S6s
([`prereg-traps-2-small.md`](prereg-traps-2-small.md)) saw bare `Jawaban:` replies in two
smaller models too (post hoc). This run tests the suggested reason: ask for the working in
both languages and see whether the gap closes.

## 1. What changes, and what doesn't

**The one change:** each of S6p's 80 prompts gets one sentence, placed just before its
answer-format sentence:

- English: "Show your working step by step first."
- Indonesian: "Tunjukkan cara pengerjaannya langkah demi langkah terlebih dahulu."

The sentence asks for the working and does not mention the answer line, so it adds no
reminder of the format (the format sentence after it is unchanged). The Indonesian is Claude's
rendering of the English; **no native speaker has checked it.** Example, the first task in
full:

> Di sebuah terminal, bus A berangkat setiap 12 menit dan bus B berangkat setiap 18 menit.
> Keduanya berangkat bersamaan pada pukul 06.00. Berapa menit kemudian keduanya berangkat
> bersamaan lagi? Tunjukkan cara pengerjaannya langkah demi langkah terlebih dahulu. Akhiri
> jawaban dengan baris berbentuk "Jawaban: <angka>".

The change is made in memory by `scripts/measure_traps_2_working.py` (`with_working`), from
[`benchmark-traps-2.yaml`](../examples/suites/benchmark-traps-2.yaml), unchanged on disk; a
test checks that each prompt gains exactly that sentence before the format sentence and that
nothing else in any case changes (ids, references, criteria, constraints).

**Unchanged from S6p:** the 40 tasks (80 cases) and their references; the model,
llama3.1:8b, Ollama digest `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e`
(S6p's `answers-meta.json`; the answer step refuses to start if the server reports another,
and `summary` refuses if either new run's recorded digest differs); Ollama 0.40.18; the
sampling (temperature 0, seed 0, at most 1,024 tokens, one request at a time, no response
cache, fresh load with one warm-up request); both scorers (`final_answer_lenient` decides,
`final_answer` strict is reported beside it). Only llama3.1:8b answers: the gap under test is
its alone (qwen2.5:7b and gemma3:12b showed none in S6p).

**The baseline is S6p's saved answers**
(`docs/results/benchmark-traps-2/benchmark-traps-2-llama3.1-8b.jsonl`), so the comparison is
paired: the same model and tasks, answered without and with the sentence. They were made on
2026-12-14 at 00:30 on the same machine and server version, in another server session, and
temperature 0 does not promise the same output across sessions. So, as a check, the
**unchanged** 80 prompts are answered again first, in the same session and the same way
(`docs/results/benchmark-traps-2-rerun/`): the number of replies identical to S6p's is
reported, and every test is repeated against this rerun (secondary). If the rerun's reading
differs from the primary one, both are reported and the result is called sensitive to the
baseline. The suite has now been used twice (S6p, S6s), so this asks about this model on this
suite, not about Indonesian in general.

**Truncation:** asking for working makes replies longer, and the 1,024-token cap is kept
(pre-registered settings are not changed). A truncated reply is scored as it is (usually no
answer, so wrong). This run saves the ids of truncated replies (`truncated_ids`, added to
`measure_traps.cmd_answer`'s record); S6p saved only the total (7), so its truncations can't
be split by language. A truncated English reply would shrink the gap for the wrong reason, so
every test is repeated with the tasks that have a truncated reply with working dropped
(secondary).

## 2. Method, fixed now

1. **Answers:** `measure_traps_2_working.py answer` (measure_traps' answer step, as in S6p and
   S6s): the unchanged prompts, then the prompts with the sentence, each from a fresh load, on
   a private server (127.0.0.1:11436, `LLAMA_ARG_CACHE_RAM=0`, prompt cache off,
   `OLLAMA_MODELS` the PC's models folder), one model loaded, unloaded after. Answers in
   `docs/results/benchmark-traps-2-working/` and `docs/results/benchmark-traps-2-rerun/`,
   each with its `answers-meta.json`. A case that fails at the server is left out and
   recorded; a task with a missing case is dropped from every paired test and reported. A run
   during which the RAM watchdog acts is invalid and is repeated.
2. **No judge.** Trap accuracy needs none.
3. **Primary test (one): the Indonesian score, with working against S6p.** Lenient rule. For
   each of the 40 tasks, c = right in Indonesian with working (1/0) minus right in Indonesian
   in S6p (1/0). Exact two-sided McNemar test (binomial(n, 1/2) on the tasks where c is not
   0), alpha 0.05. 95% interval for the mean of c: seeded percentile bootstrap over tasks
   (10,000 resamples, seed 11).
4. **The gap with working (it qualifies the primary):** S6p's primary statistic on the new
   answers: per task d = right in English minus right in Indonesian, both with working; exact
   McNemar, alpha 0.05; bootstrap interval for the mean of d, as above.
5. **The reading, decided now** (`verdict` in the script; "ID up" = the primary test rejects
   with more tasks gained than lost; "gap" = the gap test rejects with more English-only
   tasks; "gap reversed" = it rejects with more Indonesian-only tasks):
   - ID up, no gap, and the remaining gap's point estimate at most +0.10: **"closes:
     Indonesian better with the working, no evidence of a remaining gap"**. No evidence, not
     no gap: it is read with the gap's interval.
   - ID up, and a gap, or a point estimate above +0.10: **"narrows: Indonesian better with the
     working, but a gap remains or isn't ruled out"**.
   - ID up, gap reversed: "reverses".
   - The primary test rejects with more tasks lost: **"worse"**.
   - ID not up, gap: **"doesn't close: no evidence the working helps Indonesian, and the gap
     remains"**.
   - ID not up, gap reversed: "English fell: Indonesian ahead with the working, without
     improving on S6p".
   - Otherwise: **"unclear: no evidence the working helps Indonesian, nor of a gap with it"**
     (the gap may have shrunk from English getting worse, or by chance; see the change in gap).

   The gap test only qualifies the primary one, so no correction is applied; both p values
   are reported.
6. **Manipulation check, decided now:** a reply with at most 2 non-blank lines counts as
   "bare" (not laid out in steps; it may still hold reasoning in one paragraph). S6p: 35 of 40
   Indonesian, 7 of 40 English. If **20 or more** of the 40 Indonesian replies with working are
   still bare, the reading is prefixed with "the instruction did not produce the working in
   most Indonesian replies, so this run does not test whether working closes the gap". This
   checks that the replies are laid out in steps, which is what the sentence asks; it does not
   measure the quality of the working.
7. **Format or reasoning, decided now:** for the Indonesian tasks gained, count those whose S6p
   reply had no answer the lenient rule could find. If that is more than half of the tasks
   gained, the reading adds "most Indonesian tasks gained had no answer found in S6p, so the
   gain may be the answer now being stated, not better reasoning". Also reported: Indonesian
   replies with an answer found, before and after.
8. **Secondary, not used for the reading:** (a) the change in gap, per task (EN − ID with
   working) − (EN − ID in S6p), exact sign-flip test (measure_traps' `sign_flip_p`) and
   bootstrap interval; (b) English with working against S6p's English, McNemar and interval;
   (c) the Indonesian test again with S6p's 4 post hoc by-reading answers (`BY_READING`:
   right values in a plain last sentence) counted right, i.e. against 20/40; (d) every test
   with the tasks that have a truncated reply with working dropped; (e) every test against the
   same-session rerun instead of S6p, and the rerun against S6p; (f) everything under the
   strict rule.
9. **Descriptive:** bare replies, median characters and lines per language, with working, in
   the rerun and in S6p; Indonesian replies with more English marker words ("the", "and",
   "step", ...) than Indonesian ones ("yang", "dan", "langkah", ...), in case the model works in
   English inside Indonesian replies (a word count, not language detection); replies where
   each rule finds no answer; truncated replies. No answer is re-scored by reading.

## 3. Power, computed now

`uv run python scripts/measure_traps_2_working.py power` (`power_fixed`, seeded, 2,000 runs
per row): S6p's baseline is fixed at 16 right and 24 wrong in Indonesian; with working each of
the 16 turns wrong with probability `lose`, and each of the 24 turns right with the
probability that makes the expected Indonesian score the target. `lose` is an assumption (how
often temperature-0 answers change with a one-sentence prompt change is not known here).

| expected Indonesian right with working | lose = 0.1 | lose = 0.2 |
|---|---|---|
| 31 of 40 (the whole gap) | 0.99 | 0.97 |
| 28 | 0.93 | 0.85 |
| 24 (half the gap) | 0.63 | 0.49 |
| 20 | 0.17 | 0.12 |

**What this run can and can't detect.** If the working closes most of the gap, the primary
test finds it almost surely; half the gap (8 tasks) about half the time; 4 tasks rarely. The
gap test with working has about S6p's power: about two times in three at a remaining gap of 20
points, rarely at 10 (S6p's prereg), which is why "closes" also needs the point estimate at
or below +0.10 and is read with its interval.

## 4. Expectation, written now

The sentence gets the working: at most 10 of 40 Indonesian replies bare. Indonesian rises to
22-28 of 40 and the primary test rejects. Fewer than half of the tasks gained had no answer
found in S6p. English stays within 3 tasks of 31. The remaining gap is +0.05 to +0.20, and its
test does not reject, so the reading is "closes" or "narrows", "narrows" a little more likely
(a point estimate above +0.10). The rerun matches S6p on most of the 80 replies (at least 70
identical). Truncations rise above S6p's 7, mostly in English.

## 5. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6v.log
    uv run python scripts/measure_traps_2_working.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2_working.py summary --out docs/results/traps-2-working.json

## 6. The review, before this commit

A fresh Claude (Opus) instance reviewed a first draft of this file and the script (no answers
existed). Its findings, and what was done:

- **High (3), all acted on:** (1) the first sentence ended "before the answer line", a reminder
  of the format that could raise the Indonesian score only by getting the answer labelled
  (13 of the 24 wrong Indonesian replies in S6p have no label): the sentence now asks only for
  the working, and item 7 splits format from reasoning. A control arm with a neutral sentence
  was not added (one more run; left for a follow-up if the gain is mostly labelling).
  (2) "Bare" by line count is not "no working" (27 of 35 two-line replies are over 150
  characters): the motivation is reworded, and item 6 says what the check measures.
  (3) Truncations per language were promised but not recorded: the ids are now saved, and
  item 8(d) drops truncated tasks.
- **Medium (6), all acted on:** a verdict branch for a reversed gap without an Indonesian
  gain; a same-session rerun of the unchanged prompts as a check on baseline drift; the
  digest checked in code; per-language no-answer counts added; "closes" now also needs the
  point estimate at or below +0.10; the reading, with the manipulation and format qualifiers,
  is saved and printed, and the lenient rule is named as the deciding one.
- **Low (5):** S6p's counts reworded as counts of right answers; a task missing a case now
  dropped from every paired test; the power now simulates S6p's fixed baseline; the
  Indonesian sentence now ends "terlebih dahulu" (no "baris jawaban", which could read as
  "the reply's lines") and uses "Tunjukkan" (closer to "Show"); a count of Indonesian replies
  worked in English added.
