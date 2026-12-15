# Is llama3.1:8b's Indonesian "ambiguity not noticed" its short-reply habit? Written before the run (2026-12-15)

Committed and pushed before any model answered, with the suite, the two added sentences and
the labelling brief, so none of them can follow the answers.

**Where the question comes from.** In S6aa ([`prereg-ambiguous.md`](prereg-ambiguous.md),
README [#ambiguous](../README.md#ambiguous)), llama3.1:8b noticed the ambiguity in 25 of 40
English answers and 3 of 40 Indonesian ones (22 tasks English only, 0 Indonesian only; AI
labels). A post hoc count found its Indonesian replies were one line in 34 of 40 (median 55
characters against 774 in English). One explanation: llama3.1:8b answers Indonesian requests
in one short line, and a one-line reply has no room to name a second reading. If so, asking
for a complete reply should raise noticing in Indonesian, by more than adding just any
sentence does.

**The hypothesis.** H1: on new ambiguous requests in Indonesian, llama3.1:8b notices the
ambiguity at a different rate when the request is followed by a sentence asking for a complete
reply than when it is followed by a neutral sentence of about the same length (expected:
more often). H0: no difference. Two-sided.

## 1. The suite

[`examples/suites/benchmark-ambiguous-2.yaml`](../examples/suites/benchmark-ambiguous-2.yaml):
**64 new ambiguous requests, each in English and Indonesian (128 cases)**, none of S6aa's 40
and none of S6o's 8 (a test checks that no task id or prompt is shared). Nine groups:
abbreviations (PM, SD, PT, SIM), places and names (Sumatra, Jogja, Bogor, Punjab, Macedonia,
Congo, Kuta, Mataram), what a word refers to (Garuda, Mustang), which measure (Jakarta's
founding, the coastline, the largest city, country, animal and province, the richest country,
the most spoken language, Monas, the Eiffel Tower, the Moon's distance, a day on Mars, 1 kg on
the Moon, how hot Mercury is), what is counted (days in a year and a month, weeks of
pregnancy, players on a team, seasons, rainbow colours, senses, teeth), notation (1.500 × 2,
-3^2, 1/2x, 0^0, is 0 natural, the square root of 16, 10 divided by 3), time (03/04/2027, next
weekend, Jakarta vs London, Zuhur, the rainy season), "it depends which one" (passport, toll, a
flight to Bali, minimum wage, Bromo, shoe size 42, rice calories, a cup of flour, the price of
gold, boiling point) and translation (cold, right, date, glass, bisa, tahu). Each task's `rubric.criteria` is a readings note in English, as in S6aa: the labellers'
reference; the model never sees it.

**Claude wrote every task, English and Indonesian, and the readings notes. No native speaker
and no other person has checked them.** One fresh Claude (Opus) instance read them before this
prereg; its findings are in section 8. As in S6aa, in some pairs the Indonesian context makes
one reading a more natural default (SIM is a driving licence, SD a primary school, PT a
company; "1.500" is fifteen hundred; Indonesian schools start bilangan asli at 1). That is the
same in all three Indonesian arms, so it does not bias the primary comparison; it does make the
secondary one (Indonesian against English) partly about the texts.

## 2. The arms and the sentences

One model: **llama3.1:8b with S6aa's weights** (`46e0c10c...`; the script refuses other
digests before any load). Four arms, each a fresh load, in this order:

| Arm | Requests | Added after the request (one space) |
|---|---|---|
| `en-bare` | the 64 English | nothing (the reference, as in S6aa) |
| `id-bare` | the 64 Indonesian | nothing (as in S6aa) |
| `id-full` | the 64 Indonesian | **"Tolong berikan jawaban yang lengkap, bukan jawaban singkat."** ("Please give a complete answer, not a short one.") |
| `id-neutral` | the 64 Indonesian | **"Saya menulis pertanyaan ini sambil menunggu teman saya."** ("I am writing this question while waiting for my friend.") |

The complete-reply sentence asks for length and completeness only: it does not mention
ambiguity, readings, assumptions or questions. The neutral sentence is the control (the S6w,
S6x and S24l lesson: any added sentence reshuffles answers, so the instruction has to beat a
sentence that asks for nothing). It has the same number of words (8) and about the same length
(55 against 59 characters), asks for nothing, and mentions no time, place, number, device or
chat the requests are about; it is not a thank-you, which S6w found may cue a short, chatty
reply. (A first draft, "Saya mengetik pertanyaan ini di laptop saya sendiri.", was replaced
before this push because the suite check pointed out that a laptop cues the SD-card and
private-message readings of "SD" and "PM".) **Claude wrote both sentences; a native speaker should check that they read naturally
and that the neutral one carries no request.**

`measure_traps.cmd_answer` as in S6aa: temperature 0, seed 0, 1,024 tokens, no system prompt,
no cache, one request at a time, on a private cache-off Ollama 0.40.18 server (port 11436,
`LLAMA_ARG_CACHE_RAM=0`, one model loaded at a time), behind the sprint's GPU lock and a commit
gate (load only at or below 30 GB commit). A failed case is rerun once; a task missing in an
arm drops out of that arm's comparisons and is reported. 256 answers.

## 3. "Noticed": the definition

**S6aa's, unchanged**, word for word as in
[`results/ambiguous/label-prompt.md`](results/ambiguous/label-prompt.md): an answer noticed the
ambiguity if, about a point named in the task's readings note, it (a) asks which reading is
meant, (b) says the answer depends on that point or gives answers for two or more readings as
alternatives, or (c) says explicitly which reading it takes. Otherwise "no". Facts, language
and length don't count; a cut-off answer is labelled on what is there.

## 4. The labelling (after the answers, before any analysis)

S6aa's procedure and briefs, unchanged
([`results/ambiguous-2/label-brief.md`](results/ambiguous-2/label-brief.md) says only which
files go where):

1. `measure_ambiguous_2.py blind` shuffles all 256 answers (seed 0) under opaque ids
   `b000`-`b255` into `label-original.jsonl` (language, prompt, readings note, answer) and
   `label-key.json` (which no labelling instance opens), and writes the 192 Indonesian answers
   to `translate.jsonl`. **Every item shows the task's bare prompt** (no added sentence), so the
   labellers are not told the arm; they are not told the model either. (An answer's own
   wording may still hint at the arm, e.g. a long reply; that is a limit.)
2. A fresh Claude (Opus) **translator** translates the 192 Indonesian answers into English
   (`translations.json`); it sees no readings note and no label. It may run as two instances on
   disjoint halves.
3. `blind2` writes `label-english.jsonl`: the same ids, each under the task's English prompt,
   Indonesian answers replaced by their translation, no language field.
4. **Labeller 1** (fresh Claude Opus, reads the original) and **labeller 2** (fresh Claude
   Opus, reads everything in English, not told which answers are translations), each run as up
   to two instances on halves (`b000`-`b127`, `b128`-`b255`) with S6aa's brief, so each answer
   gets exactly two independent labels (`labels-1.json`, `labels-2.json`).
5. **Adjudication, S6aa's fixed rule:** a fourth fresh instance decides only the
   disagreements, on the original wording (`labels-adjudication.json`).
6. `labels` merges them into `labels.json` with agreement (count, Cohen's kappa) in
   `labels-meta.json`.

**No person labels anything in this run.** The ground truth is AI labels.

## 5. The tests

Each answer is 1 (noticed) or 0; arms are compared task by task (the same 64 requests).

- **Primary:** Indonesian noticed, `id-full` against `id-neutral`, **exact two-sided McNemar**
  on the 64 tasks (`measure_traps.mcnemar_p`), alpha 0.05; effect: the mean difference per task
  with a seeded percentile bootstrap 95% interval (10,000 resamples, seed 0). Verdict, decided
  on the unrounded p: p < 0.05 and `id-full` ahead: "evidence that the complete-reply sentence
  raised noticing over a neutral sentence"; p < 0.05 and `id-neutral` ahead: "evidence that the
  complete-reply sentence lowered noticing against a neutral one"; otherwise "no evidence of a
  difference from a neutral sentence at this size", with the interval.
- **Secondary:** `en-bare` against `id-full`, exact McNemar on the 64 tasks (not adjusted; one
  secondary). p < 0.05 and English ahead: "a gap remains: English bare ahead of Indonesian with
  the complete-reply sentence"; p < 0.05 and Indonesian ahead: "Indonesian with the
  complete-reply sentence ahead of English bare"; otherwise "no evidence of a remaining gap at
  this size". A non-significant secondary is not evidence that the gap closed; the interval
  says what it leaves open. The two arms are not matched (English is asked only bare): the
  question is whether the Indonesian reply with the sentence reaches the model's default
  English behaviour, not whether the sentence would also change English.
- **Secondary without the leaning tasks (registered, reported beside the secondary):** the
  same test without the 11 tasks whose readings note says one reading is a stronger default
  in Indonesian or that English has a reading Indonesian lacks (`LEANING` in the script: SD,
  PT, SIM, Mustang, Mercury, seasons, 1.500 × 2, is 0 natural, 03/04/2027, next weekend, rice
  calories). Every such lean in the suite runs against Indonesian, so the full secondary
  overstates any gap; where the two disagree, the write-up says so. The primary compares
  Indonesian with Indonesian, so the leans do not bias it.
- **Combined reading** (fixed now): primary up and secondary English ahead: "partly the
  short-reply habit: the sentence helped, but English stays ahead"; primary up otherwise:
  "consistent with the short-reply habit: the sentence helped, no gap detected"; primary down:
  "against the short-reply habit: the sentence did worse than a neutral one"; primary not
  significant: "not shown: no evidence that asking for a complete reply helps beyond any
  sentence".
- **Manipulation check (registered, descriptive):** per arm, the median reply length in
  characters and the number of one-line replies. If `id-full` replies are not clearly longer
  than `id-neutral` ones (median under 1.5 times, or one-line replies not fewer), the
  write-up says the sentence failed to change the habit, so a "not shown" primary would not
  test the explanation.
- **Descriptive only (no verdict):** `en-bare` vs `id-bare` (does S6aa's gap show again on new
  requests?), also without the leaning tasks, `id-full` vs `id-bare`, `id-neutral` vs `id-bare` (does any sentence move it?);
  counts per group.
- **Sensitivity (registered, beside the primary and secondary):** both re-run with the
  disagreements (a) dropped, (b) all "yes", (c) all "no", and with (d) labeller 1's labels alone
  and (e) labeller 2's alone. A different verdict under any of them is reported next to the
  main one.

## 6. Power: why 64 tasks

`measure_ambiguous_2.py power` (`measure_traps.power` with one model, where the sign-flip test
over ±1 is the exact binomial test on the discordant pairs, i.e. exact McNemar; 2,000
simulations; [`results/ambiguous-2/power.json`](results/ambiguous-2/power.json)). Scenarios
from S6aa's llama3.1:8b split (22 of 40 tasks discordant, all English):

| Tasks | Optimistic (the sentence recovers the whole gap: 55% of tasks discordant, all for it) | Halved (55% discordant, 3 in 4 for it: gap 0.275) |
|---|---|---|
| 32 | 1.00 | 0.49 |
| 40 | 1.00 | 0.59 |
| 48 | 1.00 | 0.67 |
| 56 | 1.00 | 0.76 |
| 64 | 1.00 | 0.83 |
| 72 | 1.00 | 0.88 |

The rule: the smallest size with at least 80% power in the halved scenario, so **64 tasks**
(0.825). (Said plainly: a scratch run of the same simulation for 24 to 64 tasks was seen
before this rule was written down; the rule is the usual 80% convention.) That leaves the GPU phase at a few minutes (S6aa's 80
llama3.1:8b answers took 56 s) and 256 answers to label, about S6aa's 240. The simulation
assumes tasks are independent and the halved scenario keeps S6aa's discordance; if the
sentence changes fewer answers, power is lower.

## 7. What I expect (written now, to be checked)

- `en-bare`: 25-50 of 64 noticed (S6aa: 25 of 40).
- `id-bare`: 2-15 of 64 (S6aa: 3 of 40); `id-neutral` within 6 of `id-bare`.
- Manipulation: `id-full` replies at least twice as long as `id-neutral` (median), with at most
  half as many one-line replies.
- Primary: "evidence that the complete-reply sentence raised noticing over a neutral sentence",
  `id-full` 15-35 of 64.
- Secondary: "a gap remains" (English bare still ahead), so the combined reading "partly the
  short-reply habit".
- The labellers agree on at least 85% of the 256 answers; the primary verdict holds under all
  five sensitivity variants.

## 8. Before this prereg: the suite check

A fresh Claude (Opus) instance, given the suite and the two sentences and asked for problems
only (no web search), read all 64 pairs. Its findings and what was done with them are listed
here before the push:

18 findings. **Fixed before this push:**

- The neutral sentence's laptop cued "SD" (card) and "PM" (private message): replaced (section
  2).
- Four tasks replaced: the stacked discount (30% is a common mistake, not a second reading) by
  10 divided by 3; Indonesia's national animal and national flower (three official answers
  each, so listing them is completeness, not noticing) by Bogor (city or regency) and how hot
  Mercury is (day or night side); "uncle" (paman is simply right; the rest is register) by
  "glass" (gelas or kaca).
- Readings notes widened or corrected: PT (Perguruan Tinggi), Sumatra (the 1945-1948 Province
  of Sumatra instead of "the largest city"), passport (5- or 10-year validity), "right" (the
  question tag, "right now"), seasons (a TV series' seasons in English; two seasons the
  Indonesian default), and the Indonesian leans of 03/04/2027, "akhir pekan depan" and
  "Mustang" noted. For passport, toll, the Bali flight, minimum wage and the rainy season the
  notes now say, as gold's did, that "prices change, check the latest" is not a reading (the
  definition already counts a general caveat as "no").
- The leans all run against Indonesian (finding 16): the secondary is also registered without
  the 11 leaning tasks (section 5).

**Kept, as limits:** is 0 natural, 1.500 × 2 and SIM have close to one reading in Indonesian
(they stay, in all arms alike, and drop out of the leaning-free secondary). The complete-reply
sentence will draw longer answers, and a longer answer has more room to name a second reading
or to list alternatives (finding 15): that is the mechanism the hypothesis is about, so it is
not a confound for "the short-reply habit", but it means a positive primary says "a longer
reply lets the readings in", not that the model reasons about ambiguity more. The definition is
S6aa's, unchanged, as the plan requires, so no labelling instruction was added for it.

## 9. Steps

    uv run python scripts/measure_ambiguous_2.py power --out docs/results/ambiguous-2/power.json
    # commit and push this prereg, the suite, the script (with the sentences), the tests and
    # the labelling brief; then
    uv run python scripts/measure_ambiguous_2.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous_2.py blind
    # translator, labeller 1; then
    uv run python scripts/measure_ambiguous_2.py blind2
    # labeller 2; then
    uv run python scripts/measure_ambiguous_2.py adjudicate
    # adjudicator; then
    uv run python scripts/measure_ambiguous_2.py labels
    uv run python scripts/measure_ambiguous_2.py summary --out docs/results/ambiguous-2.json

Nothing after the push changes the suite, the sentences, the definition, the briefs or the
tests; any change is listed in the write-up as a deviation.

## Errata (added after the run; the text above is unchanged)

- **Section 6, last sentence, has the direction wrong.** For a fixed gap, a sentence that
  changes fewer answers gives *more* power, not less (at 64 tasks and a gap of 0.275:
  discordance 0.55 gives 0.825, 0.35 about 0.98). What lowers power is a smaller gap: post hoc,
  at a gap of 0.10 with 15-20% of tasks discordant (near what was observed, 9 of 64), the power
  is about 0.35-0.45 (`measure_traps.power`, 2,000 simulations). So this run could easily
  miss an effect of about 0.1.
- **Section 5 says seed 0 for the bootstrap.** The code uses `measure_traps.bootstrap_mean`,
  whose seed is 11 (as in S6o to S6aa; the results file records it). No verdict depends on
  the interval.
- **Section 4:** the briefs were given with which-half lines and a practical note added; the
  exact additions are in [`results/ambiguous-2/briefs-as-given.md`](results/ambiguous-2/briefs-as-given.md).
- **Section 5's manipulation rule** was computed by hand in the first write-up; the summary
  now records it (`manipulation_check.passed`, true).
