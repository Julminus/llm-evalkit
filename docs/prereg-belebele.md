# Is Indonesian answered worse than English when people did the translating? Written before the run (2026-12-21)

Committed and pushed before any model answered a question of the sample, with the script, its
tests and the power table, so none of them can follow the answers. (A smoke test on 23 questions
kept out of the sample came first: section 5.)

**Where the question comes from.** Five models answered this repository's Indonesian traps wrong
more often than the same English ones: llama3.1:8b (S6x, [`prereg-traps-3.md`](prereg-traps-3.md))
and aya-expanse:8b, mistral:7b, granite3.3:8b and phi4-mini:3.8b (S6af,
[`prereg-traps-3-models.md`](prereg-traps-3-models.md)). Claude wrote those 120 traps and
translated them, and no native speaker has read them (that check, S6ag, is registered and
waiting). So a gap there can be the models' or the Indonesian text's. S6ap asks the same five
models for the same comparison on text whose Indonesian **people** wrote.

**Question:** on Belebele, a public multiple-choice reading test translated by people, does each of
the five models answer the Indonesian version of a question wrong more often than the English one?

## 1. The benchmark

Belebele (Bandarkar et al., ACL 2024, [paper](https://aclanthology.org/2024.acl-long.44/),
[dataset](https://huggingface.co/datasets/facebook/belebele)): 900 questions on 488 short passages,
four choices each, one right, the same questions in 122 language variants. What was checked before
relying on it (2026-12-21):

- **Translated by people.** The paper, section 3.3: Belebele "was created end-to-end without the
  use of machine translation technology, relying solely on experts fluent in English and the target
  language", and "All translations were proofread and edited by an additional annotator". The
  passages come from FLORES-200, translated "by native speakers with high English fluency and
  translation experience" (section 2.4). These sentences are about all the languages; the paper
  says nothing about the Indonesian translators in particular.
- **Licence:** CC BY-SA 4.0 (dataset card, and the authors' repository).
- **The two files pair up:** 900 questions in each, the same keys (`link`, `question_number`) and
  the same right answer for all 900. The rows are in different orders, so they are paired by key.
- **Known limits**, the paper's own: some errors in the FLORES passages were found and left in
  place, and "translationese" "may cause accuracy on non-English languages to not be directly
  comparable to" English. The questions were written in English first, for every language.

XCOPA, the fallback, was not needed. (Its Indonesian test set is 500 items with two choices, so
guessing is right half the time and there is less to see.)

**The dataset is not in this repository.** The script reads the two files of one pinned revision
(`c8e56b6fb6e58e7000e648ffb8828375ac7c059b`) and refuses any others: `eng_Latn.jsonl` SHA-256
`15af884c…64a31`, `ind_Latn.jsonl` `14b16460…8ab641` (in full in the script). What is committed: a
question's number (`q001` to `q900`, its row in the English file), a passage number, the models'
raw replies, and each reply's letter and whether it is right. Replies quote short pieces of the
passages (CC BY-SA 4.0, credited in the results).

**Sample: 877 questions on 476 passages.** All 900 but the 23 questions of 12 passages, kept for
the smoke test: the two passages with a question that lists the same choice twice, and ten drawn
with the house seed (11).

## 2. The models

The five of S6x and S6af, by the digests used there, all Q4_K_M: llama3.1:8b, aya-expanse:8b,
mistral:7b, granite3.3:8b, phi4-mini:3.8b, answered in that order. They are in this run *because*
they showed a gap on the traps, so they are not a sample of models in general. Of the
four in S6af, aya-expanse:8b is the only one whose maker lists Indonesian; S6x says nothing about
that for llama3.1:8b.

## 3. The prompt, and which Indonesian words are ours: none

Two frames, both written by the dataset's authors, the same one put around the English and the
Indonesian version of an item (spaces at the ends of the item's texts, and the authors' stray
spaces before line breaks in the second frame, are left out in both languages):

- **`instruction` (primary):** the authors' zero-shot prompt (`sample_zero_shot_instructions.md`
  in github.com/facebookresearch/belebele at `918890b`): "Given the following passage, query, and
  answer choices, output the letter corresponding to the correct answer.", then the passage, the
  question and the choices as (A) to (D) under the headings Passage, Query, Choices, Answer.
- **`minimal` (secondary):** the template the authors use for five-shot prompts, here with no
  examples: `P:`, `Q:`, `A:` to `D:`, `Answer:`. Its only word is "Answer".

So no Indonesian word in any prompt was written by Claude, or by us: all of it is Belebele's. The
price is that the Indonesian arm is Indonesian text inside an English frame, which could make it
harder (or easier) than an all-Indonesian prompt; the minimal frame is there because it has almost
no English to mix in. The scoring rule (section 5) does contain a few Indonesian words, chosen by
Claude ("jawaban", "adalah", "ialah", "yaitu", "opsi", "pilihan", "pernyataan").

## 4. Method, fixed now

1. **Answers:** the settings of S6x and S6af: temperature 0, seed 0, at most 1,024 tokens, one
   request at a time, no response cache, no system prompt, a fresh load per model and frame, the
   English and the Indonesian version of a question next to each other. Ollama 0.40.18 on a private
   server (127.0.0.1:11436, `LLAMA_ARG_CACHE_RAM=0`, `OLLAMA_MAX_LOADED_MODELS=1`). All five models
   on the primary frame first, then all five on the minimal one: 10 loads, 17,540 answers.
2. **Before the first load** the script refuses to start unless the dataset files, the five
   digests, the Ollama version and the server's log are the registered ones and HEAD is on the
   local `origin/main` with no tracked file changed. **Before each load:** commit charge at most
   24 GB, RAM in use under 18 GB, at most 5,000 MiB of GPU memory used by other programs, and not
   between 04:00 and noon. **After each load:** exactly one "prompt cache is disabled" line in the
   server log, at most 9 failed requests (0.5%), no action by the RAM watchdog. A load is valid
   only when it ran to its end and passed all of these. The run record (`answers-run.json`) keeps
   the commit each start ran from, so a script changed after the registration would show.
3. **Stops.** A valid load is never repeated. After a stop, for whatever reason, the run goes on
   with the frames and models that have no valid load; the answers of a load that did not end valid
   are kept and never scored. A frame and model with three started loads and no
   valid one (a stop by hand counts too) has **no result**: it counts as p = 1 in Holm's correction. Nothing is scored before
   every frame and model has a valid load or no result.
4. **Scoring:** the reply's letter (section 5) against Belebele's key. **A reply with no readable
   letter is wrong.** A failed request drops the question for that model. No model judges anything.
5. **Primary test, per model (five):** d = right in English (0/1) minus right in Indonesian (0/1),
   per question. 401 passages have two questions, and those are not independent, so d is added up
   per passage and tested with the exact two-sided sign-flip (paired permutation) test over
   passages (`measure_traps.sign_flip_p`; with one question per passage it is the exact McNemar
   test). **Holm's correction over the five at 0.05.** 95% interval for the gap (mean d per
   question): percentile bootstrap over passages, 10,000 resamples, seed 11
   (`evalkit.stats.bootstrap_ci`). The plain McNemar p over questions is printed beside it and
   decides nothing.
6. **What each result is called.** 5 points of accuracy is taken as the smallest gap worth caring
   about: under half of the smallest trap gap (aya-expanse:8b's 11.7 points), and about the
   smallest this sample finds more often than not (section 6).

   | Holm | interval | called |
   |---|---|---|
   | rejects, English ahead | upper end at 5 points or more | **gap** |
   | rejects, English ahead | wholly under 5 points | **gap, but under 5 points** |
   | rejects, Indonesian ahead | any | **reversed** |
   | does not reject | upper end under 5 points | **no gap of 5 points or more with English ahead** |
   | does not reject | upper end at 5 points or more | **not shown either way** |

   A model in one of the last two rows whose English accuracy is under 40% (guessing gives 25%)
   gets a **floor note**: it reads too badly for a gap to show, so the row is no evidence against
   one.
   Because of Holm's correction, "not shown either way" can go with an interval that leaves out 0;
   the interval is not corrected.
7. **The answer to the question:** "shown in k of 5 models" (named; the first two rows count) if k
   is 1 or more; "no gap of 5 points or more with English ahead in any of the 5 models" if all five
   have a result, are in row 4 or 3 and have no floor note; otherwise "not shown: no model shows a
   gap, and not every model rules one out". A model with no result is named beside any of these.
8. **Registered secondary, deciding nothing:** the same five tests and readings on the minimal
   frame (Holm over its own five), and for each model whether its row in the table is the same in
   both frames. If a model's differ, the README says so wherever it gives the primary one.
9. **Sensitivity:** both frames again without the questions where either reply has no readable
   letter. If that moves a model to another row, that is said wherever its result is given.
10. **Beside it, descriptive:** unreadable replies per model and language, how often each letter
    was given, and the same models' trap gaps from S6x and S6af. No test compares the two: they
    are other questions, another skill and another prompt.

## 5. Reading the letter

The rule (`read_letter`, with its cases in `tests/test_belebele.py`) is the same for both
languages. Markdown, quotation marks and apostrophes are dropped; so are the choices where a reply lists
three or more of them again on neighbouring lines, and "not B" / "bukan B". Then, in order:

1. the reply starts with a letter used as a label ("(B) …", "B: …"), or with a letter and that
   choice's own text;
2. the first letter it calls the answer ("the answer is (B)", "jawabannya B"); without one, the
   first it calls the option, choice or statement ("pilihan yang tidak disebut adalah (B)");
   without one, the first it calls correct ("(B) is correct", "B benar");
3. the first letter it states at all ("is (B)", "adalah B", ": B");
4. the only letter it names ("(B)", "option B", "pernyataan B");
5. the reply is word for word one choice's text.

"Jawaban lain" / "the other answers" is not an answer, and the first of several letters ("B, C dan
D") is not one either. A leading "A:" that is not followed by choice A's own text gives way to 2,
because models also write "A:" for "Answer:". Anything else is unreadable. Known limits, the same in
both languages: a later correction ("wait, it is C") is not followed, and a walk through the choices
with remarks between them is read by its first line.

**The smoke test.** The five models answered the 23 kept-out questions in both languages and
frames (2026-12-21, 22:21 to 22:24 by the PC clock, 460 replies), and the rule was written while
reading those replies, then twice more after the review below. Claude saw the replies and the letters
read from them, not scores, but could see that most answers were the same in both languages. In the
primary frame every reply was readable, and neither Claude nor the reviewer found one misread. In
the minimal frame four were unreadable, all Indonesian: two of llama3.1:8b's give no letter, and on
one of the two flawed questions (the right choice is listed twice) aya-expanse:8b and
granite3.3:8b list the choices again without settling on one.

**A blind check of the rule.** After scoring, a fresh Claude (Opus) agent reads up to 60 replies per
frame and language (`check`): of the replies that are more than a letter or a letter with its own
choice's text, up to 30 unreadable ones first, the rest drawn with the seed. It sees the reply and
the choices, not the rule's letter, the key, the model or the result, and writes down the letter
the reply gives, or none; `reader` refuses a sheet that is not complete. If it agrees with the rule
on under 95% of a frame's replies in either language, the README says the reading rule is
unreliable wherever it gives that frame's result. The registered numbers keep the rule's letters
either way.

## 6. Power, computed now

`measure_belebele.py power` ([`power.json`](results/belebele/power.json)): 1,000 simulated runs a
row, with the sample's own passages; a question's two languages disagree with probability
`discordant`; the second question on a passage repeats the first one's outcome one time in five (a
guess). The share of runs that reject with English ahead, at Holm's strictest step (0.05/5) and its
last (0.05), and the share whose interval ends under 5 points (normal approximation):

| discordant | true gap | rejects at 0.05/5 | at 0.05 | upper end under 5 points |
|---|---|---|---|---|
| 0.15 | 0 | 0.01 | 0.03 | 0.94 |
| 0.15 | 0.03 | 0.33 | 0.54 | 0.29 |
| 0.15 | 0.05 | 0.80 | 0.92 | 0.03 |
| 0.15 | 0.08 | 1.00 | 1.00 | 0 |
| 0.25 | 0 | 0.01 | 0.02 | 0.77 |
| 0.25 | 0.03 | 0.16 | 0.36 | 0.20 |
| 0.25 | 0.05 | 0.53 | 0.76 | 0.03 |
| 0.25 | 0.08 | 0.95 | 0.99 | 0 |
| 0.35 | 0 | 0.01 | 0.03 | 0.62 |
| 0.35 | 0.03 | 0.11 | 0.28 | 0.14 |
| 0.35 | 0.05 | 0.39 | 0.63 | 0.02 |
| 0.35 | 0.08 | 0.87 | 0.95 | 0 |

(At a true gap of 12 points every row is at 0.997 or more; those rows are in the file.) So at the
strictest step a gap of 8 points would be found 87% to 100% of the time, one of 5 points 39% to
80%, and one of 3 points usually missed. The sample is all of Belebele but the smoke questions; it
cannot be made larger.

## 7. Expectation, written now

Guesses, so they can be wrong (right in English / Indonesian, primary frame): llama3.1:8b 86% / 75%,
aya-expanse:8b 84% / 80%, mistral:7b 80% / 60%, granite3.3:8b 84% / 68%, phi4-mini:3.8b 80% / 62%.
Shown in 4 of 5, all but aya-expanse:8b, which I expect to be "not shown either way". Reasons: in
the paper's own zero-shot runs, Llama-2-chat 70B had 78.8 in English and 61.3 in Indonesian. The
same row in both frames for at least 4 of 5. Unreadable replies under 2% in the primary frame,
more in Indonesian than in English.

## 8. How I'll read it, and what it can't show

- **A gap in a model** means it reads people's Indonesian worse than the English it was
  translated from, on this benchmark. The trap gap then has company: at least part of this model's
  trouble with Indonesian does not depend on Claude's writing. It does **not** show that Claude's
  trap translations are good, or what share of the trap gap is the text's.
- **No gap in a model** means its reading holds up in Indonesian here. It does **not** show that
  the trap translations are bad: the traps ask for arithmetic and for not falling for something,
  which can fail in Indonesian while reading does not.
- So neither outcome replaces a native speaker's check of the traps (S6ag).
- **Contamination.** Belebele has been public since 2023 and the FLORES passages for longer, both
  under open licences; any of these models may have been trained on them, and perhaps on the English more
  than on the Indonesian (the English passages are Wikinews, Wikijunior and Wikivoyage text). That
  could raise either score and widen or narrow the gap, and nothing here can detect it.
- **Translation is part of it.** Every question was written in English and then translated, so the
  gap includes whatever people's translation loses. The other direction is not tested.
- Five small models at 4-bit, picked for having shown a trap gap; one run at temperature 0;
  zero-shot; English frame. Not a statement about Indonesian in language models at large.

## 9. Review before this commit

A fresh Claude (Opus) reviewer read this file, the script and the tests (no model run). It found the
statistics, the power table, the quotes and the data claims right, and 4 high, 4 medium and several
low problems, all fixed above and in the script before this commit: the reading rule took the first
line of a repeated list of choices for an answer (twice in the smoke replies, both Indonesian), and
lost an answer A when the other choices were explained after it; it missed common wordings ("B
because", "jawabannya B"); the rule for a load that fails again was not in the script; a run with
models missing could be summarised, with "any of the 0 models"; the blind check skipped the replies
hardest to read; and too little of the deciding logic was pinned by tests. Its second look found the
rewritten reading rule worse in one way (a remark after the answer, "Jawaban C salah", replaced it,
more easily in Indonesian), so the rule was made simpler: the first answer stated counts.

## 10. Commands, in order

    # the two files of the pinned revision, into an empty folder outside the repository
    curl -L https://huggingface.co/datasets/facebook/belebele/resolve/c8e56b6fb6e58e7000e648ffb8828375ac7c059b/data/eng_Latn.jsonl -o <folder>/eng_Latn.jsonl
    curl -L https://huggingface.co/datasets/facebook/belebele/resolve/c8e56b6fb6e58e7000e648ffb8828375ac7c059b/data/ind_Latn.jsonl -o <folder>/ind_Latn.jsonl
    uv run python scripts/measure_belebele.py answer --data <folder> --host http://127.0.0.1:11436 --log <server log>
    uv run python scripts/measure_belebele.py score --data <folder>
    uv run python scripts/measure_belebele.py check --data <folder> --out <scratch folder>   # packet for the blind reader
    uv run python scripts/measure_belebele.py reader --out <scratch folder>                  # its letters.json, joined
    uv run python scripts/measure_belebele.py summary --out docs/results/belebele.json       # needs neither the data nor a model

## After the run (appended; the text above is unchanged)

- **The run went as registered**, in one start: this file was committed as `f778e89` (2026-12-21
  22:58:18 by the PC's clock, within 15 s of GitHub's that night), its CI run 50840227448 was green on all
  five jobs, and the answer step started at 23:30:09 and ended at 01:00:29. Ten loads, all valid at
  the first try, no failed request, commit 17.9 to 20.5 GB before each load, peak 14.74 GB RAM and
  28.87 GB commit; the watchdog did not act. The answers were committed unedited in `805f086`,
  before they were scored.
- **The blind check missed its bar** (Indonesian 55 of 60 in the primary frame; 39 and 31 of 60 in
  the minimal one), so the results are reported with the reading rule called unreliable, as
  section 5 says. The sample takes unreadable replies first (17 of the primary frame's 120, 57 of the
  minimal frame's) and leaves out replies that are only a letter or a letter with its own choice's
  text, so these are not the rule's rates over all replies; 55 of the 56 disagreements are replies
  the rule could not read. The bar and the verdict stay as registered.
- **Added after the results, labelled post hoc:** the tests with every unreadable reply counted
  against the gap; the count of replies that are only a letter; the split of the blind check into
  unreadable and misread replies; and a second reviewer's list of misread replies (the last two are
  not in the script or `belebele.json`). No registered method, rule or
  reading changed.
