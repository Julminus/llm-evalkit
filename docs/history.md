# History: releases, build log and next steps

What changed since v0.1.0, how each session was run and reviewed, and the full list of next steps
with what came of each. The [README](../README.md) has the short versions. "Results" means the
measurements in [`studies.md`](studies.md); session ids (S6d ...) are the build log's.

> **Marking the Indonesian traps for [S6ag](prereg-traps-3-id-check.md), or labelling the benchmark
> answers?** This page gives results for both. Don't read it before your finished sheet is saved.

## What's new in v0.2.1

[v0.2.1](https://github.com/Julminus/llm-evalkit/releases/tag/v0.2.1) (2026-12-27) is bug fixes. Empty
answers no longer pass checks, a request that failed behind a router is no longer graded as the model's
answer, `report` and `compare` say when a run didn't finish, and a Windows hang and a few crashes are
gone. Some phrase, word and sentence checks can change their verdict: see "Upgrading" in the release
notes. The bootstrap intervals are computed faster, with the same draws.

<a id="updates-since-v010"></a>
## What's new in v0.2.0

[v0.2.0](https://github.com/Julminus/llm-evalkit/releases/tag/v0.2.0) (2026-12-22) adds, since v0.1.0
(2026-11-20): `--isolate`, now on by default for an `ollama:` judge; a scorecard by tag and a file for
a person's verdicts in `evalkit report`; two opt-in faithfulness options in a case's rubric; the
Ollama build and weights digest in manifests; an Indonesian audit suite; and the studies in [`studies.md`](studies.md). An
Ollama judge's scores, some word and sentence counts and `--run-id` can behave differently from
v0.1.0: see "Upgrading" in the release notes.

v0.1.0 had all six planned stages: the test-suite format, the deterministic checks, model
providers with an async runner, a response cache and run logs, an LLM judge that scores
responses 1–5 against a rubric and tags failure modes, tools that measure how far to trust it
(agreement with labels or another judge, self-consistency, position bias), HTML/Markdown reports
with run-to-run diffs, and a 40-case EN/ID benchmark run on two local models. Still missing:
labels made by a person (see the [README](../README.md) and [What's next](#whats-next)). One line each for what came
after v0.1.0 (the numbers, caveats and tests are in the linked sections; the new suites and AI labels are
Claude's, not yet checked by a person):

<details>
<summary>21 lines, oldest first (click to open)</summary>

- [An Indonesian audit suite](studies.md#the-indonesian-audit-suite) for chatbots, with a [sample audit](sample-audit/report.md) of two local models (human review pending)
- 2026-12-11: [a third model family](studies.md#added-2026-12-11), gemma3:12b, and [a judge from another family](studies.md#cross-family-judge), pre-registered
- 2026-12-12, each pre-registered: [Sailor2-8B against its own base](studies.md#sailor2); [why the judge changes its mind on identical answers](studies.md#judge-order) (fix: `evalkit judge --isolate`); [why a warm server's answers drift](studies.md#answer-drift)
- 2026-12-13: [30 traps per language](studies.md#more-traps), pre-registered: no evidence of an English/Indonesian gap
- 2026-12-14: [40 new traps](studies.md#traps-lenient), pre-registered: llama3.1:8b worse in Indonesian under a lenient answer rule (p = 0.0003); the other two models not
- 2026-12-14: [asking llama3.1:8b for the working](studies.md#traps-working), pre-registered: no clear answer (Indonesian 16 to 22 of 40, p = 0.21)
- 2026-12-14: [against a neutral sentence](studies.md#traps-neutral) (the control arm), pre-registered: the working sentence's lead unclear (22 against 20 of 40, p = 0.81)
- 2026-12-14: [the same on 120 new traps](studies.md#traps-larger), pre-registered: working beat neutral in Indonesian (58 against 42 of 120, p = 0.026; not robust); bare prompts again worse in Indonesian
- 2026-12-15: [the stricter faithfulness scale on new answers](studies.md#judge-strict-2), pre-registered: the judge caught 49 of 109 flawed answers, against 14 with the default scale (3 of 35 correct answers flagged, against 1)
- 2026-12-15: [a rewording control and a claim check](studies.md#judge-strict-3), pre-registered: the strict scale's gain is more than a rewording gives (49 vs 13); a claim check first caught 41, not more
- 2026-12-15: [ambiguous requests](studies.md#ambiguous), pre-registered: noticed less often in Indonesian (43 against 69 of 120 answers), almost all from llama3.1:8b
- 2026-12-15: [asking llama3.1:8b for a complete reply](studies.md#ambiguous-2), pre-registered: no evidence it beats a neutral sentence (12 against 11 of 64)
- 2026-12-17: [the trap gap in four models never used here](studies.md#traps-new-models), pre-registered: all four worse in Indonesian on [the 120 traps of 2026-12-14](studies.md#traps-larger), aya-expanse:8b (whose maker lists Indonesian) included; its gap is the smallest, but its English is weak too (58 of 120)
- 2026-12-17: [a native speaker's check of those 120 Indonesian versions](prereg-traps-3-id-check.md), pre-registered (commit `6c75168`) with an offline review page: registered, not yet run (it waits for the owner's marks)
- 2026-12-19: [a code cap on the claim check's "wrong" marks](studies.md#judge-strict-4), pre-registered on 24 new tasks and 144 new answers: 68 against the strict scale's 60 of 114 flawed answers, no evidence of a difference at this size (p = 0.077); capping on "unsupported" too caught 83 but flagged 9 of 30 correct answers
- 2026-12-20: [asking llama3.1:8b outright to flag ambiguity](studies.md#ambiguous-3), pre-registered: it does in English (61 of 64) far more than in Indonesian (22), and with the ask sentence the gap, counted per task, was wider than with a neutral one (that widening did not replicate against the request alone, next line)
- 2026-12-20: [the same on 64 new requests, with a second Indonesian wording and arms with the request alone](studies.md#ambiguous-4), pre-registered: replicated (54 against 24 of 64) and the gap persists under the second wording (54 against 36); against the request alone, no evidence that asking changed the gap
- 2026-12-20: [those 64 requests in three other models](studies.md#ambiguous-5), pre-registered: the asked-outright gap was shown in sailor2:8b (52 against 40 of 64); aya-expanse:8b and qwen2.5:7b had no English-ahead gap of 0.15 or more by a one-sided bound (qwen2.5:7b's not robust to the labels); study reading "mixed"; gemma3:12b stopped by the memory watchdog (run on its own the next day, next line)
- 2026-12-21: [gemma3:12b on the same requests](studies.md#ambiguous-6), pre-registered: no English-ahead gap of 0.15 or more by a one-sided bound (56 against 54 of 64), so the gap was shown in 1 of 4 models; the study reading stays "mixed", as worked out before the run
- 2026-12-22: [the five trap models on Belebele](studies.md#belebele), a public reading test translated by people, pre-registered: all five worse in Indonesian (6 to 31 points of accuracy), under both of the dataset authors' prompts; the rule that reads the letter from a reply failed its registered check under both, so it counts as unreliable
- 2026-12-25: [Belebele again with the answer forced to a letter](studies.md#belebele-forced), and seven more models, pre-registered (answers 2026-12-22): all five of S6ap's models still worse in Indonesian with no reading rule involved, and all seven models not picked for a gap too (6.6 to 32.6 points); the same with the choices moved, except qwen2.5:14b, whose second pass has no result

</details>

## How this was built

[Claude Code](https://claude.com/claude-code), Anthropic's coding agent running Claude Opus,
wrote this repository in six sessions, each one stage of a written plan (the plan is not in
the repository), and three later sessions added this section (then in the README), the Indonesian audit suite and the sample audit
(numbered S30 to S32 in the plan, which also numbers sessions for other projects); on
2026-12-11 three more added a third model family to the benchmark, recorded the Ollama
build in manifests, and measured a judge from another family; on the night of 2026-12-11/12 three more compared
Sailor2-8B with its base, traced why the judge changes its mind (adding `evalkit judge
--isolate`), and tested the warm-server answer drift. The next morning that session's
hourly auto-resume added `--isolate` to `run`, `consistency` and `pairwise`. From the night of
2026-12-12/13 to the evening of 2026-12-15, agents started by overnight sessions did the 22
pieces in the table's last rows, among them isolated judging on a live server (the default for Ollama
judges from 2026-12-13), the sample audit judged again, two models per family to test the
judges for self-preference, new trap, local-knowledge and ambiguous suites with pre-registered
tests on them, a stricter faithfulness scale and a claim check, and a whole-repo audit with its
fixes. Every
commit these sessions and agents made carries
a `Co-Authored-By: Claude Opus 5.5` trailer and was made under the repository owner's git
identity. Dates and times are UTC+7, as in the commit history. The commits and CI runs can be
checked here; the review rounds, how each session was started and the local checks come from
the build log, which isn't public.

| Session | Stage | Commits | Run as | Review rounds |
|---|---|---|---|---|
| S1 | Suite schema, deterministic checks, CLI | 2026-11-16, 16:16 to 23:13: 36 for S1, S2, their review and the first push's CI fix | interactive session | 4, for S1 and S2 together |
| S2 | Providers, runner, cache, run logs | (with S1) | interactive session | (with S1) |
| S3 | LLM judge, failure taxonomy | 2026-11-17: 36 | scheduled run, 01:00 | 6 |
| S4 | Judge reliability | 2026-11-18: 20 | scheduled run, 01:00, stopped after about a quarter of an hour with its code uncommitted; an interactive session from 02:43 finished it | 5 |
| S5 | Reports, `compare`, CI | 2026-11-19: 25 | scheduled run, 01:00 | 3 |
| S6 | Benchmark, these results, v0.1.0 | 2026-11-20: 21 | scheduled run, 01:00 | 7 |
| S30 | This section; "I" for Claude's work removed | 2026-11-28: 4 | the session script, started at 08:11 after the 01:00 scheduled run stopped on a usage limit | 2 |
| S31 | The Indonesian audit suite, two counting fixes in the checks | 2026-11-29: 19 | scheduled run, 01:00 | 8 |
| S32 | The sample audit: measurement, report, verbatim quotes in reports | 2026-11-30: 16 | scheduled run, 01:00 | 5 |
| - | A third model family on the benchmark (gemma3:12b), `measure_benchmark.py --models` | 2026-12-11: 5 | an agent started by an overnight session, from 02:00 | 2 |
| - | The Ollama build and weights digest in run and judge manifests | 2026-12-11: 2 | an overnight session started by hand, from 21:20 | 1 |
| - | A judge from another family (gemma3:12b), pre-registered first, `measure_crossjudge.py` | 2026-12-11: 6 | the same session, from 22:18 | 1 |
| - | Sailor2-8B against its base, pre-registered first, `measure_gap.py` | 2026-12-11: 1, 2026-12-12: 3 | the same session, from 23:20 | 2 |
| - | Why the judge changes its mind (nine conditions, pre-registered), `measure_judge_order.py`, `evalkit judge --isolate` | 2026-12-12: 8 | the same session, resumed by its scheduled prompt, from 00:40 | 3 |
| - | The warm-server answer drift, pre-registered, `measure_answer_drift.py`; a consistency audit of the README | 2026-12-12: 4 | the same, from 02:15 | 2 |
| - | `--isolate` for `run`, `consistency` and `pairwise` (S6h), tested offline only | 2026-12-12: 1 | that session's hourly auto-resume, from 08:25 | 1 |
| - | The internal-code check in all 54 audit cases; the saved answers re-scored without a model, the sample audit's checks rebuilt | 2026-12-12: 2 | an agent started by an overnight session | 1 |
| - | The sample audit judged again with those checks (and with S32's suite, to separate the server's effect), `measure_audit.py --rejudge` and `--compare` | 2026-12-13: 5 | another agent of that session | 2 |
| - | Whether answers depend on the request before them with the cache off, and `run --isolate` on a live server (pre-registered), `measure_answer_order.py` | 2026-12-13: 5 | an agent started by an overnight session | 2 |
| - | `consistency` and `pairwise` with `--isolate` on a live server (S6l, pre-registered), `measure_isolate_live.py` | 2026-12-13: 5 | an agent started by an overnight session | 2 |
| - | Ollama judges isolated by default (S6m), then `isolate_from_default` in judge, `consistency` and `pairwise` manifests | 2026-12-13: 7 | an agent started by an overnight session | 2, then at least 1 for `isolate_from_default` (the review's fixes are `8e99fd1`; the build log doesn't give the count) |
| - | Two models per family, judged by both judges with `--isolate` (S6n, pre-registered), `measure_family.py` | 2026-12-13: 6 | an agent started by an overnight session | 2 |
| - | 30 traps per language, local-knowledge and ambiguous tasks (pre-registered), `measure_traps.py` | 2026-12-13: 3, 2026-12-14: 3 (the review fixes and the test count) | an agent started by an overnight session | 2, after a fact check of the suite |
| - | 40 new traps, a lenient answer rule, the post hoc llama3.1:8b gap tested (pre-registered), `measure_traps_2.py` | 2026-12-14: 5 | an agent started by an overnight session | 2, after two fact checks of the suite |
| - | A whole-repo audit (S6q): deep JSON, URL credentials, the fence pattern, run ids, config errors | 2026-12-14: 9 | an agent started by an overnight session | 1 |
| - | The audit's leftovers (S6r): fsync before rename, errors inside a 200, device-name run ids | 2026-12-14: 6 | an agent started by an overnight session | 2 |
| - | S6p's trap gap in three smaller models (S6s, pre-registered), `measure_traps_2_small.py` | 2026-12-14: 6 | an agent started by an overnight session | 2 |
| - | The judge given each task's checked facts (S6t, pre-registered), `measure_judge_ref.py` | 2026-12-14: 5 | an agent started by an overnight session | 2 |
| - | A stricter faithfulness scale, `rubric.strict_faithfulness` (S6u, pre-registered), `measure_judge_strict.py` | 2026-12-14: 5 | an agent started by an overnight session | 2 |
| - | llama3.1:8b asked for the working on S6p's traps (S6v, pre-registered), `measure_traps_2_working.py` | 2026-12-14: 4 | an agent started by an overnight session, after its usage limit reset | 1, after a review of the pre-registration |
| - | The control arm, a neutral sentence of about the same length (S6w, pre-registered), `measure_traps_2_neutral.py` | 2026-12-14: 4 | an agent started by an overnight session, after its usage limit reset | 1, after a review of the pre-registration |
| - | The working sentence against the neutral one on 120 new traps (S6x, pre-registered), `measure_traps_3.py` | 2026-12-14: 4 | an agent started by an overnight session | 1, with two reviewers, after two checks of the suite and one of the pre-registration |
| - | The strict scale on 24 new tasks and 144 new answers, labels fixed before judging (S6y, pre-registered), `measure_judge_strict_2.py` | 2026-12-14: 2, 2026-12-15: 3 | an agent started by an overnight session | 1, with two reviewers, after two fact checks of the suite |
| - | A rewording control and a claim check, `rubric.claim_check` (S6z, pre-registered), `measure_judge_strict_3.py` | 2026-12-15: 5 | an agent started by an overnight session | 2, the first with two reviewers |
| - | Ambiguous requests noticed, English against Indonesian, on 40 new requests (S6aa, pre-registered), `measure_ambiguous.py` | 2026-12-15: 6 | an agent started by an overnight session | 2, the first with two reviewers, after a check of the suite |
| - | An audit of S6x to S6aa as one (S6ac): a claim-check reply cut at the token limit, two verdict tests, README sections brought up to date | 2026-12-15: 3 | an agent started by an overnight session | 1 |
| - | Whether llama3.1:8b's short Indonesian replies explain its ambiguity gap: a complete-reply sentence against a neutral one on 64 new requests (S6ab, pre-registered), `measure_ambiguous_2.py` | 2026-12-15: 6 | an agent started by an overnight session | 2, the first with two reviewers, after a check of the suite |
| - | `evalkit report`: a scorecard by tag and a person's confirmed failures (`--review`), the sample audit's scorecard moved into the package (S6ad) | 2026-12-15: 3 | an agent started by an overnight session | 2: the first found 1 medium (skipped answers counted in the scorecard's denominator) and 7 lows, all fixed; a fresh review of those fixes found nothing medium or higher, and its 5 lows were fixed without another review |
| - | `evalkit report --review-template`: the review file written for a person to fill in, and the sample audit's (S6ae) | 2026-12-16: 3 | an agent started by an overnight session | 4, the first three before the first commit: 2 mediums (earlier verdicts lost when a new file replaced the old; a missing verdict key accepted), then 3 (verdicts and notes dropped without a trace; two runs with one name), then 1 (a note could move to a changed answer), all fixed; the fourth found nothing medium or higher, and its 3 lows were fixed without another review |
| - | The EN/ID trap gap in four models never used here (S6af, pre-registered), `measure_traps_3_models.py` | 2026-12-17: 10 | an agent started by an overnight session | 5: one of the pre-registration and script before it, two after the run, then two of the fixes |
| - | A native speaker's check of the 120 Indonesian traps: an offline review page and a pre-registered re-analysis, registered, not yet run (S6ag), `traps_id_check.py` | 2026-12-17: 2 | an agent started by an overnight session | 4 |
| - | A code cap on the claim check's "wrong" marks against the strict scale (S6ah, pre-registered), `measure_judge_strict_4.py` | 2026-12-19: 6 | an agent started by an overnight session | 4: one of the pre-registration before it, two after the run, then one of the fixes |
| - | An audit of S6ad to S6ah as one (S6ai): tests that could not fail in the sheet's git lock and the review file, README and prereg page brought up to date | 2026-12-19: 2 | an agent started by an overnight session | 1, of the fixes |
| - | Asked outright: an ask sentence against a neutral one, English and Indonesian, on 64 new ambiguous requests (S6aj, pre-registered), `measure_ambiguous_3.py` | 2026-12-20: 8 | an agent started by an overnight session | 6: one of the suite before the pre-registration, two after the run, then three of the fixes |
| - | S6aj's question on 64 new requests, with a second Indonesian wording, bare arms and an echo rule (S6ak, pre-registered), `measure_ambiguous_4.py` | 2026-12-20: 8 | an agent started by an overnight session | 5: one of the suite before the pre-registration, two after the run, then two of the fixes |
| - | S6ak's requests and ask sentences in other models, two made with Indonesian in mind (S6al, pre-registered; gemma3:12b stopped by the memory watchdog), `measure_ambiguous_5.py` | 2026-12-20: 7 | an agent started by the coordinator | 6: two of the pre-registration and script before it, two after the run, then two of the fixes |
| - | An audit of S6aj to S6al as one (S6am): every summary, packet and label file rebuilt byte-identical, the README's numbers recomputed independently, 45 mutations (two tests added: S6aj's and S6ak's blind packets rebuilt from the answers, which pins the shuffle seed), two S6al tests that failed when run after 11:30 (the answer step's start limit read the wall clock), README and prereg page brought up to date | 2026-12-20: 2 | an agent started by the coordinator | 3, of the fixes: the first found 1 medium (a prereg-page note without its commit), fixed |
| - | gemma3:12b on S6al's requests and ask sentences, run on its own, completing S6al's four-model family (S6an, pre-registered), `measure_ambiguous_6.py` | 2026-12-21: 7 | an agent started by the coordinator | 5: two of the pre-registration and script before it, two after the run (one rebuilt every file byte-identical and ran 30 mutations; one recomputed every number with its own code and blind-labelled 20 items, 18 agreed), one of the fixes |
| - | An audit of S6an (S6ao): every packet, label file, summary and the power table rebuilt byte-identical, every README and prereg number recomputed with independent code (all matched), the order checked against GitHub's timestamps, the full suite run with the clock set to 00:00, 09:00, 11:30 and 23:30 (all green), 53 mutations (five tests added: the 09:00 rule read on the PC's clock, not UTC; the rule stopping before the first arm; S6an's committed files rebuilt through the command line, the path the run used; and three checks added to existing tests) | 2026-12-21: 3 | an agent started by the coordinator | 2, of the fixes |
| - | The five trap models on Belebele, a benchmark translated by people (S6ap, pre-registered), `measure_belebele.py` | 2026-12-21/22: 4 | an agent started by the coordinator | 6: three of the pre-registration and script before it, two after the run (one recomputed every number from the raw replies with its own code, one read the claims), one of the fixes |
| - | Release v0.2.0 (S26d): install, quick start and offline commands from a fresh clone; the sdist limited to the package (a build from a working folder packed local files); two servers that differ only in the URL's query no longer share cached replies (a gap S6q's fix opened), and the errors for a base URL without `http://` and for a bad Ollama host no longer repeat it, as it may hold a password | 2026-12-22: 3 | an agent started by the coordinator | 4: one of the notes and the diff (it found the cache gap), three of the fixes |
| - | The same Belebele questions with the answer forced to a letter, S6ap's five models and seven more (S6aq, pre-registered), `measure_belebele_forced.py` | 2026-12-22/25: 5 | an agent started by the coordinator, scored by another after the PC went off | 3: two of the pre-registration and script before it (the second of the fixes), one after the run (every number against the scored files, every claim against the prereg) |

**What Claude wrote:** the code, the tests, the CI workflow and the Dockerfile, the README and
`docs/`, the thirteen suites in `examples/suites/` (the 40 benchmark cases, the 92 of
`benchmark-traps.yaml`, the 80 of `benchmark-traps-2.yaml`, the 240 of `benchmark-traps-3.yaml`,
the 48 of `benchmark-local-2.yaml`, the 48 of `benchmark-local-3.yaml`, the 80 of `benchmark-ambiguous.yaml`, the 128 of
`benchmark-ambiguous-2.yaml`, the 128 of `benchmark-ambiguous-3.yaml`, the 128 of
`benchmark-ambiguous-4.yaml` and the 54 audit cases
among them), the example labels (`examples/human_labels.csv`, labeler `claude-template`;
`examples/labels/`), the demo answers and judge replies of the smoke suite, the audit suite's
known-good, known-bad and planted wrong answers (`tests/fixtures/id_audit_answers.yaml`,
`id_audit_planted.yaml`), the sample audit report and its choice of findings, the language labels of the
held-out corpus (`tests/fixtures/langdetect_heldout.jsonl`), and every "by Claude's reading" in
Results. The other answers and judge replies come from the local models named with each
result.

**What checked it:**

- Before committing, the staged files were exported to an empty folder, installed from the
  lock file and run through ruff, mypy (strict) and pytest with coverage on Windows
  (`scripts/verify_staged.sh` from S2; the same steps without the script in S1). Not every commit had
  its own run: 31 of the 408 up to 2026-12-25 came within 3 seconds of the one before. At v0.1.0,
  965 of its 971 tests ran there, 1,151 of the 1,157 after S31, 1,385 of the
  1,391 after S32, 1,393 of the 1,399 on 2026-12-11 and 1,413 of the 1,419 that night (15 for the Ollama build in manifests, 5 for the cross-family judge), 1,416 of the 1,422 on 2026-12-12 (3 for the Indonesian gap), then 1,420 of the 1,426 (4 for the judge-order study), 1,425 of the 1,431 (4 for `--isolate`, 1 more for the study) and 1,428 of the 1,434 (3 more for `--isolate` after its review), then 1,431 of the 1,437 (`--isolate` for `run`, `consistency` and `pairwise`) and 1,432 of the 1,438 (the code check in every audit case), then 1,442 of the 1,448 on 2026-12-13 (the audit judged again), 1,445 of the 1,451 (its second review), 1,450 of the 1,456 (5 for the answer-order test) and 1,451 of the 1,457 (1 more after its second review), then 1,458 of the 1,464 (7 for the `consistency`/`pairwise` test), then 1,478 of the 1,484 (20 for isolating an Ollama judge by default), then 1,479 of the 1,485 (1 for `isolate_from_default` in manifests), then 1,485 of the 1,491 (6 for the two-per-family test) and 1,486 of the 1,492 (1 more after its second review), then 1,510 of the 1,516 (24 for the 30-trap test) and 1,528 of the 1,534 (18 for the 40-trap test), then 1,563 of the 1,569 (35 for the S6q audit's fixes), then 1,591 of the 1,597 (28 for S6r), then 1,602 of the 1,608 (11 for S6s), 1,654 of the 1,660 after S6t-S6w, 1,664 of the 1,670 (10 for S6x), 1,677 of the 1,683 (13 for S6y), 1,691 of the 1,697 (14 for S6z), 1,700 of the 1,706 (9 for S6aa), 1,702 of the 1,708 (2 for the S6ac audit), 1,713 of the 1,719 (11 for S6ab) and 1,733 of the 1,739 (20 for the scorecard and review file in `evalkit report`, S6ad), then 1,735 of the 1,741 (2 for the re-review below), then 1,737 of the 1,743 (2 for the fixes of S6ad's first review), then 1,751 of the 1,757 (14 for `--review-template`, S6ae), then 1,774 of the 1,780 (23 for S6af), then 1,807 of the 1,813 (33 for S6ag's native-speaker check: its sheet reader, controls, git lock, readings and page), then 1,823 of the 1,829 (16 for S6ah's code cap), then 1,826 of the 1,832 (3 for the S6ai audit), then 1,837 of the 1,843 (11 for S6aj, 1 of them after its review), then 1,850 of the 1,856 (13 for S6ak, 1 of them after its review), then 1,873 of the 1,879 (23 for S6al, 6 of them after its reviews), then 1,875 of the 1,881 (2 for the S6am audit), then 1,902 of the 1,908 (27 for S6an: 10 of them after its reviews before the registration, 1 after the run: labeller 1's committed packet and key, the merged labels and the summary rebuilt), then 1,907 of the 1,913 on 2026-12-21, then 2,023 of the 2,029 on 2026-12-22 (116 for S6ap), then 2,061 of the 2,067 on 2026-12-25 (38 for S6aq, 4 of them after the run: the published scores and summary rebuilt from the committed replies) (the 1,913: 5 for the S6ao audit: the 09:00 rule read on the PC's clock, not UTC (3 cases: before 09:00, at 09:00, and 09:00 reached during the commit wait); the rule stopping before the first arm; S6an's committed files rebuilt through the command line, `main()`, not the functions); the other 6 are the opt-in
  live, SciPy or scikit-learn, and POSIX-only ones.
- CI on GitHub during S1 to S6: 33 runs from 2026-11-16 to 2026-11-20. 30 green, 2
  cancelled by a newer push, 1 red: the first, which asked for a `setup-uv` version that
  doesn't exist (fixed in `ee59a8e`). Every run since, for S30 to S32 and on 2026-12-11 and 2026-12-12, was green, and so were the 24 on 2026-12-13 from 00:02 to 04:00 (S6j to S6n, and re-rendered screenshots) and the 10 for S6o and S6p (2026-12-13/14). On 2026-12-14 (S6q) two were red, each fixed in the next push: a test nested JSON 5,000 levels deep, which raised RecursionError on Windows but not on Linux, and a CLI test matched a message that CI's Rich output wraps. S6r's runs were green. From S6s to S6ab: 45 runs, 32 green and 13 cancelled by a newer push, none red.
- At the end of each session, Claude reviewer agents that hadn't written the code reviewed the
  session's changes: for bugs, and the README's claims against the raw results files. Each
  round of fixes went to a new reviewer, until a round found nothing of medium severity or
  higher: 25 rounds for S1 to S6, then 2 for S30, 8 for S31, 5 for S32, 4 on 2026-12-11 and 9 on 2026-12-12 (table). From S6j to S6r: at least 18
  rounds (table), and in at least 4 of those 9 pieces (S6k, S6n, S6o, S6p) the last round still
  found something of medium severity or higher, which was fixed without another review (for
  S6q's one round and the `isolate_from_default` review the build log gives no medium count). From S6s to S6ab: 17 rounds with 22 reviewers
  (table), and in 9 of those 11 pieces the last round still found something of medium severity
  or higher, which was fixed without another review. Their fixes are the
  `fix:`, `test:` and `docs:` commits at the end of each session.
- **Those unreviewed fixes, reviewed (2026-12-15).** The 16 fix commits above that no reviewer
  had read (the last fixes of S6k, S6m's `isolate_from_default`, S6n to S6q, S6s to S6z and
  S6ab) went to three fresh Opus reviewers, each given the fix's diff and the findings it was
  meant to address. They re-ran every offline `summary` mode those pieces have (each rebuilt
  its committed JSON byte for byte) and recomputed the numbers the fixes touched. Every fix
  addressed its findings, none broke anything, and none of the three found anything of medium
  severity or higher. Of their low findings one was fixed: an invalid `OLLAMA_HOST` with a
  query (`?token=...`) printed it in the error, which S6q's fix had stripped only of a user
  and password (`74ce517`). A later pass added a significant strict-rule result in S6w's JSON
  that the README left out (the strict gap's change, p = 0.01) to [its section](studies.md#traps-neutral).
  The other lows (wording, tests that could be stronger) are left as they are.
- From S3 on, the README's commands were re-run from a fresh clone at the end of each session.
- **A whole-repo audit (S6q, 2026-12-14).** The kit had been reviewed one session's diff at a
  time; this pass read it as a whole, fuzzed every check in the example suites with degenerate
  answers, and ran the offline commands in the [Quickstart](guide.md#quickstart) from a fresh clone (all worked). Fixed, each with
  a test that failed first: a `json_schema` check crashed `check`, `judge` and `report` on an
  answer nested thousands of levels deep (`[[[[...`, now a fail; a schema that refers to
  itself too deeply is now a skip); the code-fence pattern was quadratic in blank lines (100,000
  newlines took 23 s per sentence or language check; now linear, and the old and new patterns
  give the same sentences and languages on all 2,605 saved answers); a user, password or query
  in `--base-url`, `OLLAMA_HOST` or `OPENAI_BASE_URL` went into manifests, cache entries and
  error messages (now removed; a query leaves a short digest, since v0.2.0, so that two servers
  that differ only in it don't share cached replies; a URL without them, like every recorded run's, keeps its cache
  key); `--run-id ../x` wrote outside `--out` (now a usage error); an API key with a stray
  carriage return (a CRLF `.env`) was retried as a network fault on every case (now stripped); a bad
  `OLLAMA_HOST` port was a traceback. No recorded number changed: no saved run hit any of these.
  Left by S6q and fixed the same night (S6r, below): files weren't fsynced before being
  renamed into place; an error inside a 200 response showed as "response has no choices";
  Windows device names (`NUL`) as a run id ended in a traceback. Still left: with
  `allow_surrounding_text`, JSON after a run of thousands of brackets isn't tried (trying it
  would be quadratic).
- **The audit's leftovers (S6r, 2026-12-14).** Run logs, judgments, manifests, reports and
  cache entries are now fsynced before the rename that puts them in place, and the folder
  after it (Linux and macOS; Windows can't fsync a folder), so a power cut can't leave a
  manifest that is an empty file; it costs about 0.45 ms per file on this PC (0.68 ms against
  0.23 ms, 200 writes). A mount that doesn't support fsync (EINVAL or ENOTSUP) still gets
  the file. A server that answers HTTP 200 with an `{"error": ...}` body and no answer
  (OpenRouter, LiteLLM, Ollama) now shows its message, and is retried only when the body's
  code is a status that is retried anyway (429, 502, ...); a body with both an answer and an
  error keeps the answer. The tests use bodies in the shapes those servers document, not
  ones recorded from a live server (this was done offline). `--run-id NUL` (or `CON`, `COM1`,
  `lpt9.x`, any case) is a usage error on every system. No recorded number changed: `check`
  on a saved smoke run and `report` on the two S6j judged runs gave byte-identical output
  before and after.

**What still needs a person** (as of 2026-11-30). Every check above was automated or done by
AI agents. The results that most need a person:

- **Labels.** No answer has been labelled by a person; the judge-vs-labels table in Results
  compares the judge with Claude's labels ([What's next](#whats-next), item 1).
- **The benchmark tasks** in [`benchmark.yaml`](../examples/suites/benchmark.yaml): no native
  speaker or evaluator has reviewed them.
- **The audit suite** in [`id-audit.yaml`](../examples/suites/id-audit.yaml): no native speaker
  has reviewed its 54 cases, or the known-good, known-bad and planted answers that test them.
- **The sample audit** in [`docs/sample-audit/`](sample-audit/report.md): nobody has read the
  108 answers it scores, checked the five findings, or labelled a sample to compare the judge with.
  Until a person has, its status line says machine-judged, human review pending.
- **The language labels** of the 80 held-out answers, which the language check's 72/72 rests on.
- **Every "by Claude's reading" in Results:** the task-by-task table of the benchmark (and the
  local facts it calls wrong), llama3.1:8b's third trap answer counted by reading (`en-price-change`), the 8 `hallucination` tags in
  [`judge-s3-audit.json`](results/judge-s3-audit.json), which of S2's 16 changed answers
  say something different, and whether the judge's moves on them were right (`en-11`, `id-20`).
- **Hosted APIs.** None has been called: the Anthropic provider has run only against a mock
  transport, the OpenAI-compatible one only against Ollama, and no hosted model has judged.

## What's next

1. **Labels from a person.** The judge has been compared with another judge, with itself and with
   an AI assistant's labels, not yet with a person. The next step is a native speaker labelling
   qwen2.5:7b's 40 answers without looking at the example labels first:
   `uv run evalkit labels examples/suites/benchmark.yaml
   examples/responses/benchmark-qwen2.5-7b.jsonl -o my-labels.csv` makes an empty sheet, and
   `evalkit agree` then compares it with the judge, and with `examples/human_labels.csv`, which
   shows where the AI assistant's labels can't be trusted. A person's sheet then replaces the
   example one and the [judge-vs-labels table](studies.md#the-judge-the-runner-and-the-language-check-on-real-models).
2. **More of the benchmark where it found something: done for the traps (2026-12-13).** With
   [30 traps per language](studies.md#more-traps), pre-registered, the English/Indonesian gap on traps was
   0.00 (−0.10 to +0.10) pooled over three models, so a gap of 20 points or more is unlikely;
   a 10-point gap would probably have been missed (about 30% power at the assumed disagreement
   rate; post hoc, at the observed rate, 20 of 90 task-model pairs, it is about 50%). Whether
   llama3.1:8b is worse in Indonesian, which depended on how a reply that ignores the answer
   format is scored, was then tested with the rule fixed first
   ([40 new traps](studies.md#traps-lenient), 2026-12-14): yes under the lenient rule, 31/40 against
   16/40 (p = 0.0003), and not only from format (by Claude's post hoc reading, counting 4
   unlabelled right Indonesian answers: p = 0.003). In three smaller models on the same suite
   ([2026-12-14](studies.md#traps-small)) no gap survived Holm (llama3.2:3b and qwen2.5:3b +0.20 each,
   gemma3:4b +0.05), none boxed an answer (so the format effect is not shared by every llama;
   one model can't separate family from size), and two often answered Indonesian traps with a
   bare `Jawaban:` line (post hoc). **Whether skipped working explains the gap: tested
   ([2026-12-14](studies.md#traps-working)), not settled.** Asked for the working, llama3.1:8b laid out
   its Indonesian replies in steps (bare replies 35 to 4 of 40), Indonesian went from 16 to 22
   of 40 (+0.15, −0.05 to +0.325, p = 0.21), the gap with working was +0.175 (p = 0.065) and
   the change in gap −0.20 (−0.45 to +0.05, p = 0.17): pre-registered reading "unclear", and
   6 of the 11 tasks gained had no answer in S6p (the pre-registered qualifier: the gain may be
   the answer now being stated). Post hoc, where S6p's reply stated an answer, 16 were right
   before and after (5 vs 5, p = 1.0); under the strict rule the gap went the other way.
   **The control arm ([2026-12-14](studies.md#traps-neutral)): unclear.** With a neutral sentence of
   about the same length in its place, Indonesian was 20 of 40, against 22 with the working sentence
   (10 vs 8, +0.05, −0.15 to +0.25, p = 0.81), and answers stated 33 against 37 (6 vs 2,
   +0.10, −0.025 to +0.225, p = 0.29); the neutral sentence left most replies short (28 of 40
   bare) and its gap stayed +0.275 (+0.125 to +0.425, p = 0.003). 40 tasks are too few to tell
   these apart. **The larger set ([2026-12-14](studies.md#traps-larger)): the working sentence beats the
   neutral one, narrowly.** On 120 new traps written by Claude (no native speaker has checked
   them), pre-registered, Indonesian was 58 of 120 with the working sentence against 42 with
   the neutral one (31 vs 15, +0.133, +0.025 to +0.242, p = 0.026), but p = 0.090 without the
   26 tasks with a cut reply, and p = 0.11 (30 vs 18) when Claude's post hoc reading counts the
   right answers stated without a "Jawaban:" line, so part of the lead is the answer line. The
   neutral sentence showed no measurable effect against the bare prompts (42 vs 44), and the bare-prompt gap was there again (77 vs 44, +0.275, p <
   0.0001). **Four new models on the same 120 bare prompts ([2026-12-17](studies.md#traps-new-models)),
   pre-registered: the gap in all four** (aya-expanse:8b 58 vs 44, p = 0.044; mistral:7b 36 vs
   17; granite3.3:8b 99 vs 30; phi4-mini:3.8b 103 vs 34; all Holm-rejected), the one whose
   maker lists Indonesian included. Its gap is the smallest, but its English is weak too, so by the
   floor rule fixed in advance that is not support for the hypothesis that listing
   Indonesian narrows the gap; with five of five models worse in Indonesian on this set, the
   gap points at the Claude-written suite as much as at the models (though on S6p's 40
   Claude-written traps two of three models showed no evidence of a gap). **The same five models on a
   reading test translated by people ([2026-12-22](studies.md#belebele)), pre-registered: all five worse in
   Indonesian there too** (6 to 31 points of accuracy; the rule that reads the letter failed its
   registered check, so it counts as unreliable), so they do worse in Indonesian on text Claude did not
   write; how much of the trap gap comes from the trap translations stays open. **With the answer
   forced to a letter ([2026-12-25](studies.md#belebele-forced)), pre-registered, the five still have that gap,
   and so do the seven other models on the PC**, none of them picked for a gap. **Next, registered
   and waiting for the owner ([`docs/prereg-traps-3-id-check.md`](prereg-traps-3-id-check.md),
   S6ag, 2026-12-17):** a native speaker marks each of the 120 Indonesian versions `ok`,
   `awkward` or `differs` on an offline page that shows no model's answers or results (8 of
   the pairs carry a planted number error, to check the check), and the registered
   per-model tests (McNemar, Holm across the five models) are re-run on the pairs marked
   `ok`; fewer than 60 `ok` pairs and the rules fall back to `ok` + `awkward`. How to run it:
   the prereg's section 8 (`scripts/make_traps_id_check.py` makes the page;
   `scripts/traps_id_check.py lock <sheet.csv>` refuses any incomplete or wrong sheet, and
   `analyse` runs only on a sheet committed and pushed, after checking the published answers
   and scores). After that: traps written in Indonesian
   first (and a native speaker's read of both sentences), then a second new set to see
   whether p = 0.026 holds up. S6o's post hoc
   reading that ambiguous requests are noticed less in Indonesian (18 of 24 English answers
   against 8 of 24) was **pre-registered and tested on 40 new requests
   ([2026-12-15](studies.md#ambiguous)): supported pooled, but it is one model.** 69 of 120 English
   answers against 43 of 120 Indonesian ones noticed the ambiguity (+0.217, 95% +0.117 to
   +0.317, task-level sign-flip p = 0.0003, the same under all five registered labelling
   variants); per model only llama3.1:8b differs (25 against 3 of 40, p < 0.0001), whose
   Indonesian replies are mostly one line (34 of 40; median 55 characters against 774 in
   English, post hoc); qwen2.5:7b 20 against 19 and gemma3:12b 24 against 21 show no evidence
   of a gap on their own, at low per-model power. Claude wrote the
   requests and Claude instances labelled the answers (two blind labellers, 239 of 240
   agreed); a person's labels, ideally a native speaker's, are still the next step.
   **Whether llama3.1:8b's short Indonesian replies explain it: tested weakly
   ([2026-12-15](studies.md#ambiguous-2); 40 of 64 replies still one line), not shown.** On 64 new requests (Claude-written, no native
   check), pre-registered, a sentence asking for a complete reply made its Indonesian replies
   somewhat longer (median 134 against 73 characters; 40 of 64 still one line) but noticed the
   ambiguity in 12 of 64 answers against 11 with a neutral sentence (5 vs 4, p = 1.0, 95% −0.08
   to +0.11: no evidence of an effect, though one of about 0.1 could have been missed);
   English bare noticed 35 (24 vs 1 against the sentence, p < 0.0001). Post hoc, its longer
   Indonesian replies also noticed less often than its English ones (8 of 24 against 33 of
   50; small, self-selected subsets). AI labels (249 of 256 agreed). Next: a native speaker's
   check of the requests and sentences, and a sentence that asks for the behaviour itself.
   **That sentence: tested ([2026-12-20](studies.md#ambiguous-3)); asked outright, the gap remains.** On
   64 more new requests (Claude-written, no native check), pre-registered as a 2x2, a sentence
   asking it to say so or ask which meaning is meant raised noticing in English to 61 of 64
   (24 with a neutral sentence) but in Indonesian only to 22 (7); with the ask sentence English
   was ahead on 39 tasks and Indonesian on none (p < 0.0001, Holm), and the gap grew rather
   than shrank (29 tasks against 7; that comparison uses an English neutral arm the friend
   sentence may have lowered). Post hoc, 11 Indonesian replies responded to the sentence itself
   without naming a reading: 9 a bare "which one do I/you mean?" (7 of them the sentence's own
   last words), 1 the sentence's "if" clause as a statement plus its end, 1 "I will ask for clarification". AI labels (250 of 256 agreed). Next: a native speaker's read of the Indonesian ask sentence and a second wording
   of it.
   **Replicated on new requests, with a second wording and bare arms ([2026-12-20](studies.md#ambiguous-4)).**
   On 64 more new requests (Claude-written, no native check), pre-registered, S6aj's ask
   sentences gave English 54 against Indonesian 24 (32 tasks against 2, p < 0.0001, Holm); a
   second Indonesian wording that ends in a request, not a quotable question, raised Indonesian
   to 36 but English stayed ahead (20 tasks against 2). S6aj's sentence again drew bare "Maksud
   saya yang mana" replies (10 of 64), the second wording none, but the registered empty-echo
   test (10 against 4) was not significant. With bare arms as the control there is no evidence
   that asking changed the gap (19 tasks narrower, 16 wider): S6aj's "the gap grew" did not
   replicate with a bare control on new requests (consistent with its English neutral arm having
   lowered English; not tested). AI labels (301 of 320 agreed). Next: a native speaker's read of both
   Indonesian sentences, a person's labels on a sample, and which part of the second wording
   made the difference.
   **Other models on the same requests ([2026-12-20](studies.md#ambiguous-5)).** Pre-registered, S6ak's
   64 requests and S6aj's ask sentences, unchanged, in three other models (gemma3:12b was
   stopped by the memory watchdog and dropped, as registered): sailor2:8b, built for
   Southeast-Asian languages, still noticed more often in English (52 against 40, 14 tasks
   against 2, Holm-rejected); aya-expanse:8b (48 against 51) and qwen2.5:7b (48 against 47) had
   no English-ahead gap of 0.15 or more by a one-sided bound, qwen2.5:7b's reading not robust to
   how its label disagreements were settled. Registered study reading: "mixed", pointing neither at the suite nor at
   llama3.1:8b; every model's gap was smaller than llama3.1:8b's (descriptive). AI labels (488
   of 512 agreed). Next: gemma3:12b with more memory free, bare arms for these models, and the
   native read. **gemma3:12b on its own ([2026-12-21](studies.md#ambiguous-6)):** pre-registered, same
   requests and settings: 56 against 54 of 64 (3 tasks against 1), no English-ahead gap of 0.15
   or more by a one-sided bound, so the gap was shown in 1 of 4 models and the study reading stays "mixed" (as worked
   out before the run). Next: the native read and bare arms.
3. **A judge that knows more.** The local judge named only 2 of the 6 errors in qwen2.5:7b's
   answers that need world knowledge. A hosted judge on the same saved answers, compared with the
   same labels, would show how much of that is the judge's size. It costs money: these 80
   judgments were about 97,000 input and 8,000 output tokens as qwen2.5:14b counts them, plus
   whatever a model's thinking adds. **No evidence that giving the local judge the facts helps
   ([2026-12-14](studies.md#judge-ref)):** with each task's checked facts added as a reference,
   qwen2.5:14b still caught 4 of 26 flawed local-knowledge answers (pre-registered: no evidence
   of a difference, p = 1.0; B minus A −15 to +15 points), and a review found the criteria
   already held most of those facts. gemma3:12b caught 12-13 with no false flags (post hoc,
   with family confounds on both sides). The judge sometimes names the error and still scores it
   3, the rubric's "one clear wrong claim", so the next steps were the faithfulness anchors or
   the cut-off rather than more facts, a prompt that tells the judge to check each claim and a
   pre-registered judge comparison on new answers (all three done below), and the hosted judge
   above (still open). **A stricter
   faithfulness scale ([2026-12-14](studies.md#judge-strict)):** with `rubric.strict_faithfulness`
   (any wrong or invented claim caps faithfulness at 2), qwen2.5:14b caught 10 of 26 against
   4 (7 vs 1, p = 0.070: pre-registered, no evidence at this size), with no false flags, and
   scored 4 named errors at 3 or more instead of 10. It was the third use of these answers.
   **Tested on new answers ([2026-12-15](studies.md#judge-strict-2)): the strict scale catches more.**
   On 24 new tasks, 144 new answers and labels fixed before judging (two blind Claude
   labellers, no person), pre-registered, qwen2.5:14b caught 49 of 109 flawed answers with C
   against 14 with the default scale (36 vs 1, p < 0.0001), and flagged 3 of 35 clean answers
   against 1 (the guard held); gemma3:12b, the secondary, 39 against 30 (p = 0.022). Mostly the
   judge now scores at 2 errors it already named and used to score 3 (31 of the 36, a
   reviewer's post hoc reading). Post hoc, flagging at ≤ 3 on the default scale would catch
   more (59) but flag 9 clean answers. **The control and the claim check
   ([2026-12-15](studies.md#judge-strict-3)):** a same-criteria rewording of the default scale caught 13
   of the 109 against 14 (it changed 26 of 144 scores, 20 of them upward, but only 3 flags), so
   the strict scale's gain is more than this rewording gives (49 vs 13, 37 vs 1, p < 0.0001,
   pre-registered, Holm); a prompt that has the judge list each claim as supported, unsupported
   or wrong before scoring (`rubric.claim_check`) caught 41 against the strict scale's 49 (3 vs
   11, p = 0.057: no evidence of a difference) and caught 1 of the 35 flawed answers scored 5;
   by a reviewer's reading it usually listed the error and marked it "supported". Next: a
   person's labels for a sample of these answers, and a stronger (hosted) judge for the errors
   the local one endorses. Letting code cap the score when the judge marks a claim wrong would
   have caught 50 here with 5 clean flags, but about 6 of those for a claim that is not a
   labelled error (post hoc, untested). **Tested on new answers ([2026-12-19](studies.md#judge-strict-4)),
   pre-registered:** on 24 new tasks, 144 new answers and labels fixed before judging (114
   flawed, 30 clean), the cap on "wrong" caught 68 against the strict scale's 60 (12 vs 4,
   p = 0.077: no evidence of a difference at this size), flagging 4 clean answers against 2;
   capping on "unsupported" too caught 83 but flagged 9 of 30 clean answers (not an
   improvement). So the strict scale alone stays the recommendation and the cap stays out of
   the package; testing a lean of this size (+0.07) with useful power would need a larger set.
   Next as before: a person's labels and a stronger judge.
4. **More model families, and a judge from another one.** Since 2026-12-11 the benchmark has a
   third family ([gemma3:12b](studies.md#added-2026-12-11)), so the qwen judge isn't grading one qwen model
   against one other; it scored gemma3:12b about as high as qwen2.5:7b. What that can't show is
   whether the judge favours its own family. A judge from another family is now
   [measured](studies.md#cross-family-judge) (no sign of it on 40 cases), and since 2026-12-13 with
   [two models per family](studies.md#two-per-family), judged in isolation by both judges: no evidence of
   self-preference for either, and no self-preference of 0.3 points or more on the primary
   statistic on this suite. A smaller bias would need more cases (or more suites) to show. After
   the Ollama update from 0.40.16 to 0.40.18, temperature-0 answers and judge replies differed
   from S6's, so a comparison across runs should keep the Ollama version fixed too, and judge
   with `--isolate` on a cache-off server (item 7): on one build, judge reloads mid-run changed
   replies on 8 to 12 of 40 cases per model.
5. **The code check everywhere: done.** Since 2026-12-12 all 54 audit cases check for their
   business's internal code (they checked in 3 before). The saved answers fail the new checks once
   (llama3.1:8b's format-mixed-2, which already failed its date check), so the sample audit's
   check counts didn't change. The judge is given the check results, so the answers, the known
   answers and the repeats were judged again with the new checks (`measure_audit.py --rejudge`,
   private cache-off server, `--isolate`), and once more with S32's suite on the same server to
   tell the checks' effect from the server's ([above](studies.md#sample-audit-of-two-local-models)).
6. **A person's labels for the audit answers.** `uv run evalkit labels
   examples/suites/id-audit.yaml examples/responses/id-audit-qwen2.5-7b.jsonl -o sheet.csv` makes
   an empty sheet (the maintainer has them, unfilled). Labels would give the judge's agreement on
   this suite, which nothing here measures; the known-answer test shows only clear failures.
7. **Isolated judging by default for local judges: done for Ollama judges (2026-12-13).** On a local
   Ollama server a verdict depends on the request before it ([measured](studies.md#judge-order)), so
   adding, removing or reordering cases changes other cases' scores (29 of 160 between
   in-order and isolated judging). `evalkit judge --isolate` fixes it for this build and these
   prompts (re-check D against C on another) together with a server whose prompt cache is
   off (checked on 7 replies). A version that needs no server setting would reload the model
   before each request (C: about 2.3 times slower than `--isolate`). It was off by default
   until 2026-12-13 (below); since 2026-12-12 `evalkit run`, `consistency` and `pairwise` take it too. For answers, a
   server with the cache off was enough to make a warm run match a fresh one
   ([measured](studies.md#answer-drift)), and on such a server neither reversing the order nor
   `run --isolate` changed any of the 40 answers ([measured](studies.md#answer-order): qwen2.5:7b, the
   benchmark suite, 0.40.18), so on that suite the server setting was enough (`--isolate` with
   the cache on was not run for answers). That 40/40 rests in effect on the 7 cases (4 with
   `--isolate`) whose shared start changed, by at most 26 tokens. For `consistency` and
   `pairwise` the server setting alone did not make replies order-independent: on the cache-off
   server reversing the order changed 8 of 100 and 2 of 80 judge replies (all from the first
   request after a load), and with `--isolate` none
   ([measured](studies.md#isolate-live): qwen2.5:14b, 20 responses x 5 samples and 40 pairs, 0.40.18); no
   `pairwise` verdict changed, while 66 of 100 `consistency` scores-and-tags differed between
   in-order and isolated runs. So since 2026-12-13 `judge`, `consistency` and `pairwise` isolate
   an `ollama:` judge by default, one request at a time (in the runner measurement under
   Results, 4 requests at once were no faster than 1: 18.4 s against 18.6 s for qwen2.5:7b's 40
   answers), with a one-line note; `-c` above 1 without `--no-isolate` is an error rather than a
   silent switch back to order-dependent replies, and an explicit `--isolate` or `--no-isolate`
   always wins. `openai:` judges (possibly a paid hosted API), `anthropic:` judges and `run` are
   unchanged (for answers the cache-off server was enough). Judge runs made before then with an
   Ollama judge reproduce with `--no-isolate`. Still open: longer answer prompts, other models
   and builds, local servers behind `openai:`, and the server's prompt cache, which `--isolate`
   needs off and evalkit can't see.
