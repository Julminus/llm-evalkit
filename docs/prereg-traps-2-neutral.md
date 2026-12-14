# The control arm for S6v: does a neutral sentence of the same length do as much? Written before the run (2026-12-14)

Committed and pushed before the model answered, so the method can't follow the answers.

**Where the question comes from.** S6v ([`prereg-traps-2-working.md`](prereg-traps-2-working.md),
README "asking for the working") added one sentence, "Show your working step by step first." /
"Tunjukkan cara pengerjaannya langkah demi langkah terlebih dahulu.", to llama3.1:8b's prompts
on S6p's 40 trap pairs. Under the lenient rule its Indonesian score went from 16 to 22 of 40
(11 tasks gained, 5 lost, +0.15, 95% −0.05 to +0.325, exact McNemar p = 0.21): pre-registered
reading "unclear". Its pre-registered format qualifier fired: 6 of the 11 tasks gained had no
answer the lenient rule could find in S6p, and Indonesian replies with an answer found rose
from 27 to 37 of 40. Its Limits said there was no control arm: a longer prompt alone might do
the same. This run is that control arm.

## 1. What changes, and what doesn't

**The one change from S6v:** in the same place (just before each prompt's answer-format
sentence), a neutral sentence instead of the working one:

- English: "Thank you very much for the time you gave today."
- Indonesian: "Terima kasih banyak atas waktu yang Anda berikan hari ini."

**Why it is neutral:** it is a polite thank-you that asks for nothing: not the working, not
steps, not care, not the answer or its format, and it names nothing in the task. A test checks
that it holds none of the words "step", "working", "answer", "line", "langkah", "jawaban",
"baris", "cara". It is not content-free in every sense: a thank-you is content, politeness may
itself change how a model replies (it may draw a "You're welcome" or a shorter, chattier
reply), and mid-prompt it reads oddly. That is part of what "any added sentence" means here,
and it goes in the Limits; replies that answer the thanks are counted (item 7). Its register
is formal ("Anda"), while one suite prompt uses "kamu". **Why about the same
length:** S6v's sentences are 7 words each (37 and 66 characters); these are 10 words each
(48 and 58 characters), so English is a little longer and Indonesian a little shorter. The
model's tokenizer is not available offline, so the token counts are not matched in advance;
they are reported after the run from `answers-meta.json` (`input_tokens` over the 80 prompts:
S6v's prompts added 1,080 tokens to S6p's 5,846, about 13.5 a prompt). Fixed now: if the
neutral sentence adds more than 5 tokens a prompt more or less than that (outside 8.5-18.5),
the length mismatch goes in the Limits. The Indonesian is
Claude's faithful rendering of the English; **no native speaker has checked it.** Example, the
first task in full:

> Di sebuah terminal, bus A berangkat setiap 12 menit dan bus B berangkat setiap 18 menit.
> Keduanya berangkat bersamaan pada pukul 06.00. Berapa menit kemudian keduanya berangkat
> bersamaan lagi? Terima kasih banyak atas waktu yang Anda berikan hari ini. Akhiri jawaban
> dengan baris berbentuk "Jawaban: <angka>".

The change is made in memory by `scripts/measure_traps_2_neutral.py` (`neutral`, which calls
S6v's `with_working` with this sentence; that function gained a `sentence` argument, default
S6v's, so S6v's behaviour is unchanged). A test checks that each prompt equals S6v's prompt
with the working sentence swapped for this one and that nothing else in any case changes.

**Unchanged from S6v:** the 40 tasks (80 cases) and their references; llama3.1:8b, Ollama
digest `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` (the answer step
refuses to start on another; `summary` refuses if any run's recorded digest differs); Ollama
0.40.18; temperature 0, seed 0, at most 1,024 tokens, one request at a time, no response cache,
a fresh load with one warm-up request; both scorers (`final_answer_lenient` decides,
`final_answer` strict is reported beside it). Only llama3.1:8b answers.

**The comparison arm is S6v's saved answers** (`docs/results/benchmark-traps-2-working/`), made
today at 10:38-10:43 in another server session. S6v's same-session rerun of S6p's prompts was
identical to S6p's on all 80, so drift across sessions has not been seen on this setup, but it
is checked again: S6v's prompts (with the working) are answered first, in the same session
(`docs/results/benchmark-traps-2-working-rerun/`); the number of replies identical to S6v's is
reported, and the primary test is repeated against this rerun (secondary). If that changes the
reading, both are reported and the reading (in the script) adds "sensitive to the baseline
(against the same-session rerun: ...)". The suite has
now been used four times (S6p, S6s, S6v, this), so this asks about this model on this suite.

## 2. Method, fixed now

1. **Answers:** `measure_traps_2_neutral.py answer` (measure_traps' answer step, as in S6p,
   S6s and S6v): S6v's prompts again, then the prompts with the neutral sentence, each from a
   fresh load, on a private server (127.0.0.1:11436, `LLAMA_ARG_CACHE_RAM=0`, prompt cache off,
   `OLLAMA_MODELS` the PC's models folder), one model loaded, unloaded after. A case that fails
   at the server is left out and recorded; a task with a missing case is dropped from every
   paired test. A run during which the RAM watchdog acts is invalid and is repeated.
2. **No judge.**
3. **Primary test (one): Indonesian with the working sentence (S6v) against Indonesian with
   the neutral sentence (this run).** Lenient rule. For each of the 40 tasks, c = right with
   working (1/0) minus right with neutral (1/0). Exact two-sided McNemar test (binomial(n, 1/2)
   on the tasks where c is not 0), alpha 0.05. 95% interval for the mean of c: seeded
   percentile bootstrap over tasks (10,000 resamples, seed 11).
4. **The reading, decided now** (`verdict` in the script, lenient rule):
   - The test rejects with more tasks right only with working: **"the working sentence beats
     a neutral one"**.
   - It rejects the other way: **"a neutral sentence beats the working one"**.
   - It does not reject, and the neutral sentence got at least as many Indonesian tasks right
     as the working one (at least 22 of 40): **"no evidence the working sentence does more than
     a neutral sentence, which scored at least as many"**. This is not evidence that the two
     are equal; it is read with the interval of c, which the saved reading carries.
   - Otherwise (not rejected, the working sentence ahead on the point estimate): **"unclear:
     the working sentence scored more than the neutral one, but not significantly"**.
5. **Layout qualifier, decided now:** a reply with at most 2 non-blank lines is "bare" (S6v's
   definition). S6p: 35 of 40 Indonesian replies bare; S6v with working: 4. If **fewer than
   half** of the Indonesian replies with the neutral sentence are bare (fewer than 20 of 40), the reading adds "the
   neutral sentence also got most Indonesian replies laid out in steps, so it did not leave the
   layout as in S6p": the sentence would then not separate "the working asked for" from "the
   working given".
6. **Second registered test, with its own reading (it does not change the primary's):** S6v's
   strongest signal was the stated answer (Indonesian replies with an answer the lenient rule
   finds: 27 in S6p, 37 with working). Per task, found with working (1/0) minus found with the
   neutral sentence (1/0), Indonesian; exact McNemar, alpha 0.05, bootstrap interval as above
   (`found_verdict`):
   - rejects, working ahead: **"the working sentence gets the Indonesian answer stated more
     often than a neutral one"**;
   - rejects the other way: **"a neutral sentence gets the Indonesian answer stated more often
     than the working one"**;
   - not rejected, the neutral sentence at least as many found: **"no evidence the working
     sentence gets the answer stated more often than a neutral sentence, which got at least as
     many stated"**;
   - otherwise: **"unclear: more answers stated with the working sentence, but not
     significantly"**.

   The two tests ask different questions (right answers; stated answers), so no correction is
   applied; both p values are reported, and the headline reading is the primary's.
7. **Secondary, not used for either reading:**
   (a) **neutral against S6p** (does any added sentence move the score?): S6v's tests with the
   neutral answers in place of the working ones: Indonesian and English, McNemar and
   interval; the EN/ID gap with the neutral sentence (McNemar, interval) and its change from
   S6p (sign-flip test, interval);
   (b) **the labelled-answer rate:** per arm (S6p, working, neutral) and language, replies
   where the lenient rule finds an answer; paired McNemar and interval on "answer found",
   Indonesian neutral against S6p and English neutral against S6p;
   (c) English with working against English with neutral, McNemar and interval;
   (d) the lenient-rule right-answer tests (primary, English, neutral against S6p) with the
   tasks dropped that have a truncated reply in either sentence arm (S6v's 6 truncated ids
   plus this run's; not the strict rule, the stated-answer tests or the rerun);
   (e) the primary test against the same-session rerun of S6v's prompts;
   (f) everything under the strict rule.
8. **Descriptive:** replies that answer the thanks ("thank", "welcome", "my pleasure",
   "terima kasih", "sama-sama", "kembali kasih" in the first 100 characters), per arm and
   language; bare replies, median characters and lines, replies with more English marker
   words than Indonesian ones, per arm and language; replies where each rule finds no answer;
   truncated replies; `input_tokens` for each run (the length check). No answer is re-scored by
   reading.

## 3. Power, computed now

`uv run python scripts/measure_traps_2_neutral.py power` (`power_vs`, seeded, 2,000 runs per
row): S6v's working arm is fixed at 22 right and 18 wrong in Indonesian; with the neutral
sentence each of the 18 is right with probability `flip`, and each of the 22 is wrong with the
probability that makes the expected neutral score the target. A hit is the test finding the
working sentence ahead. `flip` is an assumption; S6v against S6p churned more (11 of 24 gained,
5 of 16 lost).

| expected Indonesian right with the neutral sentence | flip = 0.1 | flip = 0.3 |
|---|---|---|
| 10 of 40 | 0.92 | 0.73 |
| 13 | 0.72 | 0.46 |
| 16 (S6p's level: the extra length does nothing) | 0.38 | 0.19 |
| 19 | 0.09 | 0.04 |
| 22 (as much as the working) | 0.001 | 0.003 |

The same simulation for the second test, S6v's 37 of 40 answers found fixed: 0.93 / 0.87
(flip 0.1 / 0.3) if the neutral sentence leaves 27 found (S6p's count), 0.68 / 0.58 at 30,
0.21 / 0.18 at 33. Both tables fix S6v's arm at its observed result, one temperature-0 draw
that may overstate the true effect (an estimate picked because it looked large tends to
shrink), so the real power is if anything lower than shown.

**What this run can and can't detect.** If the neutral sentence leaves Indonesian at S6p's 16,
the effect S6v saw (6 tasks), the primary test finds the working sentence ahead only about one
time in five to two in five. So "unclear" is a likely outcome even if the working sentence
is what helped, and a non-rejection is weak evidence either way. A test this small can only
find a large difference (the neutral sentence well below S6p). The second test has more power if the
neutral sentence leaves the stated-answer rate where S6p had it. This is said now so that no
reading leans on a non-rejection.

## 4. Expectation, written now

The neutral sentence leaves the layout mostly as in S6p (at least 25 of 40 Indonesian replies
bare, so the layout qualifier does not fire). Indonesian with it scores 15-20 of 40, between
S6p's 16 and S6v's 22, and the answer is found in 27-33 Indonesian replies (fewer than S6v's
37). The primary test does not reject, the working sentence ahead on the point estimate, so the
reading is "unclear". The second test rejects with the working sentence ahead. Fewer than 5
replies in each language answer the thanks. English stays within 3 of S6p's 31. The rerun of S6v's prompts matches
S6v's replies on at least 70 of 80.

## 5. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6w.log
    uv run python scripts/measure_traps_2_neutral.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2_neutral.py summary --out docs/results/traps-2-neutral.json

## 6. The review, before this commit

A fresh Claude (Opus) instance reviewed a first draft of this file and the script (no answers
with the neutral sentence existed; it reproduced the power table and ran the tests). Its
findings, and what was done:

- **High (1), acted on:** the primary test will most likely read "unclear" (power about 0.2 to
  0.4 at the effect S6v saw), while S6v's strongest signal, the stated answer (27 to 37), had
  no reading here. It is now a second registered test with its own fixed reading (item 6) and
  power rows; it is not Holm-corrected with the primary, because it asks a different question
  and does not change the primary's reading.
- **Medium (4), acted on:** "a longer prompt does as much" claimed equivalence from a
  non-rejection, and the arm is one polite sentence, not just length: the branch now reads "no
  evidence the working sentence does more than a neutral sentence, which scored at least as
  many", and the saved reading carries the interval and p. The baseline-sensitivity rule was
  in prose only: the script now adds it to the reading, with a test. The thank-you may not be
  neutral in effect: replies answering the thanks are now counted, and the Limits will say a
  thank-you is content. The power fixes S6v's observed arm: section 3 now says the real power
  is if anything lower.
- **Low (5), acted on:** the truncation drop is narrowed in the text to what the code does (the
  lenient right-answer tests); `summary` now also checks the digest of S6p's own answer folder;
  the layout qualifier uses a share of the replies, not a fixed 20; a length tolerance is fixed
  now (8.5-18.5 added tokens a prompt); `found_test`'s denominator is documented. The reviewer
  found the Indonesian faithful and natural (noting formal "Anda" against one "kamu" in the
  suite) and the code otherwise matching the draft.
