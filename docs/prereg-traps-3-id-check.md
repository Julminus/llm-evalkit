# Does the English/Indonesian trap gap persist on the pairs a native speaker passes? Written before the check (2026-12-17)

Committed and pushed before any check sheet exists, so the analysis can't follow the marks.
S6ag; the check itself is Ahmad's (a native Indonesian speaker, the repository's owner), and
until he has done it this test is **registered, not yet run**.

**Where the question comes from.** On S6x's 120 bare trap pairs
([`examples/suites/benchmark-traps-3.yaml`](../examples/suites/benchmark-traps-3.yaml)), all
five models tried answer the Indonesian version wrong more often than the English one (lenient
rule, right of 120, English / Indonesian): llama3.1:8b 77 / 44 (S6x's registered secondary,
[`prereg-traps-3.md`](prereg-traps-3.md)), aya-expanse:8b 58 / 44, mistral:7b 36 / 17,
granite3.3:8b 99 / 30 and phi4-mini:3.8b 103 / 34 (S6af,
[`prereg-traps-3-models.md`](prereg-traps-3-models.md), every one Holm-rejected). Claude wrote
the Indonesian versions and no native speaker has read them, so S6af's prereg said in advance
that a gap in every model "points at the suite as much as at the models". This test asks a
native speaker to mark each Indonesian version, blind to the results, and fixes now what his
marks will be used for.

## 1. The question

**Primary:** restricted to the pairs a native speaker marks `ok` (natural Indonesian, same
meaning, numbers and trap), do the five models still answer the Indonesian version wrong more
often than the English one?

**Secondary:** the same on `ok` + `awkward` pairs; and do the pairs he marks `differs` carry
more of the gap than the `ok` ones (the suite explaining part of the gap)?

## 2. The check (the data this test waits for)

- **Who:** Ahmad Dzulfikar, native Indonesian speaker. One checker, one pass; no second rater
  (a limit, section 7).
- **What he sees:** an offline page, `labels-for-ahmad/traps-id-check.html` outside this
  repository, generated from the suite by
  [`scripts/make_traps_id_check.py`](../scripts/make_traps_id_check.py) (template
  [`scripts/traps_id_check.html`](../scripts/traps_id_check.html); a Content-Security-Policy
  blocks every network request). Per pair: the English and the Indonesian prompt side by side
  (the whole prompt, answer-format line included), the reference answer, and the suite's
  English criteria, which name the trap. **Nothing about any model:** no answer, no score, no
  list of the pairs any model lost; the page doesn't state the hypothesis either (a test
  checks that it names no model and no answers folder other than in a "don't open" warning).
- **Planted controls.** In 8 pairs, chosen by a seeded draw from the task ids alone
  (`controls()`, seed 11; no model result is used; the 8 ids are pinned in the script so
  the page and the analysis can't disagree), the page shows the Indonesian with its
  first number doubled (`plant()`, written in Indonesian style, e.g. 900 to 1.800), so they differ from the English. The page says that 8
  such pairs exist, not which. **The check is valid only if at least 7 of the 8 are marked
  `differs`**; otherwise the registered reading is "invalid check" and no test is run. The 8
  are left out of every test (their real Indonesian is not shown, so not checked): the tests
  use the other 112 pairs.
- **His marks, one per pair:** `ok` (natural and the same meaning and numbers), `awkward`
  (unnatural but the same meaning and numbers), `differs` (meaning, a number or the trap
  differs from the English, or the Indonesian is ambiguous), and an optional note. The
  page's instructions say Indonesian number style (decimal commas, Rp 1.000.000, pukul 06.30)
  is deliberate and not a difference.
- **Blind to the results.** He must not open the models' answers or per-task results (the
  `docs/results/benchmark-traps-3*` folders, `docs/results/traps-3*.json`), the README's trap
  sections or LEARNING.md's "do this by hand" exercises on these traps (which read model
  replies) before the finished sheet is downloaded; nor the suite file or the check's code
  and tests, which show which pairs are planted. He has seen, or may have seen, the
  README's totals (all five models worse in Indonesian), so he knows the hypothesis; he does
  not know which pairs were lost, except that the README names one pair with a cut reply in
  two models (`speed-late-early`) and LEARNING.md points at two Indonesian replies of S6x's
  neutral arm. If he has read any model's answer to a pair before marking it, that is
  reported with the result (a limit, not a change to the analysis).
- **The sheet:** a CSV, UTF-8, header `task_id,verdict,note,suite_sha256`, one row per task
  (120, the controls included), the suite's hash on every row. **The first complete sheet
  is the registered one, and it is committed and pushed before it is analysed:** `lock`
  validates it and copies it to `docs/results/traps-3-id-check/sheet.csv` (refused if that
  file exists; `.gitattributes` keeps its bytes as written, so its hash matches a clone); it
  is then committed and pushed; `analyse` reads only that copy, and refuses unless git (not a
  shallow clone, `origin/main` present) shows it in exactly one non-merge commit across
  branches, remotes and tags with full history, a commit that changes nothing else,
  unchanged since (in merges, the index and the working tree) and contained in
  `origin/main`. **The analysis code is frozen at that commit:** `analyse` refuses if the
  scripts it loads, `src/evalkit`, the suite, `pyproject.toml` or `uv.lock` differ between
  that commit, HEAD and the working tree (to run the registered code after a later change,
  check out the sheet's commit in a separate worktree); a code change committed between
  `lock` and the sheet's commit is not caught by this check, but shows in git's history; it writes only `docs/results/traps-3-id-check.json` and refuses if that file
  exists or was ever committed. The result records the sheet's commit and HEAD. A later
  change of mind is a second, post hoc sheet reported beside the first, never in its place;
  a second commit of the copy makes `analyse` refuse.

**The suite, fixed:** the SHA-256 of every case's fields as loaded (S6af's
`prompts_sha256`, line endings don't change it),
`7310e107223effc014f22edf1703ad9fbb7c859f91d91f6e789c54d263a943c4`, the same 240 cases S6x
and S6af used. The page shows it, every CSV row carries it, and the scripts refuse a sheet
whose rows carry another hash, or a suite on disk that hashes to another.

## 3. The analysis, fixed now

`uv run python scripts/traps_id_check.py lock <sheet.csv>`, commit and push, then
`uv run python scripts/traps_id_check.py analyse`
([`scripts/traps_id_check.py`](../scripts/traps_id_check.py), this commit). No model runs;
only saved answers are scored.

1. **Validate, refuse otherwise** (`lock`, and again in `analyse`). Header exactly as above;
   every row 4 fields; every one of the 120 task ids exactly once and no other; every
   verdict exactly `ok`, `awkward` or `differs` (lower case, no spaces; an empty verdict is
   refused, so a partial sheet is too); every row's `suite_sha256` the registered one; the
   suite on disk hashing to it; the file readable as UTF-8 CSV. On a problem nothing is
   written; the error gives the number of problems and the first 20 (a wrong header or an
   unreadable file stops the check on its own). `analyse` refuses to overwrite an earlier
   result.
2. **Scores, as published, checked first.** The five models' saved answers to the 120 bare
   pairs: llama3.1:8b's from S6x (`docs/results/benchmark-traps-3/`) and the four from S6af
   (`docs/results/benchmark-traps-3-models/`). Each model's replies must hash to the value
   pinned in the script (SHA-256 of case id -> reply as sorted JSON), then are scored by
   `measure_traps.correctness` with `final_answer_lenient` (S6p's lenient rule, which decided
   in S6x and S6af). **Before any filtering** the script checks that each model's English
   right, Indonesian right, English-only and Indonesian-only counts on all 120 equal the
   published ones (llama3.1:8b 77, 44, 41, 8; aya-expanse:8b 58, 44, 28, 14; mistral:7b 36,
   17, 31, 12; granite3.3:8b 99, 30, 70, 1; phi4-mini:3.8b 103, 34, 71, 2) and that the
   per-task scores hash to the pinned value (so the scorer is the published one, not only
   its totals), and stops otherwise.
3. **Controls.** If fewer than 7 of the 8 planted pairs are marked `differs`: **"invalid
   check"**, no test (the verdict counts on the 112 real pairs and the controls' marks are
   still recorded). Otherwise the 8 are dropped and
   everything below uses the other 112 pairs.
4. **Primary test, on the `ok` pairs.** For each model, S6af's per-model test
   (`measure_traps.trap_stats`): d = right in English minus right in Indonesian per task;
   exact two-sided McNemar; **Holm across the five models at alpha 0.05** (a new family of
   five: S6af corrected across its four, S6x tested llama3.1:8b alone; at the published
   p values all five would still be rejected on all 120); 95% percentile bootstrap interval
   for the mean of d over tasks (10,000 resamples, seed 11). Per model, S6s's wording: Holm
   rejects with more English-only tasks: **"gap"**; the other way: **"reversed"**; otherwise
   "no evidence of a gap at this size".
5. **Minimum.** If fewer than **60** pairs are marked `ok`, the primary test is not run
   ("too few pairs to test") and the answer comes from `ok` + `awkward` instead (step 7);
   if those are fewer than 60 too, there is no test. Why 60: section 5.
6. **Suite effect (`differs` against `ok`).** Per task, g = the five models' mean of d. The
   mean of g on the `differs` pairs minus its mean on the `ok` pairs, tested with a
   two-sided studentized permutation test (the statistic is Welch's t, |t| compared with its
   value under shuffled group labels; 10,000 permutations, seed 11, p = (hits + 1) / 10,001)
   at alpha 0.05; a 95% percentile bootstrap interval is reported
   beside it, descriptive only. p < 0.05 and the difference above 0: **"more: the flagged
   pairs carry more of the gap"**; below 0: "less"; otherwise "no difference shown". Only
   computed with at least 10 pairs in each group; otherwise "not computed". **Difficulty
   check:** the five models' English-right rate on the `differs` pairs and on the `ok` pairs;
   if it is more than 0.10 lower on the `differs` pairs (computed with a 1e-9 margin, so
   exactly 0.10 is not), they are "harder in English too".
7. **The answer to the question** (`overall`), with k = the number of the five models whose
   verdict is "gap" on the `ok` pairs:
   - k ≥ 3: **"gap persists on pairs a native speaker passed: k of 5"**;
   - k = 1 or 2: **"gap persists in some models only"** (named);
   - k = 0 and the suite effect is "more": **"consistent with the suite explaining it: no
     gap shown, and the flagged pairs carry more of it"** (not "explains": the pairs he flags
     may differ in other ways too);
   - k = 0 and the suite effect "not computed": **"unclear: no gap shown; the suite effect
     was not computed"**;
   - k = 0 otherwise: **"unclear: no gap shown, and not tied to the flagged pairs"** (read
     with the power: "no gap shown" on fewer pairs is not "no gap");
   - when k ≥ 1 and the suite effect is "more", the reading adds "; the flagged pairs carry
     more of the gap" (both can be true: the suite adds to a gap the models have anyway);
   - whenever the suite effect is "more" and the flagged pairs are harder in English too, it
     adds "; but the flagged pairs are harder in English too, so difficulty may explain it";
   - any model whose verdict is "reversed" is added as "; reversed in <models>";
   - fewer than 60 `ok` pairs: the same rules on `ok` + `awkward` and the suite effect
     `differs` against `ok` + `awkward`, marked "(ok + awkward pairs: too few marked ok)";
     fewer than 60 of those too: **"the suite can't carry the claim: fewer than 60 pairs
     passed the native speaker's check"**.
8. **Secondary, reported beside it, not deciding** (except as the fallback in step 7): the
   same tests on `ok` + `awkward`, and the suite effect `differs` against `ok` + `awkward`.
   Not corrected for multiplicity with the primary.
9. **Descriptive, no test:** the counts per verdict; the controls' marks; each model's
   English and Indonesian right on each verdict's pairs; the published per-model results on
   all 120 beside the filtered ones (the change in each gap is described, not tested: the
   `ok` pairs are a subset of the 120, so the two are not independent); every `awkward` and
   `differs` pair with its note, and the notes on `ok` pairs. The strict rule is not re-run
   here (it decided nothing in S6x or S6af).
10. **Output:** `docs/results/traps-3-id-check.json`, with the sheet's SHA-256 and the commit
    that added it; the README then reports the registered reading in the traps section and
    the prereg index row moves from "registered, not yet run" to its result.

**What this can't do.** The models' answers already exist and were published (S6x, S6af);
only the choice of pairs is new, and it is made blind to which pairs were lost. Anything
post hoc (reading the notes against the answers, a per-pair look at why a `differs` pair was
lost) is labelled post hoc.

## 4. Tooling and tests

`scripts/traps_id_check.py` reuses `measure_traps` (answers, scoring, McNemar, Holm,
bootstrap, `trap_stats`), `measure_traps_2_small.verdict` (the Holm-adjusted wording),
`measure_traps_3_models` (the suite hash, S6af's models and answers folder) and
`measure_traps_3` (S6x's answers folder), all unchanged; new code is the sheet reader, the
controls, the git check, the subset, the permutation test, the two-group bootstrap and the
readings. `tests/test_traps_id_check.py` checks, on synthetic sheets only: the published
counts reproduced from the saved answers (and a changed score refused); the controls fixed by
the seed and `plant()`; a valid sheet read (BOM or none, a note with a comma, quotes and a
line break); refusal of a missing task, a repeated task, an unknown task, an empty, upper-case
or padded verdict, another suite hash, too few or too many fields, an empty or non-UTF-8 file,
a broken quote, a wrong header and a suite on disk with another hash; that missed controls
make the check invalid; every reading of step 7 including the fallback, the difficulty note
and a reversal; the minimum; Holm across five; the suite effect's readings, its minimum and
its difficulty check; `lock` (once, nothing written on a bad sheet) then `analyse` (once);
the git check on scratch repositories (no origin/main, not committed, staged only, not
pushed, a merge that only carries it along, changed, committed twice, committed with
another file, a shallow clone); that git keeps the sheet byte for byte;
the command line; and that the page carries the 120 pairs and the hash, changes only the 8
controls, names no model and no answers folder and no network address, and that no text can
close its script tag.

**Before this commit:** a fresh Claude (Opus) reviewer read this file, the scripts, the page
template and the tests. It found 1 high (nothing stopped a run, a look at the reading, a
deletion and a second sheet: now `lock`, commit, push, `analyse` with the git check),
3 medium (the page stated the hypothesis and nothing measured the care of the check: the
sentence removed and 8 planted controls added; the two-group bootstrap was liberal at 10
pairs, about 7.5% instead of 5% by its simulation: now a permutation test; "suite explains it"
claimed a cause: reworded, with the English difficulty check) and 10 low (all taken: the new
Holm family stated; the reading from unrounded values; reversals in the answer; "the first 20
problems"; the page's "don't open" wording; the known pairs disclosed; the replies hashed, not
only counted; the two writes split; the power wording; an Excel note).

**Edited after the first push (`6c75168`), before any sheet existed** (two more fresh Opus
reviews, of the analysis and of the page): the raw-difference permutation test was liberal
when the `differs` pairs are more spread out (about 13 to 16% instead of 5% in the
reviewer's simulation), so it is now studentized (Welch's t); in a check here with equal
means and a `differs` spread of about 0.5 against the real g values (300 runs, 400
permutations) it rejected 4.3% at 10 pairs and 5.3% at 20. Also: the sheet counted across
all refs with full history and shallow clones refused; the analysis code frozen at the
sheet's commit and the output path fixed; the controls pinned; the per-task scores hashed;
the sheet kept byte for byte by git; the counts recorded on an invalid check; the "not
computed" wording; the 0.10 boundary; numbers in the controls written Indonesian-style
(900 to 1.800); the page's focus handling (a stray arrow key or space on a focused radio
could change a mark); and the "don't open" list now includes the suite file and the check's
code and tests.

## 5. Power, computed now

`uv run python scripts/traps_id_check.py power`: a seeded simulation (2,000 runs per row) of
the primary test on n `ok` pairs, each model's English/Indonesian discordance as on all 120
(llama3.1:8b 0.41, aya-expanse:8b 0.35, mistral:7b 0.36, granite3.3:8b 0.59, phi4-mini:3.8b
0.61) and its gap as published times a scale (1 = the gaps on `ok` pairs are as large as on
all 120; 0.5 = half; 0 = no gap, the suite explains all of it); models independent given the
task (an assumption; shared task difficulty would correlate them), Holm across five.

| `ok` pairs | gaps as published: P(k ≥ 3) | P(k ≥ 1) | mean k | half the gaps: P(k ≥ 3) | P(k ≥ 1) | no gap: P(k ≥ 1) |
|---|---|---|---|---|---|---|
| 20 | 0.22 | 0.99 | 2.11 | 0.003 | 0.20 | 0.009 |
| 30 | 0.49 | 1.00 | 2.59 | 0.008 | 0.42 | 0.011 |
| 40 | 0.68 | 1.00 | 2.90 | 0.03 | 0.61 | 0.014 |
| 60 | 0.89 | 1.00 | 3.40 | 0.10 | 0.85 | 0.014 |
| 80 | 0.97 | 1.00 | 3.76 | 0.24 | 0.95 | 0.018 |
| 100 | 0.99 | 1.00 | 4.03 | 0.38 | 0.99 | 0.018 |
| 120 | 1.00 | 1.00 | 4.27 | 0.51 | 1.00 | 0.018 |

At most 112 pairs can be `ok` (the 8 controls are left out).

**Why the minimum is 60.** At 60 `ok` pairs, if the gaps are as large on them as on all 120,
"gap persists" (k ≥ 3) is reached about 9 times in 10; at 40 only about 2 in 3, so a "gap
persists in some models only" there would mostly be a fall in power, not in the gap. With no
gap at all the test finds one in any model under 2% of the time at every size (exact
McNemar is conservative). The "gaps as published" scenario is optimistic: those gaps are the
ones that were found significant (aya-expanse:8b's only just), so the true gaps are likely
somewhat smaller, and the models are simulated as independent. **What it can't separate:**
if the gaps on `ok` pairs are half as large, k ≥ 3 is rare below 100 pairs, while k ≥ 1 is
likely from 60 (granite3.3:8b's and phi4-mini:3.8b's gaps are large); so "gap persists in
some models only" is the expected reading when the suite explains about half of the gap,
and the per-model gaps beside it (descriptive) are what to read then.

**The suite effect** (computed now from the published scores, no sheet): the per-task gap g
has a standard deviation of 0.27 over the 120 tasks (mean 0.34). With 10, 15, 20 or 30
`differs` pairs against 110, 105, 100 or 90 others, the standard error of the difference is
about 0.088, 0.074, 0.065 and 0.056 (against about 80 `ok` pairs it is a little larger), so a
difference of about 0.25, 0.21, 0.18 or 0.16 would be found about 80% of the time (normal
approximation, a guide only). Small differences between `differs` and `ok` pairs will not be
shown.

## 6. Expectation, written now

Guesses, with numbers, so they can be wrong. The Indonesian was written by four Claude
instances and read against the English by two more before S6x; a native speaker will still
find stiff phrasing. Of the 112 real pairs I expect about 75 to 95 `ok`, 15 to 30 `awkward`
and 3 to 10 `differs`, and all 8 controls caught (7 at worst). On the `ok` pairs:
granite3.3:8b and phi4-mini:3.8b keep large gaps (both near-certain to be rejected),
llama3.1:8b and mistral:7b probably rejected, aya-expanse:8b (rejected only at Holm's last
step on all 120) probably not: **"gap persists on pairs a native speaker passed: 4 of 5"**
(3 or 4). The suite effect: "not computed" (fewer than 10 `differs`) or "no difference
shown". So I expect the suite not to explain the gap, while it stays a fact about this suite,
written by Claude, until tasks written in Indonesian first are tried.

**How I'll read it.** "Gap persists" means the gap is not an artefact of pairs a native
speaker would reject; it still doesn't say why the models do worse (granite3.3:8b's short
Indonesian replies, phi4-mini:3.8b's "Jawapan" label and S6x's cut replies are post hoc
leads, not tested here). "Consistent with the suite explaining it" would withdraw S6af's
per-model reading for this suite as evidence about the models. "Unclear" or "some models
only" with many `awkward` marks says the next suite must be written or checked by a native
speaker first. "Invalid check" means the check is not used; a repeat would need its own
registration.

## 7. Limits

One checker, no second rater, so no agreement figure; he knows the hypothesis (not which
pairs were lost); his marks are a judgement, and `awkward` against `ok` is the softest line.
The controls measure attention to numbers, not to wording, and anyone who reads the
public code (seed 11, the pinned ids) can find them, so they guard against a hasty check,
not against a checker who looks them up. The answers are reused (third use
of llama3.1:8b's bare answers, second of the four models'), at temperature 0 on one Ollama
build. The check covers the Indonesian against the English, not whether the English itself
is a good trap or whether the reference is right (two Claude reviewers recomputed the
references before S6x; a note can say so).

## 8. How to run (for Ahmad)

1. Open `labels-for-ahmad\traps-id-check.html` (in the sprint folder, next to this
   repository) in a browser; it works offline. If it's missing, make it again:
   `uv run python scripts/make_traps_id_check.py --out ../labels-for-ahmad/traps-id-check.html`.
2. Read the box at the top once, then mark all 120 pairs (keys `1` ok, `2` awkward, `3`
   differs, `n` next, `u` next unchecked; a note is optional). About 60 to 90 minutes; your
   marks are kept in that browser if you stop.
3. Click **Download CSV** when the counter says 120 of 120. Don't open the answers or results
   before this (section 2), and don't re-save the file in Excel.
4. From the `llm-evalkit` folder:
   `uv run python scripts/traps_id_check.py lock <path to the downloaded CSV>`
   (it refuses an incomplete or wrong sheet and says why), then
   `git add docs/results/traps-3-id-check/sheet.csv`, `git commit -m "data: S6ag check sheet"`
   and `git push`.
5. Then `uv run python scripts/traps_id_check.py analyse`. It writes
   `docs/results/traps-3-id-check.json`; commit and push it (or ask a Claude session to do
   steps 4 and 5 and write the result into the README, quoting the registered reading).
