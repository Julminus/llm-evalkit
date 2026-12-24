# S6aq: Belebele again, with the answer forced to be a letter, and seven more models

Run 2026-12-22 by the PC's clock. Pre-registered in
[`docs/prereg-belebele-forced.md`](../../prereg-belebele-forced.md) (commit `27c06cd`; the answer step
would not start until it was on a remote branch, and began 6 s after GitHub's record of the push, too
close to call from timestamps alone; no CI run on it, as the prereg's section 10 says). Script:
[`scripts/measure_belebele_forced.py`](../../../scripts/measure_belebele_forced.py). Numbers:
[`../belebele-forced.json`](../belebele-forced.json).

**Questions.** S6ap ([results](../belebele/README.md)) found its five models worse in Indonesian on
Belebele, but the rule that read the letter out of their free replies failed its check, and the five
were picked because they already had a gap on this repository's traps. Here the server forces every
reply to be exactly one of `"A"`, `"B"`, `"C"`, `"D"` (Ollama's `format`, a JSON schema enum), so no
rule reads anything. **A:** do S6ap's five still answer the Indonesian version wrong more often?
**B:** do seven models that were not picked for a gap do so too?

**Answers, as registered (the script's words):**

- **A: "S6ap's gap stands with no reading rule involved, in all five models: llama3.1:8b,
  aya-expanse:8b, mistral:7b, granite3.3:8b, phi4-mini:3.8b".**
- **B: "shown in 7 of 7 models that were not picked for a gap: llama3.2:3b, qwen2.5:3b, gemma3:4b,
  qwen2.5:7b, sailor2:8b, gemma3:12b, qwen2.5:14b".**

For the five this is a robustness check on questions whose results were known, not a second
independent test. For the seven it is a first test on Belebele, with the answer forced; there is no
free run of them to compare.

## Primary: the choices in their original order

877 questions on 476 passages, the same prompt in both languages (the dataset authors' English
instruction). Exact sign-flip test over passages, Holm's correction over all twelve models.

| Right of 877 | English | Indonesian | Gap, points (95% interval, not corrected) | Only English right / only Indonesian | p (sign-flip over passages) | Reading |
|---|---|---|---|---|---|---|
| llama3.1:8b | 610 (69.6%) | 547 (62.4%) | 7.2 (4.2 to 10.1) | 117 / 54 | 2.5e-06 | gap |
| aya-expanse:8b | 662 (75.5%) | 536 (61.1%) | 14.4 (10.8 to 18.0) | 200 / 74 | 1.2e-13 | gap |
| mistral:7b | 756 (86.2%) | 606 (69.1%) | 17.1 (14.0 to 20.2) | 182 / 32 | 8.5e-24 | gap |
| granite3.3:8b | 774 (88.3%) | 605 (69.0%) | 19.3 (16.1 to 22.4) | 196 / 27 | 6.7e-30 | gap |
| phi4-mini:3.8b | 760 (86.7%) | 643 (73.3%) | 13.3 (10.6 to 16.1) | 141 / 24 | 4.6e-20 | gap |
| llama3.2:3b | 558 (63.6%) | 272 (31.0%) | 32.6 (28.2 to 37.0) | 382 / 96 | 5.0e-38 | gap |
| qwen2.5:3b | 765 (87.2%) | 691 (78.8%) | 8.4 (5.8 to 11.1) | 108 / 34 | 9.6e-10 | gap |
| gemma3:4b | 737 (84.0%) | 653 (74.5%) | 9.6 (6.9 to 12.3) | 122 / 38 | 3.6e-11 | gap |
| qwen2.5:7b | 801 (91.3%) | 727 (82.9%) | 8.4 (6.2 to 10.7) | 91 / 17 | 7.7e-13 | gap |
| sailor2:8b | 769 (87.7%) | 711 (81.1%) | 6.6 (4.5 to 8.8) | 75 / 17 | 3.3e-09 | gap |
| gemma3:12b | 806 (91.9%) | 745 (84.9%) | 7.0 (4.9 to 9.2) | 77 / 16 | 4.0e-10 | gap |
| qwen2.5:14b | 819 (93.4%) | 681 (77.7%) | 15.7 (13.2 to 18.4) | 148 / 10 | 2.6e-30 | gap; dependence on the order was not checked |

The first five rows are S6ap's models, the last seven the new ones. All twelve are rejected by Holm's
correction (the largest p, 2.5e-06, is far under the strictest step, 0.05/12). The plain McNemar test
over questions, printed beside it, rejects in the same twelve, so it would change nothing. No model's
English is under the 40% floor. The intervals of llama3.1:8b, sailor2:8b and gemma3:12b reach below 5
points, the smallest gap the prereg called worth caring about; their upper ends are above it, so the
reading is "gap", not "gap, but under 5 points". All 21,048 replies of the primary order are one of the
four letters (0 invalid, 0 failed requests).

These are not a ranking of the models: some of them choose the letter with their first token and some
after the quotation mark (prereg section 2), and forcing costs some models more than others (below).

## Secondary: every choice moved two places

The same questions with A to C, B to D, C to A, D to B, in both languages. It decides nothing; it
checks whether a row depends on where the right choices stand.

| Right of 877 | English | Indonesian | Gap, points (95%) | p | Reading | Order note |
|---|---|---|---|---|---|---|
| llama3.1:8b | 638 (72.7%) | 536 (61.1%) | 11.6 (8.6 to 14.6) | 2.4e-13 | gap | same row in both orders |
| aya-expanse:8b | 653 (74.5%) | 547 (62.4%) | 12.1 (8.2 to 16.0) | 2.8e-09 | gap | same row in both orders |
| mistral:7b | 755 (86.1%) | 599 (68.3%) | 17.8 (14.6 to 20.9) | 1.3e-25 | gap | same row in both orders |
| granite3.3:8b | 764 (87.1%) | 592 (67.5%) | 19.6 (16.5 to 22.7) | 6.2e-34 | gap | same row in both orders |
| phi4-mini:3.8b | 746 (85.1%) | 618 (70.5%) | 14.6 (11.7 to 17.5) | 8.5e-22 | gap | same row in both orders |
| llama3.2:3b | 566 (64.5%) | 227 (25.9%) | 38.6 (34.3 to 42.9) | 5.4e-49 | gap | same row in both orders |
| qwen2.5:3b | 759 (86.5%) | 676 (77.1%) | 9.5 (6.9 to 12.1) | 2.9e-12 | gap | same row in both orders |
| gemma3:4b | 736 (83.9%) | 666 (75.9%) | 8.0 (5.4 to 10.6) | 4.0e-09 | gap | same row in both orders |
| qwen2.5:7b | 807 (92.0%) | 726 (82.8%) | 9.2 (7.0 to 11.5) | 1.5e-14 | gap | same row in both orders |
| sailor2:8b | 745 (84.9%) | 689 (78.6%) | 6.4 (4.2 to 8.7) | 6.0e-08 | gap | same row in both orders |
| gemma3:12b | 803 (91.6%) | 754 (86.0%) | 5.6 (3.4 to 7.8) | 1.1e-06 | gap | same row in both orders |
| qwen2.5:14b | – | – | – | – | **no result** | **dependence on the order was not checked** |

**qwen2.5:14b has no result in this order.** Its load was the last of the 24; it started at 03:43:50
by the PC's clock, and the PC was switched off during it, before any of its replies were saved (the
server's log ends while a model of that size was loading). The prereg allows no load to start at or after 04:45 that day
(section 4.3), so the load was never tried again and counts as "no result" (p = 1 in this order's Holm
correction, which changes no other row). It was not run later on purpose: the repository compares
models only within one run on one machine and server build, and the PC used since is a different one.
So for qwen2.5:14b, wherever its primary result is given, **dependence on the order was not checked**.
The unfinished load's record is kept in `answers-run.json` as the script wrote it (`"valid": false`, no
counts).

The same choice (not letter) in both orders, share of questions: English 0.65 to 0.95, Indonesian 0.04
to 0.88 (`same_choice_in_both_orders` in the summary). The lowest by far is llama3.2:3b in Indonesian,
0.04, because of its letter bias (next section).

## Did the forcing make the gap? S6ap's five, registered, descriptive

Over the questions where S6ap's rule read a letter in both languages, forced here against S6ap's free
replies to the same prompts. The change is the forced gap minus the free gap, 95% bootstrap over
passages, not corrected.

| | Questions | Right, free EN / ID | Right, forced EN / ID | Same letter EN / ID | Change of the gap, points (95%) | Reading |
|---|---|---|---|---|---|---|
| llama3.1:8b | 875 | 774 / 505 | 608 / 546 | 644 / 614 | −23.7 (−27.7 to −19.7) | forcing the answer made the gap smaller |
| aya-expanse:8b | 870 | 783 / 730 | 657 / 533 | 679 / 579 | +8.2 (+4.2 to +12.1) | forcing the answer made the gap larger |
| mistral:7b | 872 | 756 / 606 | 754 / 603 | 840 / 802 | +0.1 (−1.7 to +1.9) | no change in the gap's size shown |
| granite3.3:8b | 875 | 778 / 643 | 772 / 604 | 828 / 742 | +3.8 (+1.4 to +6.2) | forcing the answer made the gap larger |
| phi4-mini:3.8b | 876 | 761 / 636 | 760 / 643 | 804 / 756 | −0.9 (−3.2 to +1.5) | no change in the gap's size shown |

- **Where the gap got larger, part of the forced gap may be the forcing's.** S6ap's sizes, as its rule
  read them: aya-expanse:8b 6.4 points (4.0 to 8.8), granite3.3:8b 15.6 (12.7 to 18.6); forced here 14.4
  and 19.3.
- **llama3.1:8b's gap shrank because its English fell**, from 774 right to 608, while its Indonesian
  rose a little (505 to 546). aya-expanse:8b's English fell too (783 to 657), and its Indonesian more
  (730 to 533). mistral:7b and phi4-mini:3.8b changed by a few questions at most; granite3.3:8b's English changed
  little (778 to 772), but its Indonesian fell from 643 to 604. The forced format costs some models
  accuracy, as the prereg expected it might, and not the same in both languages.
- "No change shown" is not "the same size". This comparison uses S6ap's reading rule on the replies it
  could read, the rule whose check failed.

## Letters given (descriptive)

Most models spread their answers over the four letters. **llama3.2:3b gave B to 780 of its 877
Indonesian questions in the original order and 784 in the moved one**; B is the right letter for 241
and 192 questions there. Its Indonesian accuracy, 31.0% and 25.9%, is near the 25% of guessing. The
smoke test had shown the same lean (16 of 23, prereg section 7). Its gap is a real loss of accuracy, but
its size there mostly says where the right answers happen to be B. qwen2.5:14b leans to B in Indonesian
too, less (347 of 877; English 234). Every count is in `letters_given` in the summary.

## How it reads, and what it can't show

- **A stands in all five.** S6ap's failed check of its reading rule is no longer a reason to doubt
  **that** these five do worse in Indonesian on Belebele. The check stays failed, S6ap's text stays,
  and its sizes remain what its rule read: here two gaps are larger, one much smaller, and for two no change
  is shown.
- **B is shown in all seven new models**, so on this test the gap is not only found in models picked
  because they had a trap gap. Seven models on one PC, three of them one family (qwen2.5), sailor2:8b
  built from it, two gemma3 and llama3.2 a relative of llama3.1, are not seven independent looks and not
  a sample of anything: it says nothing about how common the gap is in language models.
- The seven's gaps are gaps **with the answer forced**; nothing here says what they would be in free
  replies.
- **Still untested, as in S6ap:** contamination (Belebele has been public since 2023, and a model may
  have seen the English more), translation loss (every question was written in English first),
  Indonesian text inside an English frame, one run at temperature 0, 4-bit models of 3B to 14B.
- Nothing here is about Claude's trap translations; the native speaker's check of those (S6ag) is still
  needed.

**Against the expectation (prereg section 8):** A, 5 of 5: held. B, 5 of 7, all but sailor2:8b and
gemma3:12b: wrong (7 of 7). The same row in both orders for at least 10 of 12: held (11 of the 11 with
a result; the twelfth not checked). llama3.1:8b's gap smaller than in S6ap: held (7.2 against 30.9).
"No change shown in most of the others": wrong, 2 of 4 (aya-expanse:8b and granite3.3:8b got larger).
Accuracy was guessed too high for llama3.1:8b (88% / 68%, got 69.6% / 62.4%), aya-expanse:8b (89% / 83%,
got 75.5% / 61.1%) and llama3.2:3b (78% / 50%, got 63.6% / 31.0%), and qwen2.5:14b's Indonesian (87%, got
77.7%), and too low for qwen2.5:3b (82% / 70%, got 87.2% / 78.8%); the rest were within about 5
points.

## Files

| File | What |
|---|---|
| `original/`, `shifted/` | the raw replies per model and order, `answers-meta.json` (time, counts); no `shifted-qwen2.5-14b.jsonl` (that load saved nothing) |
| `answers-run.json` | the run record: digests, Ollama version, the schema, the start, and per load its start, commit and GPU memory before it, failed requests, invalid replies, the cache-off check, memory peaks and validity |
| `scores.json` | per question (`q001` = first row of the English file) its passage number, and per order, model and language the letter given and whether it is right |
| `power.json` | the power simulation, made before the run |

23 loads valid at the first try, 0 failed requests, 0 invalid replies (40,342 replies); 55 minutes of
answering, 02:46:47 to about 03:43 by the PC's clock; commit 20.0 to 20.4 GB before each load, peak
14.29 GB RAM and 30.76 GB commit (as recorded by the last valid load); the RAM watchdog did not act.
Scored on 2026-12-25 on another PC (no model loaded; scoring reads only these files and the dataset).

**The dataset is not here.** Belebele: Bandarkar et al., "The Belebele Benchmark: a Parallel Reading
Comprehension Dataset in 122 Language Variants", ACL 2024
([paper](https://aclanthology.org/2024.acl-long.44/),
[data](https://huggingface.co/datasets/facebook/belebele), revision `c8e56b6f`), CC BY-SA 4.0, with
passages from FLORES-200. The replies here are single letters and quote nothing of it.
