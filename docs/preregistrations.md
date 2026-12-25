# Pre-registered tests

Every pre-registered measurement in this repository, on one page, with the nulls and the
wrong expectations left in. The details are in the [`studies.md`](studies.md) sections linked from
each row; this page adds nothing new and recomputes nothing.

**How to read this.** "Pre-registered" here means that the question, the primary outcome, the
test and the rule that turns the result into a verdict (for the four earliest, S6d to S6g, expected results,
some with what a failed one would mean, but no separate verdict rule) were written in a `docs/prereg-*.md` file, committed and pushed to GitHub
before the data it judges existed or was scored. Some tests judge saved answers again (S6d, S6t,
S6u, S6z): for those, what has to come after the registration is the new judging, not the
answers. The order was checked from git, not taken from the text: for each test, the commit
that added the prereg against the first commit holding the results it registers (git committer
times, from this PC's clock), and the first GitHub Actions run whose head contains the prereg
commit (created time, GitHub's clock), an upper bound on when it was pushed. The PC's clock ran
about 76 to 87 s behind GitHub's on 2026-12-14/15, about 93 s on 2026-12-17 and 89-99 s on 2026-12-19, and was within about 15 s of it on 2026-12-20 (about 13 s ahead during S6al) and about 7 s ahead on 2026-12-21 (S6an; within 15 s that night, S6ap) (measured
against api.github.com, as the README notes per test), so gaps under 5 minutes are called **too close to call from
timestamps**, whatever their sign. A commit time is only an upper bound on when the results
were seen: the answers were made a few minutes before they were committed. Where the README
records when the model run started, that is quoted, by the PC's clock. The test suites, fact
sheets, labels, translations and several readings were written by Claude (an AI), not by a
person, wherever the README says so; no native speaker has checked any Indonesian text written here (S6ap uses a public benchmark translated by people). The
numbers are copied from the README and the results files in [`results/`](results/).

Session ids (S6d ...) are the build log's; each matches a section of [`studies.md`](studies.md), where
the README's study sections moved on 2026-12-25: "the README" on this page means that text.

## The tests

Dates are the registration commit's (UTC+7). "Order" is explained in the last section.

| # | Date | Question | Registered | Results first committed | Primary outcome as registered | Result | Registered verdict | Order |
|---|---|---|---|---|---|---|---|---|
| S6d | 2026-12-11 | [Does the qwen2.5:14b judge favour its own family?](studies.md#does-the-judge-favour-its-own-family-added-2026-12-11) gemma3:12b re-judges 120 saved answers. | [prereg](prereg-crossjudge.md), [`0733bb0`](https://github.com/Julminus/llm-evalkit/commit/0733bb0) | [`b1e6704`](https://github.com/Julminus/llm-evalkit/commit/b1e6704) | Each judge's self-preference per dimension, bootstrap 95% interval over cases; expected both positive, under 0.3, every interval including 0; exact agreement under 60% | qwen judge for qwen2.5:7b: +0.07, +0.15, −0.11, +0.13, every interval includes 0. gemma judge for gemma3:12b, faithfulness: −0.61 (−1.11 to −0.20). Exact agreement 54.5% pooled | No verdict rule registered. "No sign that qwen2.5:14b favours qwen2.5:7b"; expectation wrong on both counts for faithfulness, agreement under 60% held | shown |
| S6e | 2026-12-11 | [Does Southeast-Asian pretraining (Sailor2-8B) narrow its base qwen2.5:7b's Indonesian gap?](studies.md#sailor2) | [prereg](prereg-sailor2.md), [`2b885aa`](https://github.com/Julminus/llm-evalkit/commit/2b885aa) | [`6a0f6c3`](https://github.com/Julminus/llm-evalkit/commit/6a0f6c3) | sailor2:8b's gap minus qwen2.5:7b's per dimension, bootstrap 95%; expected smaller by > 0.1 on ≥ 2 dimensions, no interval excluding 0, English within 0.2 | +0.32 (−0.26 to +0.95), +0.08 (−1.00 to +1.17), +0.23 (−0.62 to +1.08), +0.08 (−0.85 to +1.00) | No verdict rule registered. "Sailor2's gap is a little smaller (no interval excludes 0), but mostly because its English is worse"; parts 1 and 2 held, part 3 wrong | shown |
| S6f | 2026-12-12 | [Why does the judge change its mind on identical answers?](studies.md#judge-order) Same 160 answers judged in several orders and resets. | [prereg](prereg-judge-order.md), [`7a20131`](https://github.com/Julminus/llm-evalkit/commit/7a20131); addendum [`984b975`](https://github.com/Julminus/llm-evalkit/commit/984b975) | [`1f4b925`](https://github.com/Julminus/llm-evalkit/commit/1f4b925) | Replies byte-identical per pair of conditions; expected A2 = A1 (≥ 155/160), reversed order differs on ≥ 16, C1 = C2 and D = C1 (≥ 155); addendum: cache off makes order not matter | A1 vs A2 160/160; A1 vs B 127/160 (8 cases with a score changed); C1 vs C2 160/160; D vs C1 160/160; A1 vs C1 73/160 (29); E1 vs EB 127/160 | No separate verdict rule (expectations, with what a failed one would mean). Expectations 1 (A2 = A1; its Sailor2-run half dropped by the addendum), 2 and 3 held; the addendum's "order stops mattering with the cache off" and "D behaves like A" were wrong | shown |
| S6g | 2026-12-12 | [Does the prompt cache explain the warm-server answer drift?](studies.md#answer-drift) | [prereg](prereg-answer-drift.md), [`5fdd082`](https://github.com/Julminus/llm-evalkit/commit/5fdd082) | [`b90ce2a`](https://github.com/Julminus/llm-evalkit/commit/b90ce2a) | Answers byte-identical per pair; expected warm vs fresh (cache on) differ on ≥ 4, cache off ≥ 39/40 both ways | Fresh vs warm, default server 29/40; fresh vs warm, cache off 40/40; fresh cache on vs off 40/40 | No separate verdict rule (expectations, with what a failed one would mean). "All three expectations held" | too close to call |
| S6k | 2026-12-13 | [With the cache off, do answers depend on the request before them, and does `run --isolate` change any?](studies.md#answer-order) | [prereg](prereg-answer-order.md), [`ecf3d5b`](https://github.com/Julminus/llm-evalkit/commit/ecf3d5b) | [`211ebe4`](https://github.com/Julminus/llm-evalkit/commit/211ebe4) | Answers byte-identical for O1-O2, O1-R, O1-I1, I1-IR, H1-H2; four expectations | O1-O2, O1-R, O1-I1, I1-IR: 40/40 each; H1-H2 (cache on): 29/40 | Registered conclusion ("What I'll conclude"), as all four parts held: "with the cache off the order doesn't change answers on this suite and `run --isolate` adds nothing measurable for answers here (only its cost)" | shown |
| S6l | 2026-12-13 | [Do `consistency` and `pairwise` replies depend on order on a cache-off server, and does `--isolate` remove it?](studies.md#isolate-live) | [prereg](prereg-isolate-live.md), [`ef2d8fa`](https://github.com/Julminus/llm-evalkit/commit/ef2d8fa) | [`d212a25`](https://github.com/Julminus/llm-evalkit/commit/d212a25) | Raw replies byte-identical per pair of conditions, per command; five expectations each | `consistency`: O1-R 92/100, O1-I1 6/100, I1-IR 100/100. `pairwise`: O1-R 78/80, O1-I1 35/80, I1-IR 80/80; no preferred position or verdict changed | Registered conclusion ("What I'll conclude"), as "all five parts held for both commands": "with the cache off the order still changes that command's replies and `--isolate` removes the dependence" | shown |
| S6n | 2026-12-13 | [Two models per family: does either judge favour its own family?](studies.md#two-per-family) | [prereg](prereg-family.md), [`ef75b48`](https://github.com/Julminus/llm-evalkit/commit/ef75b48); addendum [`cda27a6`](https://github.com/Julminus/llm-evalkit/commit/cda27a6) | [`1db0ca0`](https://github.com/Julminus/llm-evalkit/commit/1db0ca0) | Self-preference statistic per judge; evidence only if the 97.5% bootstrap interval is entirely above 0 | qwen2.5:14b +0.05 (−0.15 to +0.25), gemma3:12b −0.05 (−0.28 to +0.16), 35 cases each | "no evidence either way" (README: "No evidence that either judge favours its own family"); "no self-preference of 0.3 points or more". Every part of the expectation held | shown |
| S6o | 2026-12-13 | [Is there an English/Indonesian gap on 30 new reasoning traps?](studies.md#more-traps) (plus 8 local-knowledge and 8 ambiguous tasks) | [prereg](prereg-traps.md), [`90480cc`](https://github.com/Julminus/llm-evalkit/commit/90480cc) | [`3f57e2e`](https://github.com/Julminus/llm-evalkit/commit/3f57e2e) | Pooled EN − ID gap on traps right (`Answer:` line), three models, sign-flip test; per model McNemar with Holm | 62/90 vs 62/90, gap 0.00 (−0.10 to +0.10), p = 1.0 (8 tasks vs 8); no per-model rejection | "No evidence of a gap at this size", and "a pooled gap of 0.2 or more is unlikely". Expectation partly wrong (gap 0.00, not 0.05-0.20) | shown |
| S6p | 2026-12-14 | [On 40 new traps, is llama3.1:8b worse in Indonesian, with a lenient answer rule fixed first?](studies.md#traps-lenient) (tests S6o's post hoc lead) | [prereg](prereg-traps-2.md), [`25ec450`](https://github.com/Julminus/llm-evalkit/commit/25ec450) | [`d38f2a4`](https://github.com/Julminus/llm-evalkit/commit/d38f2a4) | llama3.1:8b, traps right EN vs ID, lenient rule, exact McNemar, alpha 0.05 | 31 vs 16 of 40, +0.375 (+0.20 to +0.55), p = 0.0003 (16 vs 1). Strict rule (reported beside it): 9 vs 14, p = 0.27 | **"Supported"**. Expectation partly wrong (gap larger than expected) | shown |
| S6s | 2026-12-14 | [Does S6p's gap show up in three smaller models?](studies.md#traps-small) | [prereg](prereg-traps-2-small.md), [`5a439eb`](https://github.com/Julminus/llm-evalkit/commit/5a439eb) | [`557c46f`](https://github.com/Julminus/llm-evalkit/commit/557c46f) | Per-model exact McNemar, Holm across three, lenient rule | llama3.2:3b 25 vs 17, p = 0.057; qwen2.5:3b 30 vs 22, p = 0.039; gemma3:4b 34 vs 32, p = 0.69; none survives Holm | "Not shown beyond llama3.1:8b" (not evidence that the gap is llama3.1:8b's alone). Expectation partly wrong | too close to call |
| S6t | 2026-12-14 | [Does giving the judge the checked facts make it catch invented local facts?](studies.md#judge-ref) S6o's 48 saved answers re-judged. | [prereg](prereg-judge-ref.md), [`0820783`](https://github.com/Julminus/llm-evalkit/commit/0820783) | [`ec5544b`](https://github.com/Julminus/llm-evalkit/commit/ec5544b) | qwen2.5:14b, faithfulness ≤ 2 on the 26 flawed answers, B (facts) vs A, exact McNemar | 4/26 vs 4/26, p = 1.0 (1 vs 1); no correct answer flagged in either | "No evidence of a difference at this size". Expectation partly wrong (B catching 8-12: 4) | shown |
| S6u | 2026-12-14 | [Does a stricter faithfulness scale make the judge catch them?](studies.md#judge-strict) Same 48 answers, third use. | [prereg](prereg-judge-strict.md), [`fa72bab`](https://github.com/Julminus/llm-evalkit/commit/fa72bab) | [`545b555`](https://github.com/Julminus/llm-evalkit/commit/545b555) | qwen2.5:14b, faithfulness ≤ 2 on the 26 flawed answers, C (strict) vs A, exact McNemar | 4/26 vs 10/26, p = 0.070 (7 vs 1); 0/22 correct answers flagged in both | "No evidence of a difference at this size". Expectation partly wrong (McNemar rejecting: wrong) | shown |
| S6v | 2026-12-14 | [Does asking for the working close llama3.1:8b's gap?](studies.md#traps-working) | [prereg](prereg-traps-2-working.md), [`7a8b5e6`](https://github.com/Julminus/llm-evalkit/commit/7a8b5e6) | [`4b9ddda`](https://github.com/Julminus/llm-evalkit/commit/4b9ddda) | Indonesian right with the working sentence vs S6p's Indonesian, lenient rule, exact McNemar | 16 to 22 of 40 (11 gained, 5 lost), +0.15 (−0.05 to +0.325), p = 0.21 | "Unclear: no evidence the working helps Indonesian, nor of a gap with it"; the registered qualifier fired (6 of the 11 gains had no answer found in S6p) | too close to call |
| S6w | 2026-12-14 | [Does a neutral sentence of the same length do as much?](studies.md#traps-neutral) (S6v's control arm) | [prereg](prereg-traps-2-neutral.md), [`2e6dbcf`](https://github.com/Julminus/llm-evalkit/commit/2e6dbcf) | [`404dddb`](https://github.com/Julminus/llm-evalkit/commit/404dddb) | Indonesian right, working sentence (S6v) vs neutral sentence, lenient rule, exact McNemar | 22 vs 20 of 40 (10 vs 8), +0.05 (−0.15 to +0.25), p = 0.81. Second registered test, answers stated: 37 vs 33, p = 0.29 | "Unclear: the working sentence scored more than the neutral one, but not significantly"; second test also "unclear" | too close to call |
| S6x | 2026-12-14 | [Working vs neutral sentence on 120 new traps](studies.md#traps-larger) | [prereg](prereg-traps-3.md), [`906b6a5`](https://github.com/Julminus/llm-evalkit/commit/906b6a5) | [`fc17beb`](https://github.com/Julminus/llm-evalkit/commit/fc17beb) | Indonesian right, working vs neutral, lenient rule, exact McNemar; secondary: EN/ID gap on the bare prompts | 58 vs 42 of 120 (31 vs 15), +0.133 (+0.025 to +0.242), p = 0.026. Secondary: 77 vs 44, +0.275 (+0.175 to +0.375), p < 0.0001 | **"The working sentence beats a neutral one"**; secondary **"supported"**. Not robust (see notes). Expectation wrong in four places | shown |
| S6y | 2026-12-14/15 | [The strict scale on 24 new tasks and 144 new answers, labels fixed before judging](studies.md#judge-strict-2) | [prereg](prereg-judge-strict-2.md), step 1 [`4b16a5d`](https://github.com/Julminus/llm-evalkit/commit/4b16a5d) (before answers), step 2 [`63d30fd`](https://github.com/Julminus/llm-evalkit/commit/63d30fd) (answers and labels, before judging) | [`c338e0e`](https://github.com/Julminus/llm-evalkit/commit/c338e0e) (judgments) | qwen2.5:14b, faithfulness ≤ 2 on the flawed answers, C vs A, exact McNemar; guard: C flagging > 15% of clean answers | 14/109 vs 49/109 (36 vs 1), p < 0.0001 (5.5 × 10⁻¹⁰); C flagged 3/35 clean, A 1/35 | **"C catches more flawed answers than A"**; guard held. Expectation partly wrong | shown (both steps) |
| S6z | 2026-12-15 | [Is the strict scale more than a rewording, and does a claim check help?](studies.md#judge-strict-3) S6y's answers and labels, second use. | [prereg](prereg-judge-strict-3.md), [`7e41158`](https://github.com/Julminus/llm-evalkit/commit/7e41158) | [`2cc1b21`](https://github.com/Julminus/llm-evalkit/commit/2cc1b21) | Three primaries, faithfulness ≤ 2 on 109 flawed answers, exact McNemar with Holm: A′ vs A, C vs A′, D vs C; guard > 5 of 35 clean | A′ vs A: 13 vs 14 (1 vs 2), p = 1.0. C vs A′: 49 vs 13 (37 vs 1), p = 2.8 × 10⁻¹⁰ (Holm 8.5 × 10⁻¹⁰). D vs C: 41 vs 49 (3 vs 11), p = 0.057 (Holm 0.11); D flagged 5/35 clean | A′ vs A: "no evidence of a difference at this size" (JSON; the README table omits "at this size"; the prereg's wording: "no evidence that the rewording changes the catch rate at this size"). C vs A′: **"C catches more flawed answers than A′"**. D vs C: "no evidence of a difference at this size". Expectation partly wrong | shown |
| S6aa | 2026-12-15 | [Are ambiguous requests noticed less often in Indonesian?](studies.md#ambiguous) 40 new EN/ID requests, three models, AI labels | [prereg](prereg-ambiguous.md), [`5e7ee2a`](https://github.com/Julminus/llm-evalkit/commit/5e7ee2a) | [`d53f7b7`](https://github.com/Julminus/llm-evalkit/commit/d53f7b7) (answers) | Pooled EN − ID "noticed" per answer, task as the unit, sign-flip test; per model McNemar with Holm | 69/120 vs 43/120, +0.217 (+0.117 to +0.317), p = 0.0003 (23 tasks vs 5); per model only llama3.1:8b rejected (25 vs 3 of 40) | **"Evidence that ambiguity was noticed more often in English"**, driven by llama3.1:8b. Expectation held in every part | shown |
| S6ab | 2026-12-15 | [Is llama3.1:8b's missed ambiguity in Indonesian just its short replies?](studies.md#ambiguous-2) A complete-reply sentence against a neutral one, 64 new requests | [prereg](prereg-ambiguous-2.md), [`6872ef0`](https://github.com/Julminus/llm-evalkit/commit/6872ef0) | [`9033bf3`](https://github.com/Julminus/llm-evalkit/commit/9033bf3) (answers) | Indonesian noticed, complete-reply sentence vs neutral sentence, exact McNemar | 12 vs 11 of 64 (5 vs 4), +0.016 (−0.078 to +0.109), p = 1.0. Secondary: English bare 35 vs Indonesian with the sentence 12, p < 0.0001 | "No evidence of a difference from a neutral sentence at this size"; combined reading **"not shown: no evidence that asking for a complete reply helps beyond any sentence"**; secondary "a gap remains" | shown |
| S6af | 2026-12-17 | [Does the EN/ID trap gap show up in four models never used here, one whose maker lists Indonesian (aya-expanse:8b)?](studies.md#traps-new-models) S6x's 120 bare traps, second use | [prereg](prereg-traps-3-models.md), [`f2dce2f`](https://github.com/Julminus/llm-evalkit/commit/f2dce2f) | [`3b76d75`](https://github.com/Julminus/llm-evalkit/commit/3b76d75) | Per model, traps right EN vs ID, lenient rule, exact McNemar, Holm across four; secondary: aya-expanse:8b's gap minus the others' mean, bootstrap 95%, with a floor rule | aya-expanse:8b 58 vs 44, p = 0.044; mistral:7b 36 vs 17, p = 0.005; granite3.3:8b 99 vs 30 and phi4-mini:3.8b 103 vs 34, p < 0.0001; all Holm-rejected. Secondary −0.319 (−0.431 to −0.211), aya's English 58 vs the others' mean 79.3 | **"Shown in 4 of 4 new models"**; secondary "smaller", with the registered floor note ("may be a floor, not support"). Expectation mostly wrong | shown |
| S6ag | 2026-12-17 | [Does the EN/ID trap gap persist on the pairs a native speaker marks ok?](prereg-traps-3-id-check.md) S6x's 120 traps, five models' saved answers (S6x's llama3.1:8b, S6af's four), the owner's blind check | [prereg](prereg-traps-3-id-check.md), [`6c75168`](https://github.com/Julminus/llm-evalkit/commit/6c75168) | **registered, not yet run** (waits for the owner's sheet) | Per model, traps right EN vs ID on the pairs marked `ok`, lenient rule, exact McNemar, Holm across five; at least 60 `ok` pairs, else `ok` + `awkward`; 8 planted control pairs left out, the check invalid unless 7 are marked `differs`; secondary: the gap on `differs` pairs minus on `ok` pairs, studentized permutation test | – | – (readings fixed in the prereg, section 3 step 7) | – |
| S6ah | 2026-12-19 | [Does a code cap on the claim check's "wrong" marks catch more flawed answers than the strict scale?](studies.md#judge-strict-4) 24 new tasks, 144 new answers, labels fixed before judging | [prereg](prereg-judge-strict-4.md), step 1 [`a8415e7`](https://github.com/Julminus/llm-evalkit/commit/a8415e7) (before answers), step 2 [`d8485e7`](https://github.com/Julminus/llm-evalkit/commit/d8485e7) (answers and labels, before judging) | [`761f13a`](https://github.com/Julminus/llm-evalkit/commit/761f13a) (judgments) | qwen2.5:14b, faithfulness ≤ 2 on the flawed answers; primary capW (D's score capped at 2 on a claim marked "wrong") vs C, secondary capWU ("unsupported" also caps) vs C; exact McNemar, Holm across two; guard: > 15% of clean answers flagged | capW 68/114 vs C 60/114 (12 vs 4), p = 0.077 (Holm 0.077); clean 4/30 vs 2/30. capWU 83 vs 60 (24 vs 1), Holm p = 3.1 × 10⁻⁶; clean 9/30 | capW: "no evidence of a difference at this size". capWU: **"catches more flawed answers than C but also flags correct answers"**. Expectation partly wrong | shown (both steps) |
| S6aj | 2026-12-20 | [Asked outright to flag an ambiguous request, does llama3.1:8b do it as well in Indonesian?](studies.md#ambiguous-3) An ask sentence vs a neutral one, English and Indonesian (2x2), 64 new requests | [prereg](prereg-ambiguous-3.md), [`94e5cc4`](https://github.com/Julminus/llm-evalkit/commit/94e5cc4) | [`3aacb34`](https://github.com/Julminus/llm-evalkit/commit/3aacb34) (answers) | With the ask sentence, noticed in English vs Indonesian, exact McNemar; Holm across three (also Indonesian ask vs neutral, English ask vs neutral); reading rules fixed in advance (a gap "closed" needs the 95% upper bound under 0.15) | 61 vs 22 of 64 (39 vs 0), +0.609 (+0.484 to +0.734), p = 3.6 × 10⁻¹². Indonesian ask vs neutral 22 vs 7 (18 vs 3), p = 0.0015; English ask vs neutral 61 vs 24 (37 vs 0). Gap change (registered, no verdict): the gap was wider with the ask sentence than with the neutral one, 29 tasks vs 7, p = 0.0003 (uses an English neutral arm the friend sentence may have lowered) | **"The gap remains when asked, though asking helped in Indonesian: more than a default-behaviour gap (consistent with a capability or comprehension limit)"**; expectation of a narrower gap wrong. Post hoc: 11 Indonesian ask replies answered the sentence itself without naming a reading, 9 a bare "which one" question, 7 of those the Claude-written sentence's own last words; its wording untested | too close to call |
| S6ak | 2026-12-20 | [Does that gap replicate on new requests, with a second Indonesian wording and a bare baseline?](studies.md#ambiguous-4) Five arms (EN/ID bare, EN/ID with S6aj's ask sentence, ID with a second wording), 64 new requests | [prereg](prereg-ambiguous-4.md), [`d2d07ed`](https://github.com/Julminus/llm-evalkit/commit/d2d07ed) | [`a58e4ec`](https://github.com/Julminus/llm-evalkit/commit/a58e4ec) (answers) | With S6aj's ask sentence, noticed in English vs Indonesian, exact McNemar; Holm across six (also English ask vs the second wording, empty echoes of the two Indonesian wordings, each ask arm vs bare, the gap change with bare arms as the control); reading rules fixed in advance (0.15 margin, as S6aj) | 54 vs 24 of 64 (32 vs 2), +0.469 (+0.328 to +0.609), p = 6.9 × 10⁻⁸. English ask vs second wording 54 vs 36 (20 vs 2), p = 0.00012. Empty echoes 10 vs 4 (9 vs 3), p = 0.15. Ask vs bare: English 54 vs 40, Indonesian 24 vs 7, both rejected. Gap change: 19 tasks narrower, 16 wider, p = 0.74 | **"Replicated"**; **"the gap persists under the second Indonesian wording"**; combined **"the gap is not one Indonesian wording's: it held on new requests under both"**; **"no evidence of a difference in empty echoes"** (expected fewer); **"no evidence that asking changed the gap"** (expected wider). Tests 4 and 5: **"raised"** in both languages. Post hoc: all 10 of S6aj's sentence's empty echoes are a bare "Maksud saya yang mana"; the second wording's 4 are lists that miss the readings | shown |
| S6al | 2026-12-20 | [Is that gap llama3.1:8b's, or does it show up in other models too?](studies.md#ambiguous-5) S6ak's 64 requests and S6aj's ask sentences, unchanged, in sailor2:8b, aya-expanse:8b, qwen2.5:7b and gemma3:12b (gemma3:12b stopped by the RAM watchdog, dropped as registered); llama3.1:8b's S6ak answers labelled again (descriptive) | [prereg](prereg-ambiguous-5.md), [`9afd271`](https://github.com/Julminus/llm-evalkit/commit/9afd271) | [`df663a3`](https://github.com/Julminus/llm-evalkit/commit/df663a3) (answers) | Per model, with S6aj's ask sentence, noticed in English vs Indonesian, exact McNemar, Holm across the models analysed; S6ak's reading rules (0.15 margin) with a floor note; a study reading on whether the gap points at the suite or at llama3.1:8b | sailor2:8b 52 vs 40 of 64 (14 vs 2), +0.188 (+0.078 to +0.312), p = 0.0042, Holm-rejected; aya-expanse:8b 48 vs 51 (5 vs 8), p = 0.58; qwen2.5:7b 48 vs 47 (8 vs 7), p = 1.0. llama3.1:8b labelled again: 52 vs 24 (32 vs 4) | sailor2:8b **"shown"**; aya-expanse:8b and qwen2.5:7b **"no gap of 0.15 or more with English ahead"** (qwen2.5:7b's "not shown either way" under three of five label variants); **"the gap was shown in 1 of 3 models"**; study reading **"mixed: see the per-model readings"**. Expectation partly wrong (sailor2:8b expected not shown, qwen2.5:7b "shown" or "not shown either way", and every reading the same under the label variants) | shown |
| S6an | 2026-12-21 | [And gemma3:12b, the model S6al's memory watchdog stopped?](studies.md#ambiguous-6) gemma3:12b alone on S6al's 64 requests and two ask arms, same settings and code; llama3.1:8b's S6ak answers labelled again (descriptive) | [prereg](prereg-ambiguous-6.md), [`34d1d3e`](https://github.com/Julminus/llm-evalkit/commit/34d1d3e) | [`59b0f4c`](https://github.com/Julminus/llm-evalkit/commit/59b0f4c) (answers) | With S6aj's ask sentence, noticed in English vs Indonesian, exact McNemar; S6al's family completed: Holm over the four models with S6al's three p as committed (so gemma3:12b is rejected exactly when p < 0.05 / 3); S6al's reading rules; the study reading worked out in advance to stay "mixed" whatever gemma3:12b does | gemma3:12b 56 vs 54 of 64 (3 vs 1), +0.031 (−0.031 to +0.094), p = 0.625, not rejected. llama3.1:8b labelled again: 55 vs 24 (33 vs 2) | gemma3:12b **"no gap of 0.15 or more with English ahead"**; **"the gap was shown in 1 of 4 models"**; study reading **"mixed: see the per-model readings"**. Every expectation held | shown |
| S6ap | 2026-12-21/22 | [Are the five models of S6x and S6af also worse in Indonesian on a reading test translated by people (Belebele)?](studies.md#belebele) 877 questions, 476 passages, the dataset authors' prompts | [prereg](prereg-belebele.md), [`f778e89`](https://github.com/Julminus/llm-evalkit/commit/f778e89) | [`805f086`](https://github.com/Julminus/llm-evalkit/commit/805f086) (answers) | Per model, right in English vs Indonesian, exact sign-flip over passages, Holm across five, 95% bootstrap over passages, a 5-point margin for the names; secondary: the same with the authors' minimal template; a blind check of the rule that reads the letter (95% agreement needed) | English / Indonesian of 877: llama3.1:8b 776 / 505, aya-expanse:8b 787 / 731, mistral:7b 757 / 607, granite3.3:8b 780 / 643, phi4-mini:3.8b 761 / 636, every p < 0.000001. Blind check, primary frame: English 59 of 60, Indonesian 55 of 60; minimal frame 39 and 31 of 60 | **"Shown in 5 of 5 models"**, the same in the minimal frame; the check **missed its bar**, so the reading rule counts as **unreliable** in both frames. Expected 4 of 5: wrong | shown |
| S6aq | 2026-12-22 | [With the answer forced to a letter, are S6ap's five models still worse in Indonesian on Belebele, and are seven models not picked for a gap?](studies.md#belebele-forced) S6ap's 877 questions, Ollama's `format` with a four-letter enum, twelve models, the choices in two orders | [prereg](prereg-belebele-forced.md), [`27c06cd`](https://github.com/Julminus/llm-evalkit/commit/27c06cd) | [`198b5a5`](https://github.com/Julminus/llm-evalkit/commit/198b5a5) (answers) | Per model, right in English vs Indonesian, exact sign-flip over passages, Holm across twelve, 95% bootstrap over passages, S6ap's 5-point margin and names; secondary: the same with every choice moved two places; descriptive: the change of the gap against S6ap's free replies | Of 877, S6ap's five: English 610 to 774, Indonesian 536 to 643, gaps 7.2 to 19.3 points; the seven: English 558 to 819, Indonesian 272 to 745, gaps 6.6 to 32.6; every p < 0.00001. Moved order: the same row in all 11 with a result; qwen2.5:14b's load has no result (the PC went off). Against the free replies: llama3.1:8b's gap smaller, aya-expanse:8b's and granite3.3:8b's larger | A **"S6ap's gap stands with no reading rule involved, in all five models"**; B **"shown in 7 of 7 models that were not picked for a gap"**; qwen2.5:14b: **"dependence on the order was not checked"**. Expected B 5 of 7: wrong | too close to call |

28 registered tests, one prereg file each; 27 run, and S6ag registered but not yet run (it waits for a native speaker's marks). No other registered test was found in the README:
everything else it reports is either descriptive or labelled post hoc.

## Notes

Post hoc notes are given only where the README gives them, and labelled as the README labels
them. "Edited after the results" lists every commit after the registration that changed a
prereg file, the results commit included; none of them changed a registered method, outcome
or verdict rule, though one (S6z's `017878b`) set a guard threshold the registration had left
open (most say so in the file; `bd4432b` and `b6069f3` don't, and their diffs
show it).

- **S6d.** The pre-registered "fresh load" held "only at the start of (a) and of each batch"
  (README): the judgments came from three sittings after a memory watchdog stopped the first. The
  faithfulness lead weakened later in S6n (−0.41, −0.93 to +0.04, on isolated judgments).
- **S6e.** Judged again cleanly after S6f found six mid-run judge reloads: sailor2 minus qwen
  +0.37 / +0.17 / +0.08 / −0.08, every interval including 0; the expectation's first part
  still holds on two dimensions and the third still fails (README).
- **S6f.** Addendum `984b975`, before any condition finished: the prompt cache found, the
  conditions moved to private servers (cache capped at 2 GB, or off: E1, E2, EB). Post hoc
  (README, hedged as "most likely"; no logits were compared): the shared start a prompt has
  with the one before it explains the order effect.
- **S6g.** Edited after the results: an erratum (`b90ce2a`, reworded in `236da36`) says the
  drift came from the runner measurement on the everyday suite, not S6b; method and
  expectation unchanged.
- **S6k.** Edited after the results (`9b9ed5e`): an erratum, the premise about shared starts
  was wrong in detail. Post hoc (README): the shared start did change on 7 cases (4 isolated);
  no answer moved. The results file's R-IR, O1-IR and W1-H2 comparisons were not planned (the
  prereg's erratum says so).
- **S6l.** Edited after the results: an erratum on `pairwise`'s request order (`59bf047`) and a
  note that the CLI now isolates by default (`b6069f3`). "Also seen, not planned" (README):
  with the cache on, `pairwise`'s H1 matched O1 on 65 of 80 replies even on a fresh load.
- **S6n.** Addendum `cda27a6`, before any answer: the primary's baseline holds the other
  judge's family, so a llama-only contrast was added (secondary). Departure: gemma3:4b's
  `id-price-change` failed in all three runs, and the answer step was replaced in `1db0ca0`
  so the other 39 answers were kept (README).
- **S6o.** Post hoc (README): counting 13 answers that state the right value off the
  `Answer:` line gives llama3.1:8b 20/30 vs 13/30 and a pooled +0.10 (+0.02 to +0.18,
  p = 0.03); that became S6p's hypothesis. The ambiguous-request reading was post hoc
  (became S6aa). The pre-registered local-knowledge reading: 26 of 48 answers with a wrong or
  invented fact (Claude's reading). Edited after the results: a local path replaced by a
  placeholder (`6ce555e`) and post-run analysis changes disclosed (`9987cd8`).
- **S6p.** Post hoc (README): counting 4 Indonesian answers right by reading gives 31 vs 20,
  p = 0.003. Edited after the results: the results commit `d38f2a4` added a note on the post hoc
  `BY_READING` re-count ("no change to the method"), and `bd4432b` corrected one count (8 to 7 boxed right
  answers in S6o) and a timing note.
- **S6s.** Post hoc (README): many Indonesian misses are a bare `Jawaban: <number>`
  (qwen2.5:3b 17 vs 0 in English). Under the strict rule qwen2.5:3b's gap survives Holm (a
  side result, not the decision). Edited after the results: a timing note (`ffcfc26`) and
  analysis edits that change no number (`ed79c27`, which also changed the note's clock offset
  from 80 s to 85 s).
- **S6t.** Post hoc (README): gemma3:12b caught 13 of 26 where qwen2.5:14b caught 4
  (p = 0.004), confounded with family. Edited after the results: a timing note with an "analysis edits after the data" paragraph (`2ee3606`)
  and an erratum (`d87b0e4`): condition B mostly repeated facts the criteria already gave.
- **S6u.** Post hoc (README): a Newcombe interval of +1.5 to +42 points just excludes zero
  where the registered exact test does not: "a reason to re-test, not evidence of a gain".
  That re-test is S6y.
- **S6v.** Post hoc (README): on the 27 tasks where S6p gave an Indonesian answer, 16 right
  before and after (p = 1.0); answers stated rose from 27 to 37 (p = 0.013).
- **S6w.** Registered secondary, uncorrected for multiple tests (README): under the strict
  rule the gap's change was +0.325 (+0.10 to +0.525, sign-flip p = 0.01). Post hoc: on every
  Indonesian count the neutral arm sits between S6p and the working arm.
- **S6x.** The verdict rests on one test at p = 0.026. It weakens to p = 0.090 without the
  26 tasks with a cut reply (a registered check) and to p = 0.11 when Claude's post hoc
  reading counts unlabelled right answers. Pooled with S6w's 40 tasks (descriptive): 80 vs 62
  of 160, p = 0.033.
- **S6y.** Registered in two steps (see the order table). Post hoc (README): in 31 of the 36
  answers caught only under C, the default-scale rationale already named the error and scored
  it 3; a default scale flagged at ≤ 3 catches 59 but flags 9 of 35 clean answers. Edited
  after the results: a timing note with an "analysis edits after the data" paragraph (`84c499b`) and errata (`c808555`): three fact-sheet
  details wrong or incomplete, none changing a label as far as the review found.
- **S6z.** Post hoc (README): in at least 29 of the 36 flawed answers D scored 5, the error is
  in D's own claims list marked "supported". Edited after the results: a timing note with an "analysis edits after the data" paragraph
  (`2cc1b21`) and errata (`017878b`, `9149c74`); "every verdict outcome" unchanged. `017878b`
  also set, after the run, a threshold section 3 had left open (the guard on the agreed-labels
  subset trips at 5 or more of its 32 clean answers) and changed the code's wording for a
  rejected 1a (1a was not rejected).
- **S6aa.** Post hoc (README): without llama3.1:8b, +0.05 (−0.062 to +0.175), p = 0.55;
  llama3.1:8b's Indonesian replies are mostly one line (34 of 40). Labels are two Claude
  instances' (kappa 0.99), not a person's.
- **S6ab.** Post hoc (README): power at a gap of 0.10 was only about 0.35-0.48. Edited after
  the results (`c3b89a4`, `069795f`): errata. The bootstrap seed was 11, not the 0 the prereg
  says (no verdict depends on the interval); the power note's direction was wrong; the
  labelling briefs had which-half lines added.
- **S6ah.** Registered in two steps, as S6y. Gap A and B in the table run to the next commit;
  the runs themselves started later than the pushes by more than the 300 s rule: the answer
  step about 5 min 21-31 s after step 1's push and the judge step about 5 min 26-36 s after step
  2's (PC log times against GitHub's activity API, with a measured 89-99 s clock offset; the
  session waited on purpose). A fresh reviewer read the prereg and script before step 1; its
  two medium findings were fixed in that commit. The cap is computed in code from D's saved
  replies. Post hoc (README): a reviewer's reading of the 13 answers the cap added to D's own
  catches (10 on a labelled error, 3 on a claim that is not wrong). Edited after the results:
  an "After the run" section appended (`a8e3efe`, `65d303b`) with the timing of step 2, analysis
  edits that change no number and the reviews; the text above it unchanged.
- **S6af.** A fresh Claude reviewer read the prereg and script before the registration
  commit; its fixes are in that commit. aya-expanse:8b's rejection is at Holm's last step
  (p = 0.044) and becomes p = 0.13 without the 21 tasks with a cut reply (a registered
  descriptive check). Post hoc (README): phi4-mini:3.8b uses the Malay "Jawapan" in 41
  Indonesian replies (36 as a "Jawapan:" label), which no rule reads (counting it: 103 vs
  46); Claude's reading of the several-number answer lines finds 7 right-scored lines whose
  stated answer is wrong (mistral:7b Indonesian 17 to 11); no reading changes. With five of
  five models worse in Indonesian on this suite, the gap points at the Claude-written suite
  as much as at the models (the prereg's wording; no native speaker has checked it). Order:
  the answer step began about 40 s after the prereg's push (43 s by the PC's own clock, where
  git recorded the accepted push at 08:14:35; 39 s against GitHub's activity API with the
  93 s correction), under this page's 300 s, so the start of answering is too close to call
  from timestamps; the table
  below measures the results commit, which came about 26 minutes after the answer step began.

- **S6ag.** Registered, not yet run: the data is a native speaker's marks on the 120
  Indonesian trap versions, made on an offline page that shows no model's answers or results
  (`scripts/make_traps_id_check.py`); the answers it re-scores already exist (S6x, S6af), so
  what has to come after the registration is the sheet, and the check that the sheet came
  later is its commit against this registration. Not in the order table until it runs.
- **S6aj.** A fresh reviewer checked the suite before the registration (41 findings, acted on in
  the registration commit; its report, `results/ambiguous-3/suite-check.md`, committed after the
  run). Post hoc (README): the 11 Indonesian ask replies that answer the sentence itself without
  naming a reading (9 a bare "which one" question, 7 of those the sentence's own last words) and the variant counting them as
  "yes" (33 against 61, the gap stays); the English neutral sentence drawing a reply to the
  friend in 59 of 64 English answers; the ratio view of the gap change; the worst case over all
  256 settings of eight inconsistent label calls (every one keeps the reading). Edited after the
  results: an "Amendments after the run" section appended to the prereg (`dfb4412`: the registered
  "counts per group" added to the summary, the suite header's wrong length remark, the p
  formatting, the suite check's report as the source for section 8's counts); the text above it
  unchanged.

- **S6ak.** A fresh reviewer checked the suite before the registration (24 findings, acted on
  in the registration commit, its report committed with it as `results/ambiguous-4/suite-check.md`;
  it also replaced the draft of the second Indonesian wording). The answer step started 398 s
  after the registration commit, after a deliberate wait and a check that the commit was on
  `origin/main` (the PC's clock was within about 10 s of GitHub's). Post hoc (README): the kinds of
  empty echo (S6aj's sentence: 10 bare "Maksud saya yang mana"; the second wording: 4 lists that
  miss the readings). Edited after the results: an "Amendments after the run" section appended
  to the prereg (`fb7ad24`: tests 4 and 5's registered "raised" strings added to the summary,
  the unrounded p stored outside the family); the text above it unchanged.

- **S6al.** Two fresh reviewers read the prereg and script before the registration commit;
  their fixes are in that commit. The answer step started 372 s after the push, after a check in
  code that the commit was on `origin/main` (the PC's clock about 13 s ahead of GitHub's). The
  RAM watchdog stopped the run during gemma3:12b's second arm, a registered stop: gemma3:12b is
  not analysed. Post hoc (README): aya-expanse:8b and qwen2.5:7b noticing in Indonesian at about
  their English rate, the adjudication's direction on the English disagreements, and the
  counting, "depends" and measure groups. Edited after the results: an "Amendments after the
  run" section appended to the prereg (`c768497`: the part-way stop, the run record rebuilt by
  hand, the packet size, the large-file hook; `9d199b7` and `58b8e97`: the review fixes, the
  second extending a sentence of the first); the text above it unchanged.

- **S6an.** Two fresh reviewers read the prereg, script and tests before the registration
  commit; their fixes are in that commit. The study reading ("mixed") was worked out in the
  prereg from S6al's committed p before any answer, so the run could change only gemma3:12b's
  own reading and the count. The answer step was launched 401 s after the push returned (the PC's
  clock about 7 s ahead of GitHub's), after a check in code that the commit was on the local
  `origin/main`; GitHub had created the registration's CI run about 393 s before its run record starts (400 s by the two clocks as read). Post hoc (README): gemma3:12b in S6al's counting, "depends" and measure groups.
  Edited after the results: an "After the run" section appended to the prereg; the text above it
  unchanged.

- **S6ap.** A fresh reviewer read the prereg, script and tests three times before the registration
  commit; the fixes are in that commit (the prereg's section 9 describes the first two looks; the
  third found nothing to fix). A smoke test on 23
  questions kept out of the sample came before the registration (the prereg says what was seen).
  The answer step started about 1,900 s after GitHub created the registration's CI run, once that run was green. The
  blind check missed its registered bar (Indonesian 55 of 60 in the primary frame), so the README
  calls the reading rule unreliable where it gives the results. Post hoc (README): every unreadable reply counted
  against the gap; bare-letter replies; misread replies and the split of the blind check. Edited after the results: an "After the run" section appended
  to the prereg; the text above it unchanged. After the registration the script got the two post hoc counts, nothing else.

- **S6aq.** A fresh reviewer read the prereg, script and tests before the registration commit, and
  again after the fixes; both rounds' fixes are in that commit (the prereg's section 10). A smoke test on
  S6ap's 23 kept-out questions came before it (section 7 says what was seen). The registration is on a
  branch, so it has no CI run; GitHub's activity log has its push at 19:46:41 UTC, and the answer step
  started 6 s later by the PC's clock, after the script checked that HEAD was on a remote branch (below).
  The PC was switched off during the last load, which has no result as section 4.3 says; the answers were
  committed and scored three days later on another PC. Edited after the results: an "After the run"
  section appended to the prereg; the text above it unchanged. After the registration the script was
  not changed.

## How the order was checked

For each registration commit: its committer time; the first GitHub Actions run whose head
commit contains it (run id, created time in UTC, by GitHub's clock); the first commit holding
the results it registers, and that commit's first run. **Gap A** = results commit minus
registration commit, both committer times on the PC's clock. **Gap B** = results commit
(committer time, PC clock) minus the registration's first CI run (GitHub clock); the PC's clock
was behind up to 2026-12-19, so for those rows the true gap B is about 76 to 99 s larger than shown; from 2026-12-20 it was within about 15 s, ahead by about 13 s for S6al, 7 s for S6an, so those gaps are 7 to 13 s smaller (S6ap: within 15 s). In every row the registration
commit is an ancestor of the results commit on `main`, and every registration commit but S6aq's (below) is the
head commit of its own CI run, so it was pushed on its own, not in the same push as its
results (whose first run is always a later one). For three of the four close cases, GitHub's events API
logs the push 1 to 2 s before the CI run where it still lists it (S6g, S6s, S6v). Reading: **shown** if both gaps are at
least 300 s; **too close to call** if either is under 300 s (but positive); **results first**
if either is negative. Times are UTC+7 for commits and UTC for CI runs.

| Test | Registration commit (committer) | Its first CI run (created, UTC) | Results commit (committer) | Its first CI run | Gap A | Gap B | Reading |
|---|---|---|---|---|---|---|---|
| S6d | `0733bb0` 2026-12-11 22:18:00 | 48812213487, 15:19:31 | `b1e6704` 22:28:31 | 48814215934, 15:30:02 | 631 s | 540 s | shown |
| S6e | `2b885aa` 2026-12-11 23:20:15 | 48824071506, 16:21:46 | `6a0f6c3` 2026-12-12 00:28:16 | 48836879349, 17:29:47 | 4,081 s | 3,990 s | shown |
| S6f | `7a20131` 2026-12-12 00:38:42 | 48838826967, 17:40:12 | `1f4b925` 01:47:13 | 48851393436, 18:48:45 | 4,111 s | 4,021 s | shown |
| S6f addendum | `984b975` 2026-12-12 00:46:13 | 48840193933, 17:47:43 | `1f4b925` 01:47:13 | 48851393436, 18:48:45 | 3,660 s | 3,570 s | shown |
| S6g | `5fdd082` 2026-12-12 02:17:36 | 48856880494, 19:19:06 | `b90ce2a` 02:22:23 | 48857740320, 19:23:52 | 287 s | 197 s | too close to call |
| S6k | `ecf3d5b` 2026-12-13 00:18:44 | 49003129633, 17:20:31 | `211ebe4` 00:26:46 | 49004109817, 17:30:03 | 482 s | 375 s | shown |
| S6l | `ef2d8fa` 2026-12-13 01:29:42 | 49010435042, 18:31:12 | `d212a25` 02:01:34 | 49013712666, 19:03:08 | 1,912 s | 1,822 s | shown |
| S6n | `ef75b48` 2026-12-13 03:26:31 | 49022393170, 20:28:01 | `1db0ca0` 03:48:51 | 49024659644, 20:50:23 | 1,340 s | 1,250 s | shown |
| S6n addendum | `cda27a6` 2026-12-13 03:28:31 | 49022589945, 20:30:01 | `1db0ca0` 03:48:51 | 49024659644, 20:50:23 | 1,220 s | 1,130 s | shown |
| S6o | `90480cc` 2026-12-13 23:34:52 | 49135114313, 16:36:27 | `3f57e2e` 23:58:14 | 49137658872, 17:00:41 | 1,402 s | 1,307 s | shown |
| S6p | `25ec450` 2026-12-14 00:29:52 | 49140952783, 17:31:23 | `d38f2a4` 00:41:13 | 49142157035, 17:42:44 | 681 s | 590 s | shown |
| S6s | `5a439eb` 2026-12-14 02:04:50 | 49151037706, 19:06:20 | `557c46f` 02:10:33 | 49151657017, 19:12:04 | 343 s | 253 s | too close to call |
| S6t | `0820783` 2026-12-14 03:04:37 | 49157406104, 20:06:08 | `ec5544b` 03:13:31 | 49158343764, 20:15:02 | 534 s | 443 s | shown |
| S6u | `fa72bab` 2026-12-14 03:31:59 | 49160350192, 20:33:30 | `545b555` 03:43:11 | 49161682062, 20:46:02 | 672 s | 581 s | shown |
| S6v | `7a8b5e6` 2026-12-14 10:37:51 | 49206822449, 03:39:22 | `4b9ddda` 10:43:46 | 49207500718, 03:45:16 | 355 s | 264 s | too close to call |
| S6w | `2e6dbcf` 2026-12-14 11:07:07 | 49210169185, 04:08:38 | `404dddb` 11:12:30 | 49210811397, 04:14:00 | 323 s | 232 s | too close to call |
| S6x | `906b6a5` 2026-12-14 22:06:54 | 49317718044, 15:08:25 | `fc17beb` 22:37:05 | 49325589241, 15:44:26 | 1,811 s | 1,720 s | shown |
| S6y step 1 (before answers) | `4b16a5d` 2026-12-14 23:26:34 | 49335105604, 16:28:07 | `63d30fd` 23:48:35 (answers + labels) | 49339903532, 16:50:05 | 1,321 s | 1,228 s | shown |
| S6y step 2 (before judging) | `63d30fd` 2026-12-14 23:48:35 | 49339903532, 16:50:05 | `c338e0e` 2026-12-15 00:14:37 | 49345506599, 17:16:11 | 1,562 s | 1,472 s | shown |
| S6z | `7e41158` 2026-12-15 01:12:41 | 49357634437, 18:14:13 | `2cc1b21` 01:46:41 | 49365850318, 18:54:08 | 2,040 s | 1,948 s | shown |
| S6aa | `5e7ee2a` 2026-12-15 02:42:05 | 49376054496, 19:43:37 | `d53f7b7` 02:55:33 | 49378761179, 19:57:04 | 808 s | 716 s | shown |
| S6ab | `6872ef0` 2026-12-15 08:52:39 | 49442210046, 01:54:10 | `9033bf3` 09:03:17 | 49443743941, 02:05:03 | 638 s | 547 s | shown |
| S6af | `f2dce2f` 2026-12-17 08:14:31 | 49949082739, 01:16:15 | `3b76d75` 08:41:11 | 49953017676, 01:42:54 | 1,600 s | 1,496 s | shown |
| S6ah step 1 (before answers) | `a8415e7` 2026-12-19 01:37:32 | 50362801282, 18:39:22 | `d8485e7` 02:02:07 (answers + labels) | 50367229236, 19:03:54 | 1,475 s | 1,365 s | shown |
| S6ah step 2 (before judging) | `d8485e7` 2026-12-19 02:02:07 | 50367229236, 19:03:54 | `761f13a` 02:25:25 | 50371494364, 19:27:24 | 1,398 s | 1,291 s | shown |
| S6aj | `94e5cc4` 2026-12-20 04:52:02 | 50544308350, 21:52:13 | `3aacb34` 04:57:00 | 50544772429, 21:57:05 | 298 s | 287 s | too close to call |
| S6ak | `d2d07ed` 2026-12-20 06:55:40 | 50556398840, 23:55:46 | `a58e4ec` 07:08:25 | 50557605414, 00:08:30 | 765 s | 759 s | shown |
| S6al | `9afd271` 2026-12-20 09:16:09 | 50569410475, 02:16:15 | `df663a3` 09:39:35 | 50571502981, 02:39:40 | 1,406 s | 1,400 s | shown |
| S6an | `34d1d3e` 2026-12-21 05:41:14 | 50689992824, 22:41:20 | `59b0f4c` 05:55:49 | 50691459857, 22:55:54 | 875 s | 869 s | shown |
| S6ap | `f778e89` 2026-12-21 22:58:18 | 50840227448, 15:58:26 | `805f086` 2026-12-22 01:00:44 | 50864245401, 18:00:50 | 7,346 s | 7,338 s | shown |
| S6aq | `27c06cd` 2026-12-22 02:46:32 | none (a branch); GitHub's push record 19:46:41 | `198b5a5` 2026-12-25 01:16:44; the answer step started 2026-12-22 02:46:47 | – | 15 s to the answer step | 6 s to the answer step | too close to call |

For S6t, S6u, S6y, S6z, S6aa, S6ab, S6ah, S6aj, S6ak, S6al, S6an and S6ap the results folder was first touched by the
registration commit itself, which added only inputs fixed in advance (a suite variant, the
power table, the labelling brief; for S6aj and S6ak also the suite's draft before its check, for S6ak also the check's report); the table uses the first commit with answers or judgments.
For S6aa and S6ab that is the answers commit; the scored results followed 14 and 9 minutes
later (`143eee0`, `4ad7259`).

**Where the order can't be shown from timestamps.** Six tests: S6g, S6s, S6v, S6w, S6aj and S6aq
(the last two below). In the first four, the results were committed 4 min 47 s to 5 min 55 s after the registration commit by
the PC's clock, and under 5 minutes after GitHub created the registration's CI run (by mixed clocks).
Nothing shows the results came first (every gap is positive, and every registration commit is
an ancestor of its results), but the margin is inside what this page treats as clock error.
For three of them the README records the run's own start, by the PC's clock: the push of
`5a439eb` was accepted 17 s before S6s's answer step started; `7a8b5e6`'s push finished 42 s
before S6v's; and for S6w the first model load began 24 s after GitHub created `2e6dbcf`'s CI
run, by GitHub's clock after the PC's offset is added. Those are the author's records, not
something git shows. S6g has no recorded start time. Separately, two things no timestamp can
check: that the post hoc analyses were in fact chosen after the data (the README says so per
item), and, for S6o, that Claude's local-knowledge reading was done before looking at the
judge's scores (it is committed in the same results commit).

**S6aj** (2026-12-20): answers committed 298 s after the registration commit and 287 s after GitHub created its CI run. That night the PC's clock was within about 10 s of GitHub's (api.github.com `Date` header), not behind, so the gaps need no offset. The README records the push of `94e5cc4` returning at 04:52:12 and the answer step starting at 04:52:30 by the PC's clock, run one after the other in one shell (the author's record); the committed `en-ask/answers-meta.json` dates the first arm's start 21:52:31 UTC by the PC's clock, 18 s after GitHub created the registration's CI run.

**S6aq** (2026-12-22): the registration was pushed to a branch (CI runs only on `main` and pull
requests), so its row uses GitHub's activity log for the push (19:46:41 UTC) and the run record for the
answer step's start (19:46:47 UTC by the PC's clock, `answers-run.json`), not a results commit: the PC
was switched off after the run, and the answers were committed three days later. 6 s is inside the clock
error this page allows (the PC was within about 15 s of GitHub's clock earlier that night, S6ap), so it
is too close to call from timestamps. The script would not start unless `git branch -r --contains HEAD`
was non-empty, which a push sets only once GitHub has accepted it; that is the script's check, not
something a timestamp shows.

No test was found with its results committed before its registration.
