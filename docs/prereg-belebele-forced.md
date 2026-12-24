# Belebele again, with the answer forced to be a letter, and seven more models. Written before the run (2026-12-22)

Committed and pushed before any model answered a question of the sample this way, with the script,
its tests and the power table. (A smoke test on S6ap's 23 kept-out questions came first: section 7.)

**Where the question comes from.** S6ap ([`prereg-belebele.md`](prereg-belebele.md),
[results](results/belebele/README.md)) asked five models 877 Belebele questions in English and in
Indonesian translated by people. All five were worse in Indonesian, by 6.4 to 30.9 points. It has two
weaknesses it states itself:

1. the rule that read the chosen letter out of a free-text reply **failed its registered check**, so
   S6ap's results stand with the words "the reading rule counts as unreliable";
2. the five models were picked **because** they already did worse on this repository's Indonesian traps.

S6aq (this one) asks the same questions with the answer **forced by the server** to be exactly one of
the four letters, so no rule reads anything, and adds the seven other chat models on this PC.

**Two questions:**

- **A.** With the answer forced, do S6ap's five models still answer the Indonesian version of a
  question wrong more often than the English one?
- **B.** Do models that were *not* picked for a gap do so too?

**What this is not.** These are S6ap's questions, on which the five models' results are known. For
them this is a **robustness check**, not a second independent test. For the seven it is a first test
on Belebele. Whether a model was trained on Belebele, and what translation by people loses, stays as
untested as in S6ap.

## 1. What is the same as in S6ap

The two dataset files (checked by SHA-256), the pairing, the 877 questions on 476 passages, the
primary prompt word for word (the dataset authors' instruction, the same English frame around both
languages, so no Indonesian word is ours), temperature 0, seed 0, no system prompt from us (the
models' own templates put theirs in), one request at a time, no response cache, a fresh load per model,
Ollama 0.40.18 on a private server with its prompt cache off, the test, the interval, the 5-point
margin, the 40% floor and the names of the readings. The code is S6ap's, called from
`scripts/measure_belebele_forced.py`; the helpers it shares got parameters whose defaults are S6ap's
values, and S6ap's tests still rebuild its published numbers.

## 2. What is different: the forced answer

Every request carries Ollama's `format` with the JSON schema `{"type": "string", "enum": ["A", "B",
"C", "D"]}`. The server turns it into a grammar and masks every token that does not fit, so the only
complete replies are `"A"`, `"B"`, `"C"` and `"D"`, with the quotation marks. The prompt does not
mention the format.

What that changes, thought through before the run:

- **No room to work the answer out, or to explain it.** In S6ap most replies began with the answer,
  but nothing stopped a model from thinking first. Here the first or second token is the answer. If
  a model gains more from writing first in one language than in the other, forcing changes its gap. S6ap's free
  replies are the comparison, for the five (section 5.3). **For the seven new models there is no
  free run, so a gap in them is a gap with a forced answer**, nothing more general.
- **Both languages now answer in the same form.** In S6ap llama3.1:8b answered 799 of its 877 Indonesian
  questions with a bare letter and most English ones with a sentence. That difference is gone.
- **An unlikely form.** A model that would have begun "The answer is" is made to begin with `"`.
  Which letter follows then comes from tokens the model gave little probability. This can cost
  accuracy in either language.
- **Letter and order bias.** A model that is unsure falls back on a favourite letter, and it
  may be unsure more often in Indonesian. The gap that follows is a real loss of accuracy, but its size then depends on
  where the right choices happen to stand. So all questions are asked a second time with every choice moved two
  places (A to C, B to D, C to A, D to B), in both languages (section 5.2). No choice in either file refers to
  another one's place ("all of the above"; checked by a word search, 2026-12-22).
- **The schema's own language: none.** The enum is four letters. An object like `{"answer": "A"}`
  would have put an English word into the reply, so it isn't used.
- **Tokens.** In seven of the models (llama3.1, phi4-mini, llama3.2, the three qwen2.5 and sailor2) the
  quotation mark and the letter exist as one token, for all four letters; in the other five
  (aya-expanse, mistral, granite3.3, the two gemma3) for none. So no letter has a token the others lack (read from the
  models' vocabularies, 2026-12-22), and it is the same in both languages. The first kind may choose the letter with its first
  token, the second kind after the quotation mark: a reason not to compare models with each other here.
- **Can a reply still be invalid?** By the grammar only if it is cut off, or if the server ignores the format. The
  rule: a reply that is not one of the four JSON strings (`letter_of`; white space around it allowed) is
  **wrong**, is counted in the results, and is never read any other way. **More than 9 in one load (0.5%)** means the format is not being enforced, and the
  load is not valid. None of S6ap's 17,540 free replies is a letter in quotation marks, so a load full of them also
  shows that the format was applied.

## 3. The models

The rule, written before any was asked: every model in this PC's Ollama folder, no downloads,
except: no chat ability (bge-m3, an embedding model); a second tag of weights already in (qwen2.5:7b-8k
and :14b-8k); and, for 12B and larger, one that does not fit: not wholly on the GPU, or over 33 GB of
commit in the smoke test. gemma3:12b (31.1 GB) and qwen2.5:14b (30.8 GB) fit, so both are in. No
base model without chat tuning is installed. Fixed by digest in the script, all Q4_K_M, in this order:

- **S6ap's five:** llama3.1:8b, aya-expanse:8b, mistral:7b, granite3.3:8b, phi4-mini:3.8b.
- **The seven new ones:** llama3.2:3b, qwen2.5:3b, gemma3:4b, qwen2.5:7b, sailor2:8b, gemma3:12b,
  qwen2.5:14b.

**The seven are not a sample of anything either.** They are here because earlier studies in this
repository needed them, and most have an English/Indonesian history in it: on Claude's traps,
qwen2.5:7b and gemma3:12b gave "no evidence of a gap at this size" (30 and 40 traps; S6o, S6p) and gemma3:4b, llama3.2:3b and qwen2.5:3b none that survived
Holm's correction under the deciding rule (S6s; the last two were 20 points lower in Indonesian, and qwen2.5:3b's survived under the strict
rule); sailor2:8b showed one at flagging ambiguous requests (S6al); qwen2.5:14b, the judge elsewhere, was never
compared. None was picked for a gap; that is the difference that matters for question B. Three
are one family (qwen2.5) and sailor2:8b was built from it, two are gemma3, and llama3.2 is llama3.1's relative, so they are
not seven independent looks. Sailor2's makers trained it further on Southeast-Asian languages, Indonesian among them.

## 4. The run

1. All twelve models with the choices in the original order first, then all twelve with them moved: 24
   loads, 42,096 answers.
2. **Before the first load:** the dataset files, the twelve digests, the Ollama version and the server's log are the
   registered ones, HEAD is on a pushed branch, no tracked file is changed. **Before each load:** commit
   at most 24 GB, RAM under 18 GB, at most 5,000 MiB of GPU memory used by others. **Valid after it:** exactly one
   "prompt cache is disabled" line in the log, at most 9 failed requests, at most 9 invalid replies, no
   action by the RAM watchdog.
3. A valid load is never repeated. One that did not end valid is kept, never scored, and tried again, up to three
   starts. The answer step stops at any problem and is started again, by a loop or by hand, under the same rules.
   **No load starts at or after 04:45 on 2026-12-22 (PC clock), then or later;** one already running
   then may finish and counts. A model and order with no valid load after that has **no result**: p = 1 in Holm's
   correction, named as "no result".
4. Nothing is scored before every load is valid or given up, or 04:45 has passed and nothing is running (the script
   checks). The raw answers are committed before they are scored.
5. A failed request drops that question for that model and order, as in S6ap; an invalid reply does not, it is wrong.

## 5. The tests

### 5.1 Primary

Original order, per model: d = right in English minus right in Indonesian per question, added up per
passage (401 passages have two questions), exact two-sided sign-flip test over passages. **Holm's
correction over all twelve at 0.05.** With one question per passage this is the exact McNemar test;
the plain McNemar test over questions, which treats two questions on a passage as independent, is
printed beside it with its own Holm correction and decides nothing (if it would change a rejection, the results
page says so). 95% interval: bootstrap over passages, 10,000 resamples, seed 11, not corrected for the number of models.

| Holm | interval | called |
|---|---|---|
| rejects, English ahead | upper end at 5 points or more | **gap** |
| rejects, English ahead | wholly under 5 points | **gap, but under 5 points** |
| rejects, Indonesian ahead | any | **reversed** |
| does not reject | upper end under 5 points | **no gap of 5 points or more with English ahead** |
| does not reject | upper end at 5 points or more | **not shown either way** |

As in S6ap, a model in one of the last two rows with English accuracy under 40% gets a floor note.
The first two rows count as "shown".

**Question A, the words:**

- 5 of 5 shown: "S6ap's gap stands with no reading rule involved, in all five models: (named)".
- 1 to 4: "S6ap's gap stands with no reading rule involved in k of 5 models (named); not shown with the
  answer forced in: (named, each with its row's name)".
- 0: "not shown: with the answer forced, no model with a result shows S6ap's gap: (named, each with its row's
  name)", and the README says that S6ap's result **for those models** may depend on how the answer was given or read.
- None of the five has a result: "not answered".

**Question B, the words:**

- 1 to 7 shown: "shown in k of 7 models that were not picked for a gap (named)".
- 0, every model has a result in row 4 or 3 and no floor note: "no gap of 5 points or more with English ahead in any of the
  seven new models".
- 0 otherwise: "not shown in the seven new models, and not ruled out in every one of them".

In both, a model whose row is "gap, but under 5 points" is named with "(under 5 points)". If none of the seven has
a result, B is "not answered" too. Models without a result are named after any of these ("no result: ..."). The script writes these sentences
(`answer_a`, `answer_b`). k is never turned into a rate for language models at large.

### 5.2 Secondary: the choices moved two places

The same tests, names and Holm correction over its own twelve. It decides nothing, but if a
model's row differs between the two orders, **"depends on the order of the choices"** stands wherever its
primary result is given. If the second order has no result for a model, "dependence on the order was not checked" stands there
instead. Descriptive: how often each letter was given, and how often a
model picked the same choice (not letter) in both orders, per language.

### 5.3 Did the forcing make the gap? (the five, descriptive)

Against S6ap's free replies to the same prompts, over the questions where S6ap's rule read a letter in both
languages: right in each language, free and forced; how often the letter is the same; and the change of the gap (forced
minus free) with a 95% bootstrap interval over passages, no correction:

- wholly above 0: "forcing the answer made the gap larger"; part of the forced gap may then be the
  forcing's, and the README gives S6ap's size beside it;
- wholly below 0: "forcing the answer made the gap smaller";
- otherwise: "no change in the gap's size shown", which is not "the same size".

This also uses S6ap's reading rule, on the replies it could read (where S6ap's blind reader agreed on 103 of 103
that needed reading in this prompt, and a second reviewer found 7 misread of 8,770).

## 6. Power, computed now

`power` ([`power.json`](results/belebele-forced/power.json)), S6ap's simulation at Holm's strictest
step for twelve: the share of 1,000 runs that reject with English ahead, for a share `discordant` of
questions right in one language only.

| discordant | true gap | rejects at 0.05/12 | at 0.05 | upper end under 5 points |
|---|---|---|---|---|
| 0.15 | 0 | 0.00 | 0.03 | 0.94 |
| 0.15 | 0.03 | 0.23 | 0.54 | 0.29 |
| 0.15 | 0.05 | 0.71 | 0.92 | 0.03 |
| 0.15 | 0.08 | 1.00 | 1.00 | 0 |
| 0.25 | 0 | 0.00 | 0.02 | 0.77 |
| 0.25 | 0.03 | 0.10 | 0.36 | 0.20 |
| 0.25 | 0.05 | 0.42 | 0.76 | 0.03 |
| 0.25 | 0.08 | 0.92 | 0.99 | 0 |
| 0.35 | 0 | 0.00 | 0.03 | 0.62 |
| 0.35 | 0.03 | 0.07 | 0.28 | 0.14 |
| 0.35 | 0.05 | 0.29 | 0.63 | 0.02 |
| 0.35 | 0.08 | 0.80 | 0.95 | 0.00 |

So an 8-point gap is found 80% to 100% of the time at the strictest step, a 5-point one 29% to 71%,
a 3-point one usually missed. A model that reads both languages well can have a real gap of 3 points and end as
"not shown either way".

## 7. What was seen before this was written

- S6ap's results for the five models, in full.
- A smoke test on S6ap's 23 kept-out questions, all twelve models, both orders, and a first look at
  the format with two made-up prompts (2026-12-22, 02:09 to 02:17 by the PC clock); before it, the same questions
  once in the original order to see tokens and memory (552 replies). All 1,104 smoke replies, and those 552, were one of
  the four JSON strings. Claude looked at the replies' form, tokens, memory, time and how often each letter came, not at
  which were right. One thing stood out: llama3.2:3b gave B to 16 of 23 Indonesian questions in both
  orders.
- No model has answered a question of the sample with a forced answer, and the seven have not answered any Belebele
  question outside the smoke test in this repository.

## 8. Expectation, written now

Guesses (right in English / Indonesian, forced, original order): llama3.1:8b 88% / 68%, aya-expanse:8b 89% / 83%, mistral:7b
85% / 70%, granite3.3:8b 88% / 73%, phi4-mini:3.8b 86% / 72%; llama3.2:3b 78% / 50%, qwen2.5:3b 82% / 70%,
gemma3:4b 84% / 77%, qwen2.5:7b 89% / 80%, sailor2:8b 88% / 85%, gemma3:12b 93% / 89%, qwen2.5:14b 93% / 87%.
A: 5 of 5. B: 5 of 7, all but sailor2:8b and gemma3:12b. The same row in both orders for at least 10 of 12.
llama3.1:8b's gap smaller than in S6ap, no change shown in most of the others.

## 9. How I'll read it, and what it can't show

- If A stands, S6ap's failed check of its reading rule is no longer a reason to doubt **that** there is a gap in
  those models. The check stays failed, S6ap's text stays, and its sizes remain what its rule read.
- If B is shown in some models, the Belebele gap is not only found in models picked for a trap gap. It
  does not say how common it is.
- **Still untested, as in S6ap:** contamination (Belebele has been public since 2023; a model may have seen the
  English more), translation loss (every question was written in English first), Indonesian text inside an English
  frame, one run at temperature 0, 4-bit models of 3B to 14B.
- Nothing here is about Claude's trap translations. A native speaker's check of those (S6ag) is still needed.

## 10. Order, and the checks before this commit

This is committed on a branch (`s6aq-forced`) because a release was being cut from `main` at the same time. The
repository's CI runs only on `main` and pull requests, so there is **no CI run on this commit**; the full
suite ran locally instead (`scripts/verify_staged.sh`) on a clean export of the committed code. In that run 2,050 tests
passed, 6 were skipped and 7 failed: Windows could not start a new process (0xC0000142) in at least the five that show the
error. The three test files they are in passed whole when run again on a second export of the same files. Only this
paragraph changed after that. The push time is GitHub's own record of the push. The commit is later merged into `main` unchanged, by hash.

A fresh Claude (Opus) reviewer read this file, the script and the tests (no model run), checked the numbers
quoted here against the files, and tried 18 deliberate faults in the script. It found no scoring error, 2 high, 5 medium and 5 low
problems, fixed above and in the script before this commit: the rule for a load still running at 04:45 was unclear, and
scoring was possible beside it; the words for question A did not fit models without a result; a missing second
order had no words; the stated words were not written by the script; and 11 of its 18 faults passed the tests, which now
catch the ones that matter to a result. Its second look, at the fixes, found 2 medium problems, fixed too: a gap under 5
points was not marked in every answer, and one fault in the order note still passed the tests.

## 11. Commands, in order

    uv run python scripts/measure_belebele_forced.py power --data <folder> --out docs/results/belebele-forced/power.json
    uv run python scripts/measure_belebele_forced.py answer --data <folder> --log <server log>
    uv run python scripts/measure_belebele_forced.py score --data <folder>
    uv run python scripts/measure_belebele_forced.py summary --out docs/results/belebele-forced.json   # needs neither the data nor a model

`<folder>` holds the two files of [S6ap's section 10](prereg-belebele.md#10-commands-in-order).

## After the run (appended; the text above is unchanged)

- **The run, by the PC's clock:** one start, at 02:46:47 on 2026-12-22, 6 s after GitHub logged the
  push of `27c06cd` (19:46:41 UTC; the script refuses to start unless HEAD is on a remote branch). 23 loads
  were valid at the first try, with 0 failed requests and 0 invalid replies each, 55 minutes of answering;
  commit 20.0 to 20.4 GB before each load, peak 14.29 GB RAM and 30.76 GB commit; the RAM watchdog did not act.
- **One load has no result:** qwen2.5:14b with the choices moved, the last of the 24. It started at
  03:43:50, and the PC was switched off during it, before its replies were saved. Under section 4.3 no
  load could start after 04:45, so it was never tried again: as registered, "no result", p = 1 in the
  secondary's Holm correction, and "dependence on the order was not checked" where its primary result is
  given. It was not run on a later day or another PC: this repository compares models only within one run
  on one build. Its record in `answers-run.json` is kept as the script wrote it (`"valid": false`).
- **Committed and scored later, on another PC** (2026-12-25): the answers unedited in `198b5a5`, then
  `score` and `summary` as in section 11, with no model loaded. The scoring check of section 4.4 passed
  because 04:45 on 2026-12-22 had passed and no run held the GPU lock.
- **Added after the results:** four tests that rebuild the published scores and summary from the
  committed replies; no registered method, rule, reading or line of the script changed. The results
  page's note on llama3.2:3b's B answers, and its comparison of the guesses in section 8, are descriptive.
