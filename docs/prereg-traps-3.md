# The working sentence against a neutral one, on 120 new traps. Written before the run (2026-12-14)

Committed and pushed before the model answered, so the method can't follow the answers.

**Where the question comes from.** On S6p's 40 trap pairs, llama3.1:8b answered 16 of 40
Indonesian traps right under the lenient rule (31 of 40 in English). With one added sentence
asking for the working (S6v, [`prereg-traps-2-working.md`](prereg-traps-2-working.md)) it
answered 22; with a neutral thank-you of about the same length in the same place (S6w,
[`prereg-traps-2-neutral.md`](prereg-traps-2-neutral.md)) it answered 20. Working against
neutral was 10 tasks against 8 (+0.05, 95% −0.15 to +0.25, exact McNemar p = 0.81):
pre-registered reading "unclear". S6w's own power table said 40 tasks could only find a large
difference. S6p's suite has now been used four times. This run asks S6w's question again on a
new, larger set of traps, and, since the new set needs a baseline anyway, asks S6p's question
(is Indonesian worse than English on the bare prompts?) again on new tasks.

## 1. The new suite

[`examples/suites/benchmark-traps-3.yaml`](../examples/suites/benchmark-traps-3.yaml): **120
trap tasks, each asked in English and in Indonesian with the same numbers (240 cases)**, 30 in
each of four areas: time, rates and work; money, percentages and averages; counting and logic;
geometry, units and everyday problems. Every reference is a whole number, so no judge is
needed. **Claude wrote every task, English and Indonesian** (four Claude instances, one per
area, each told not to repeat any trap from `benchmark.yaml`, `benchmark-traps.yaml` or
`benchmark-traps-2.yaml`). **Every check was also done by Claude instances, not by people:**
the writers recomputed their own references with scripts (not kept in the repo) and checked
each trap answer differs from the reference; then two fresh Claude (Opus) instances, which had
not written them, recomputed all 120 references and read every Indonesian prompt against its
English one (section 7). **No native speaker and no other person has checked them**, the
Indonesian included. Several are well-known puzzle types rewritten with Indonesian names and
rupiah, and some are close relatives of earlier traps (e.g. `speed-overtaking-trains` uses the
"add the two lengths" step of S6p's `tunnel`). A test checks that no task id repeats an earlier
suite's (not that no idea repeats), that every reference is a whole number the scorer accepts,
and that both languages of a task share the reference.

The prompts follow S6p's form: the question, then the answer-format sentence, `End your reply
with a line of the form "Answer: <number>".` / `Akhiri jawaban dengan baris berbentuk
"Jawaban: <angka>".`, or, for the 19 tasks whose answer is an amount of rupiah, S6p's
`"Answer: <amount in rupiah, digits only>"` / `"Jawaban: <jumlah dalam rupiah, angka saja>"`
(so "Rp 1,7 juta" isn't scored as 17).

## 2. Three versions of each prompt, one session

| arm | the prompt | from |
|---|---|---|
| bare | as in the suite | S6p's form |
| working | "Show your working step by step first." / "Tunjukkan cara pengerjaannya langkah demi langkah terlebih dahulu." before the format sentence | S6v's sentence, unchanged |
| neutral | "Thank you very much for the time you gave today." / "Terima kasih banyak atas waktu yang Anda berikan hari ini." in the same place | S6w's sentence, unchanged |

The sentences are inserted in memory by `scripts/measure_traps_3.py` (`arms`, which calls
S6v's `with_working` and S6w's `neutral`); a test checks each prompt is the bare one with only
that sentence added. Both Indonesian sentences are Claude's; no native speaker has checked
them.

**Unchanged from S6p, S6v and S6w:** llama3.1:8b, Ollama digest
`46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` (the answer step refuses to
start on another, and `summary` refuses if any run's recorded digest differs); temperature 0,
seed 0, at most 1,024 tokens, one request at a time, no response cache, a fresh load with one
warm-up request for each arm; both scorers (`final_answer_lenient` decides, `final_answer`
strict is reported beside it); no judge. Unlike S6v and S6w, all three arms are answered in
one session, in the order bare, working, neutral, so no arm is a saved run from another day.
The Ollama version is recorded per arm (0.40.18 at the time of writing). `summary` refuses if
any of this run's three arms recorded another digest or a RAM-watchdog action.

## 3. Method, fixed now

1. **Answers:** `measure_traps_3.py answer` on a private server (127.0.0.1:11436,
   `LLAMA_ARG_CACHE_RAM=0`, prompt cache off, `OLLAMA_MODELS` the PC's models folder), one
   model loaded, unloaded after. A case that fails at the server is left out and recorded
   (`failed_cases`); a task with a missing case is dropped from each paired test that compares
   the arm missing it (the answer-found tests pair one language at a time). If any arm has a
   failed case, or the RAM watchdog acts, the whole session (all three arms) is repeated once,
   and the second session is analysed whatever it gives. The prompt cache being off is checked
   afterwards in the server log ("prompt cache is disabled", once per load) and reported.
   **All 120 tasks are analysed as committed.** A task found faulty after the answers exist
   (a wrong reference, an ambiguous or mistranslated prompt) is listed, and the tests are
   repeated without it only as a descriptive figure; that never changes either reading.
2. **Primary test (one): Indonesian with the working sentence against Indonesian with the
   neutral sentence.** Lenient rule. For each of the 120 tasks, c = right with working (1/0)
   minus right with neutral (1/0). Exact two-sided McNemar test (binomial(n, 1/2) on the tasks
   where c is not 0), alpha 0.05. 95% interval for the mean of c: seeded percentile bootstrap
   over tasks (10,000 resamples, seed 11).
3. **Its reading, decided now** (S6w's `verdict`, unchanged):
   - rejects, more tasks right only with working: **"the working sentence beats a neutral
     one"**;
   - rejects the other way: **"a neutral sentence beats the working one"**;
   - does not reject, and the neutral arm got at least as many Indonesian tasks right: **"no
     evidence the working sentence does more than a neutral sentence, which scored at least as
     many"** (not evidence that they are equal: it is read with the interval);
   - otherwise: **"unclear: the working sentence scored more than the neutral one, but not
     significantly"**.

   The saved reading carries the difference, its interval and p.
4. **Layout qualifiers, decided now** (a reply with at most 2 non-blank lines is "bare", as
   in S6v and S6w): if **half or more** of the Indonesian replies with the working sentence
   are bare, the reading adds "the working sentence did not get most Indonesian replies laid
   out in steps, so this does not compare the working given with a neutral sentence"; if
   **fewer than half** of the Indonesian replies with the neutral sentence are bare, it adds
   "the neutral sentence also got most Indonesian replies laid out in steps". The bare arm's
   own count of bare Indonesian replies is reported beside them.
5. **Registered secondary test, with its own reading (it does not change the primary's):
   S6p's question on the new traps.** Bare prompts, lenient rule: per task, right in English
   (1/0) minus right in Indonesian (1/0); exact McNemar, alpha 0.05, bootstrap interval as
   above; S6p's reading (`measure_traps_2.verdict`): rejects with more tasks right only in
   English, **"supported: Indonesian traps answered wrong more often than the same English
   ones"**; rejects the other way, **"reversed: English traps answered wrong more often than
   the same Indonesian ones"**; otherwise **"not supported: no evidence of a gap at this
   size"**. The two tests ask different questions of different arms, so no correction is
   applied across them; both p values are reported, and the headline reading is the primary's.
   This reading is about these Claude-written Indonesian texts: it cannot separate a gap in
   the language from the quality of the translation (unnatural Indonesian could lower the
   Indonesian score by itself). In the primary both arms share the same Indonesian text, so
   this mostly cancels there.
6. **Descriptive, not used for either reading** (their p values are unadjusted and are not
   tests; any breakdown by area is post hoc): (a) the test rows under the strict rule (the
   qualifiers, truncation drop, pooled figure and answer-found tests are lenient only);
   (b) English with working against English with neutral; (c) the English/Indonesian gap with
   each sentence; (d) working against bare and neutral against bare, per language (S6v's and
   S6w's comparisons on new tasks); (e) replies where the lenient rule finds an answer, per
   arm and language, and McNemar on "answer found" in Indonesian, working against neutral
   (with S6w's stated-answer wording as a label), working against bare and neutral against
   bare; (f) the primary and the gap test with every task dropped that has a truncated reply
   in any arm; (g) the primary pooled with S6w's 40 tasks (160; this run's part is the
   primary's task set), one McNemar over both: S6w's data are where the question came from, so
   this is not a test and its p is not a headline; (h) replies answering the
   thanks (first 100 characters), bare replies, median characters and lines, replies with
   more English than Indonesian marker words, replies with no answer found under each rule,
   truncated replies, `input_tokens` per arm. No answer is re-scored by reading.
7. **The ambiguous-request comparison is not registered.** S6o's "the 8 new ambiguous requests
   were noticed in 18 of 24 English answers against 8 of 24 Indonesian ones" was Claude's post
   hoc reading. Testing it needs ambiguous tasks and a fixed way to score "noticed" (a person's
   labels or a validated judge), and this run adds neither, so it stays open.

## 4. Size, from a power calculation

`uv run python scripts/measure_traps_3.py power` (`mt.power` with one model: on each task the
two arms disagree with probability `discordant`, and when they do, the working arm is the
right one often enough that the expected difference in accuracy is `lead`; exact McNemar at
alpha 0.05, two-sided, 2,000 simulations a row, seed 11; rejections in the wrong direction are
counted too, but at 120 tasks they are at most 0.002). The discordance rates come from the
runs so far: working against neutral in Indonesian, 18 of 40 tasks (0.45, S6w); working
against bare, 16 of 40 (0.40, S6v). **The realistic row is 0.45.** 0.30 is the optimistic
case: at the same lead, fewer discordant tasks give more power.

| tasks | discordant | lead 0.05 | lead 0.10 | lead 0.15 |
|---|---|---|---|---|
| 40 | 0.30 | 0.05 | 0.14 | 0.33 |
| 40 | 0.45 | 0.05 | 0.11 | 0.22 |
| 80 | 0.30 | 0.09 | 0.31 | 0.65 |
| 80 | 0.45 | 0.08 | 0.21 | 0.44 |
| **120** | **0.30** | **0.13** | **0.46** | **0.84** |
| **120** | **0.45** | **0.11** | **0.33** | **0.64** |
| 160 | 0.30 | 0.18 | 0.60 | 0.94 |
| 160 | 0.45 | 0.13 | 0.42 | 0.77 |
| 240 | 0.30 | 0.26 | 0.79 | 0.99 |
| 240 | 0.45 | 0.18 | 0.60 | 0.92 |

The secondary (English against Indonesian, bare, 120 tasks, discordant 0.425 as in S6p):
power 0.33 for a gap of 0.10, 0.92 for 0.20, 1.0 for S6p's observed 0.375.

**Why 120.** The GPU is not what limits the size. At S6p's, S6v's and S6w's speeds (1.25 to
1.8 s a reply), the six replies of a task take about 9 s, so the ~1.5 hours available would
answer about 600 tasks. What limits it is writing and checking new tasks in one night; 120
(the size asked for) is what could be written, recomputed by Claude and reviewed by Claude in
one night. **The only estimate of this contrast is S6w's lead of 0.05, and at 120 tasks the
power for it is about 0.1** (0.11 at the observed discordance), which no feasible set would
fix (240 tasks: 0.18). A lead of 0.10 would be found about one time in three (0.33); a lead
of 0.15, the size of S6v's gain over the *bare* prompts, about two times in three (0.64), but
S6w suggests much of that gain came from adding any sentence (neutral 20 against bare 16), so
0.15 is an optimistic guess for working against neutral. So **a non-rejection here is weak
evidence**, and the likely reading is "unclear" or "no evidence" if the true lead is as small
as S6w's estimate. What the run does give is a tighter interval: with discordance about 0.45,
the 95% interval of the difference is about ±0.12 wide each side (SD about 0.67 per task, SE
about 0.061), against ±0.20 at 40 tasks, so it mainly bounds the lead. Said now, so that no
reading leans on a non-rejection.

## 5. Expectation, written now

Bare prompts: English 80-100 of 120, Indonesian 50-75 (S6p's pattern: most Indonesian replies
bare, most English ones laid out), and the secondary test rejects with English ahead
("supported"). With the working sentence, fewer than 20 of 120 Indonesian replies are bare, and
Indonesian scores more than with the bare prompts. With the neutral sentence, most Indonesian
replies stay bare (the layout qualifier does not fire). Working against neutral in Indonesian:
the working arm ahead by 5 to 15 tasks; the primary test does not reject, so the reading is
"unclear". Fewer than 5 replies in each language answer the thanks.

## 6. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6x.log
    uv run python scripts/measure_traps_3.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_3.py summary --out docs/results/traps-3.json

## 7. The reviews, before this commit

Three fresh Claude (Opus) instances, none of which wrote the tasks, reviewed the draft (no
answers existed). Two recomputed every reference (all 120 were right) and read every
Indonesian prompt against its English one; one reviewed this file, the script and the tests
(it reproduced the power table and found the code computes what this file says). What they
found, and what was done:

- **Tasks, high (1), fixed:** `id-trap-geo-square-diagonal` read as "a *persegi panjang*
  (rectangular) tile", which makes the area undefined; reworded to "Sebuah ubin berbentuk
  persegi memiliki diagonal sepanjang 10 cm".
- **Tasks, medium (6), fixed:** in Indonesian, "dua kali lebih panjang/cepat" can be read as
  three times (`geo-square-double`, `work-sewing-join`): reworded to "dua kali panjang semula"
  / "kecepatan menjahitnya dua kali kecepatan Sari". `time-slow-clock` could mean 4 minutes
  per hour the clock shows: now "4 minutes in every real hour, showing only 56 minutes for each
  hour that really passes" (and the Indonesian to match). Rupiah answers written "Rp 1,7 juta"
  would be scored as 17: the 19 rupiah-answer tasks now use S6p's digits-only format line.
  `geo-ladder-slide` was a famous textbook exercise number for number: new numbers (25 m,
  foot 15 m, top slides 13 m; reference 9, trap 13). `avg-equal-spend` was the harmonic-mean
  trap of S6o's `average-speed` in money: made unequal (Rp 60,000 and Rp 120,000; reference
  9000) and renamed `avg-fuel-two-buys`.
- **Tasks, low, fixed:** `pct-rate-increase` had S6p's `price-rise` answer (25): now 4% to 6%
  (reference 50); `geo-stair-carpet` was the classic 3-4-5 numbers: now 2 m and 5 m (reference
  7); "football field" of 30 m by 20 m became a futsal court; awkward Indonesian in
  `units-coin-bag`, `everyday-two-coins`, `units-glasses`, `time-oven-batches` ("kloter") and
  `time-ferry-crossings` reworded; one criteria line's trap value corrected. **Left as they
  are:** several well-known puzzle types (frying tempeh, two phones at ±20%, grid squares,
  matchstick squares), which the suite header admits; `pct-order-difference`'s reference of 0.
- **Method, high (1), acted on:** nothing stopped a faulty task being dropped after the
  answers: all 120 are now analysed as committed (section 3, item 1).
- **Method, medium (6), acted on:** `summary` now refuses a run the watchdog acted on; a
  failed case now means one whole rerun; the power text now leads with the realistic row and
  S6w's 0.05 estimate and says the run mainly bounds the lead; the secondary reading now says
  it can't separate language from translation quality; the neutral layout qualifier no longer
  claims a comparison with the bare arm; who checked what is now stated (every check by
  Claude, none by a person).
- **Method, low (8), acted on:** the pooled figure uses the primary's task set and carries a
  note; "every paired test", the digest wording, the strict-rule scope, the "secondary" label
  in a code comment and the format line for money tasks were made exact; the cache check is
  now a stated step; descriptive p values are said to be unadjusted and area breakdowns post
  hoc; the id test also covers `benchmark.yaml` and the text says "no task id repeats"; four
  tests added (a missing case, the exactly-half layout boundary, S6w's counts reproduced by
  `s6w_scores`, the sentence's position). Not added: a test of `main()`'s refusal paths with
  temporary folders.
