# S6ap: the English/Indonesian gap on a benchmark translated by people

Run 2026-12-21/22. Pre-registered in [`docs/prereg-belebele.md`](../../prereg-belebele.md) (commit
`f778e89`, pushed with green CI before the first answer). Script:
[`scripts/measure_belebele.py`](../../../scripts/measure_belebele.py). Numbers:
[`../belebele.json`](../belebele.json).

**Question.** Five models did worse on this repository's Indonesian traps, which Claude wrote. Do
they also do worse on Belebele, a public reading test (passage, question, four choices) translated
into Indonesian by people?

**Answer, as registered: "shown in 5 of 5 models".** Registered with it: the rule that reads the
letter out of a reply **failed its check in both frames, so it counts as unreliable** (below).

877 questions on 476 passages, asked in both languages inside the same English instruction, written
by the dataset's authors:

| Right of 877 | English | Indonesian | Gap, points (95% interval, not corrected) | Only English right / only Indonesian | p (sign-flip over passages) | Reading |
|---|---|---|---|---|---|---|
| llama3.1:8b | 776 (88.5%) | 505 (57.6%) | 30.9 (27.4 to 34.4) | 289 / 18 | 1.5e-54 | gap |
| aya-expanse:8b | 787 (89.7%) | 731 (83.4%) | 6.4 (4.0 to 8.8) | 87 / 31 | 3.1e-07 | gap |
| mistral:7b | 757 (86.3%) | 607 (69.2%) | 17.1 (14.0 to 20.2) | 178 / 28 | 1.7e-25 | gap |
| granite3.3:8b | 780 (88.9%) | 643 (73.3%) | 15.6 (12.7 to 18.6) | 164 / 27 | 2.3e-23 | gap |
| phi4-mini:3.8b | 761 (86.8%) | 636 (72.5%) | 14.3 (11.5 to 16.9) | 149 / 24 | 5.9e-23 | gap |

All five are rejected by Holm's correction. aya-expanse:8b's interval reaches below 5 points, the
smallest gap the prereg called worth caring about.

**Registered secondary: the authors' five-shot template, used here without examples, whose only word
is "Answer".** Same reading in all five models (the reading rule counts as unreliable here too, and
part of llama3.1:8b's gap here is that rule: see its 88 unreadable replies):

| Right of 877 | English | Indonesian | Gap, points (95%) | Unreadable EN / ID | Gap without unreadable replies (questions) |
|---|---|---|---|---|---|
| llama3.1:8b | 746 (85.1%) | 581 (66.2%) | 18.8 (15.4 to 22.3) | 8 / 88 | 11.9 (783) |
| aya-expanse:8b | 767 (87.5%) | 710 (81.0%) | 6.5 (3.9 to 9.2) | 14 / 15 | 6.3 (851) |
| mistral:7b | 734 (83.7%) | 542 (61.8%) | 21.9 (18.6 to 25.3) | 2 / 10 | 21.5 (865) |
| granite3.3:8b | 756 (86.2%) | 554 (63.2%) | 23.0 (19.8 to 26.2) | 1 / 0 | 23.1 (876) |
| phi4-mini:3.8b | 762 (86.9%) | 652 (74.3%) | 12.5 (9.8 to 15.3) | 2 / 3 | 12.5 (872) |

**Registered sensitivity:** leaving out the questions with an unreadable reply changes no reading in
either frame. In the primary frame 17 of 8,770 replies were unreadable (6 English, 11 Indonesian).

**Registered check of the reading rule: failed.** A fresh Claude (Opus) agent read 240 replies
without seeing the rule's letters. The bar was 95% agreement in both languages of a frame.

| | English | Indonesian |
|---|---|---|
| Primary frame | 59 of 60 | **55 of 60 (92%)** |
| Minimal frame | **39 of 60** | **31 of 60** |

How far that reaches, all post hoc:

- The sample takes the unreadable replies first (17 of the primary frame's 120, 57 of the minimal
  frame's) and leaves out replies that are only a letter or a letter with its own choice's text, so
  these are not the rule's rates over all replies. 55 of the 56 disagreements are replies the rule
  could not read.
- Where the rule gave a letter, the reader gave the same one in 103 of 103 replies in the primary
  frame and in 62 of 63 in the minimal one. Only 49 of the 103 are Indonesian, 43 of them
  aya-expanse:8b's, so a misreading rate of up to about 6% in Indonesian is not ruled out by this
  check. The reader is a Claude too, not a person.
- A second Claude reviewer searched all replies with its own code for a later, different answer
  (which may not find every misreading) and found 7 misread replies in the primary frame, all
  mistral:7b's, mostly of the kind "(A) … is not correct. The correct answer is (C)" (a limit the prereg
  states): Indonesian q149, q383, q440, q648, q832, English q205, q893. Correcting them takes its
  Indonesian count from 607 to 605. In the minimal frame 7 of llama3.1:8b's Indonesian replies are nothing
  but "A: B", "A: C" or "A: D", probably meaning "Answer:", and are read as A; reading them the other
  way takes 1 off its Indonesian count. Both errors make the gaps look slightly smaller, not larger.
- With every unreadable Indonesian reply counted right and every unreadable English one
  counted wrong, all ten readings stay "gap". The smallest gaps are then aya-expanse:8b's, 5.7
  points (3.3 to 8.1) in the primary frame and 4.8 (2.2 to 7.4) in the minimal one.

**Post hoc: the size of llama3.1:8b's gap depends on the prompt.** With the instruction, 799 of its
877 Indonesian replies are a bare letter, and only 15 of its English ones; the rest are mostly a
sentence or more. Its Indonesian letters lean to B (417 of 877; the right letter is B 241 times). With the
minimal template, where most of its Indonesian replies are not a bare letter, the gap is 18.8 points
as registered, 11.9 without unreadable replies, and 8.8 (5.7 to 11.9) with all of them counted
against the gap.

**What it means, and what it doesn't.**

- On this test these models do worse in Indonesian that Claude did not write. The registered
  reading is that at least part of their trouble with Indonesian does not depend on Claude's writing.
  That holds unless the gap comes from having trained on the English test or from what translation loses; this run cannot rule
  those out.
- It does not show that Claude's trap translations are good, or how much of the trap gap is theirs:
  reading a passage is another skill than arithmetic with a catch, and the sizes don't line up
  (points, traps under the lenient rule / here: llama3.1:8b 27.5 / 30.9, aya-expanse:8b 11.7 / 6.4, mistral:7b
  15.8 / 17.1, granite3.3:8b 57.5 / 15.6, phi4-mini:3.8b 57.5 / 14.3; no test compares them, and under the strict rule llama3.1:8b's trap gap reverses). The
  native speaker's check of the traps (S6ag) is still needed.
- Belebele has been public since 2023. Any of these models may have been trained on it or on its
  passages, perhaps more on the English. Nothing here can detect that.
- The questions were written in English and then translated, so the gap includes what translation
  by people loses. The paper itself warns that this "may cause accuracy on non-English languages to
  not be directly comparable" to English, and it says nothing about the Indonesian translators in
  particular. The Indonesian sits inside an English instruction, or next to "Answer:".
- Five small 4-bit models, picked because they had a gap on the traps; one run at temperature 0.

**Against the expectation:** "shown in 4 of 5, all but aya-expanse:8b" was wrong (5 of 5). llama3.1:8b
was expected at 86% / 75% and got 88.5% / 57.6%; the other four did 4.9 to 6.8 points better than
guessed in English and 3.4 to 10.5 better in Indonesian. The same
reading in both frames for at least 4 of 5 held (5), and so did under 2% unreadable in the primary
frame, more of it Indonesian.

## Files

| File | What |
|---|---|
| `instruction/`, `minimal/` | the raw replies per model and frame, `answers-meta.json` (time, counts, cut replies) |
| `answers-run.json` | the run record: commit, digests, each load's start, memory, cache-off check, validity |
| `scores.json` | per question (`q001` = first row of the English file) its passage number, and per frame, model and language the letter read and whether it is right |
| `reader.json` | the blind reader's letters |
| `power.json` | the power simulation, made before the run |

Ten loads, all valid at the first try, no failed request; 4 replies cut at 1,024 tokens
(llama3.1:8b, minimal frame: 3 English, 1 Indonesian), scored as they stand. 89 minutes of answering.

**The dataset is not here.** Belebele: Bandarkar et al., "The Belebele Benchmark: a Parallel Reading
Comprehension Dataset in 122 Language Variants", ACL 2024
([paper](https://aclanthology.org/2024.acl-long.44/),
[data](https://huggingface.co/datasets/facebook/belebele), revision `c8e56b6f`), CC BY-SA 4.0, with
passages from FLORES-200. The replies quote short pieces of it; those pieces stay under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), not this repository's MIT licence.
