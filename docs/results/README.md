# Measured results

Raw output of the measurement scripts. The repository README quotes these files; every number
there can be recomputed from them. The pre-registered tests among them, with their verdicts and
how their order was checked, are listed in [`../preregistrations.md`](../preregistrations.md).

| File | Made by | What it holds |
|---|---|---|
| `runner-s2.json` | `scripts/measure_runner.py` | Providers and runner on `qwen2.5:7b` and `llama3.1:8b`: fidelity, repeatability, concurrency, cache, check pass rates, and every response. |
| `judge-s3-prompt-v1.json` | `scripts/measure_judge.py` | The LLM judge (prompt v1, the shipped one) on the 80 `responses.fresh` of `runner-s2.json`, four conditions: `qwen14b`, `qwen14b_nochk` (check results left out), `qwen14b_again` (second fresh load), `llama8b`. Every judge reply is kept. |
| `judge-s3-prompt-v2.json` | `scripts/measure_judge.py` | The same with prompt v2 (reverted). |
| `judge-s3-prompt-v3.json` | `scripts/measure_judge.py` | The same with prompt v3 (reverted). |
| `judge-s3-audit.json` | no script (Claude, in the session) | Claude's reading of the 8 `hallucination` tags `qwen2.5:14b` gave in `judge-s3-prompt-v1.json`; not yet checked by a person. |
| `reliability-s4.json` | `scripts/measure_reliability.py` | Judge reliability on the same 80 responses, judges `qwen2.5:14b` and `llama3.1:8b`: `pairwise_*` (qwen2.5:7b vs llama3.1:8b in both orders, plus each model against itself as a control; every `PairRecord`) and `consistency_*` (5 samples per response at temperature 0.7; every `JudgeRecord`). Judge-vs-judge agreement is computed from `judge-s3-prompt-v1.json`. |
| `report-s5.json` | `scripts/measure_report.py` | The report tools on real runs: `qwen2.5:14b` judging the 80 `responses.fresh` and the 80 `responses.warm` of `runner-s2.json` through one cache (a warm answer identical to its fresh one replays the fresh judgment), every `JudgeRecord`, and the fresh-vs-warm diffs on the checks and on the judged runs. |
| `report-s5/` | `evalkit report` | The report of the two fresh judged runs, qwen2.5:7b vs llama3.1:8b: `report.md` and `report.html` (download it to open; GitHub shows HTML as source). |
| `benchmark-s6.json` | `scripts/measure_benchmark.py` | The benchmark (`examples/suites/benchmark.yaml`): qwen2.5:7b's and llama3.1:8b's answers with every `RunRecord` (tokens, latency, finish reason), and qwen2.5:7b's and llama3.1:8b's judgments by `qwen2.5:14b`, every `JudgeRecord` with its replies. |
| `benchmark-s6-before-review.json` | `scripts/measure_benchmark.py` | The same measurement before the post-review fixes to the checks and criteria of three tasks (see below): identical answers, and judge replies that differ on 9 of the 10 records whose judge prompt changed. |
| `benchmark-s6/` | `scripts/measure_benchmark.py` | The two judge runs as `evalkit judge` writes them (`judged-*/judgments.jsonl` + `manifest.json`, which points at `examples/responses/benchmark-*.jsonl`) and their `report.md` / `report.html`. The pre-commit whitespace hook trimmed trailing spaces at the ends of a few answer lines in `report.html`; nothing else differs from what the tool wrote. |
| `benchmark-s6-gemma.json` | `scripts/measure_benchmark.py --models gemma3:12b qwen2.5:7b llama3.1:8b` | The same benchmark on 2026-12-11 with a third model family, `gemma3:12b`, and the two S6 models again, all on Ollama 0.40.18 (S6: 0.40.16), judged by `qwen2.5:14b` in one load: every `RunRecord` and `JudgeRecord`, and each model's Ollama digest in `meta.digests`. |
| `benchmark-s6-gemma-alone.json` | `scripts/measure_benchmark.py --models gemma3:12b` | The first run of that day, `gemma3:12b` alone, a few minutes before the kept one (answers then went to `examples/responses/`, and were moved out before the commit). Kept to show that its answers and judge replies are byte-identical in the kept run. |
| `benchmark-s6-gemma/` | `scripts/measure_benchmark.py` | That run's answers (`benchmark-*.jsonl`; the S6 ones in `examples/responses/` are untouched), its three judge runs (`judged-*/`) and their `report.md` / `report.html`; as in `benchmark-s6/`, the pre-commit whitespace hook trimmed trailing spaces at the ends of a few answer lines in `report.html`. |
| `audit-s32.json` | `scripts/measure_audit.py` | The Indonesian audit suite (`examples/suites/id-audit.yaml`) on qwen2.5:7b and llama3.1:8b: every answer, every judgment by `qwen2.5:14b`, the 54 known-good and 54 planted wrong answers and the judge's judgments of them. |
| `audit-s32-repeats.jsonl` | `scripts/measure_audit.py` | The judge's 5 repeats of every audit answer at temperature 0.7 (one record per line: model, case, sample, scores, rationale, tags). Without the raw reply text, which repeats the rationale. Re-measured on its own, see below. |
| `audit-s32/` | `scripts/measure_audit.py` | The two judge runs of the audit suite as `evalkit judge` writes them (`judged-*/`). `docs/sample-audit/` is built from `audit-s6j.json` (below) by `scripts/audit_report.py`; until 2026-12-12 it was built from the files above. |
| `audit-s6j.json`, `audit-s6j-repeats.jsonl`, `audit-s6j/` | `scripts/measure_audit.py --rejudge` | 2026-12-12: S32's audit answers (copied in, not generated again) judged again with the current suite (every case checks for the internal code), the known answers and the 5 repeats too, by `qwen2.5:14b` on a private Ollama server with its prompt cache off and every judge request isolated (`provenance.txt`: the server log lines). `docs/sample-audit/` is built from these files since then. |
| `audit-s6j-old-suite.json`, `audit-s6j-old-suite-repeats.jsonl`, `audit-s6j-old-suite/` | `scripts/measure_audit.py --rejudge --old-suite` | The same judging, same server and session, with the suite as S32 judged it (digest 5e50b409bb5ffb13), to separate the new checks' effect from the server's; `measure_audit.py --compare A B` counts the differences. |
| `crossjudge.json`, `benchmark-crossjudge/` | `scripts/measure_crossjudge.py` | 2026-12-11: gemma3:12b re-judging the 120 answers of `benchmark-s6-gemma/` (a judge from another family), self-preference and agreement; pre-registered in `docs/prereg-crossjudge.md`. |
| `family.json`, `benchmark-family/` | `scripts/measure_family.py` | 2026-12-13: two models per family (the three new 3-4B models' answers here, `answers-meta.json` with every digest; the other three are `benchmark-s6-gemma/`'s), all six judged by qwen2.5:14b and gemma3:12b with `--isolate` on a cache-off private server (`judged-by-<judge>-<model>/`, each with `provenance.json`); pre-registered in `docs/prereg-family.md`. |
| `benchmark-sea.json`, `benchmark-sea/` | `scripts/measure_benchmark.py --models sailor2:8b qwen2.5:7b gemma3:12b llama3.1:8b` | 2026-12-11: the benchmark with Sailor2-8B; its judging had six mid-run judge reloads (README, `#sailor2`). |
| `gap-sea.json` | `scripts/measure_gap.py` | The Indonesian gap per model and Sailor2 minus its base, as pre-registered in `docs/prereg-sailor2.md`. |
| `judge-order.json`, `judge-order/` | `scripts/measure_judge_order.py` | 2026-12-12: the 160 Sailor2-run answers judged in nine conditions (order, resets, prompt cache), per-condition reply hashes and scores, `provenance.txt` (which server each ran on) and `isolate-cli-check.json` (`evalkit judge --isolate` end to end); pre-registered in `docs/prereg-judge-order.md`. |
| `answer-drift.json`, `answer-drift/` | `scripts/measure_answer_drift.py` | 2026-12-12: qwen2.5:7b's benchmark answers fresh and warm, prompt cache on and off (the four runs as `evalkit run` wrote them); pre-registered in `docs/prereg-answer-drift.md`. |
| `answer-order.json`, `answer-order/` | `scripts/measure_answer_order.py` | 2026-12-13: qwen2.5:7b's benchmark answers in order, reversed and with `--isolate` on a cache-off server, and fresh then warm on a cache-on one (the seven runs as `evalkit run` wrote them, each with `server-log.json`, what the server's log says happened during it; `benchmark-reversed.yaml`, the reversed suite); pre-registered in `docs/prereg-answer-order.md`. |
| `traps.json`, `benchmark-traps/` | `scripts/measure_traps.py` | 2026-12-13: `examples/suites/benchmark-traps.yaml` (30 EN/ID traps, 8 local-knowledge, 8 ambiguous tasks) answered by qwen2.5:7b, llama3.1:8b, gemma3:12b (`benchmark-traps-*.jsonl`, `answers-meta.json` with digests) and judged by qwen2.5:14b with `--isolate` on a cache-off private server (`judged-*/`, each with `provenance.json`); `traps.json` holds the pre-registered trap statistics, the post hoc re-count, the judge means; `claude-reading.md` is Claude's reading of the local-knowledge, wrong-scored trap and ambiguous answers. Pre-registered in `docs/prereg-traps.md`. |
| `traps-2.json`, `benchmark-traps-2/` | `scripts/measure_traps_2.py` | 2026-12-14 (S6p): `examples/suites/benchmark-traps-2.yaml` (40 new EN/ID traps) answered by llama3.1:8b, qwen2.5:7b, gemma3:12b on a cache-off private server, no judge; both scoring rules (lenient primary), the pre-registered tests, S6o re-scored lenient; `claude-reading.md` is Claude's reading of every lenient-wrong answer. Pre-registered in `docs/prereg-traps-2.md`. |
| `judge-ref.json`, `judge-ref/` | `scripts/measure_judge_ref.py` | 2026-12-14 (S6t): S6o's 48 saved local-knowledge answers judged again (no new answers) under A, S6o's suite unchanged, and B, `judge-ref/suite-b.yaml` (the same 16 cases with each task's source comment as `reference_answer`); judges qwen2.5:14b (primary) and gemma3:12b (secondary), `--isolate` on a cache-off private server (`<judge>-<a or b>-<model>/`, each with `provenance.json`); `judge-ref.json` holds the reproduction of S6o's scores, catch and false-flag counts with exact McNemar, and every answer's faithfulness under A and B. Ground truth: S6o's `claude-reading.md`. Pre-registered in `docs/prereg-judge-ref.md`. |
| `judge-strict.json`, `judge-strict/` | `scripts/measure_judge_strict.py` | 2026-12-14 (S6u): the same 48 saved S6o local-knowledge answers (third use, after S6o and S6t) judged in one session under A, S6o's suite unchanged, and C, `judge-strict/suite-c.yaml` (the same 16 cases with `rubric.strict_faithfulness: true`); judges qwen2.5:14b (primary) and gemma3:12b (secondary), `--isolate` on a cache-off private server (`<judge>-<a or c>-<model>/`, each with `provenance.json`); `judge-strict.json` holds catch and false-flag counts with exact McNemar, this session's A against S6t's saved A, every answer's faithfulness under A and C, and the named-error counts; `named-blind.jsonl` (rationales on the flawed answers, shuffled, no judge/condition/score), `named-labels.json` (a fresh Claude subagent's blind labels), `named-notes.md` (its borderline items), `named-prompt.md` (its instructions) and `named-key.json` (the join). Pre-registered in `docs/prereg-judge-strict.md`. |
| `traps-2-small.json`, `benchmark-traps-2-small/` | `scripts/measure_traps_2_small.py` | 2026-12-14 (S6s): the same suite answered by llama3.2:3b, qwen2.5:3b, gemma3:4b, no judge; per-model McNemar with Holm under both rules, boxed answers per language (also for S6p's answers), every answer under both rules. Pre-registered in `docs/prereg-traps-2-small.md`. |
| `traps-2-working.json`, `benchmark-traps-2-working/`, `benchmark-traps-2-rerun/` | `scripts/measure_traps_2_working.py` | 2026-12-14 (S6v): llama3.1:8b on the same suite with one sentence asking for step-by-step working (`-working/`), and on the unchanged prompts again in the same session (`-rerun/`, identical to S6p's 80 replies), no judge; each `answers-meta.json` lists the truncated ids; `traps-2-working.json` holds the paired tests against S6p's saved answers under both rules, the reading, the format split, reply shapes, the truncation and rerun checks, and every answer with working under both rules. Pre-registered in `docs/prereg-traps-2-working.md`. |
| `traps-2-neutral.json`, `benchmark-traps-2-neutral/`, `benchmark-traps-2-working-rerun/` | `scripts/measure_traps_2_neutral.py` | 2026-12-14 (S6w, the control arm for S6v): llama3.1:8b on the same suite with a neutral sentence of about the same length where S6v asked for the working (`-neutral/`), and S6v's prompts again in the same session (`-working-rerun/`, identical to S6v's 80 replies), no judge; each `answers-meta.json` lists the truncated ids and `input_tokens`; `traps-2-neutral.json` holds the paired tests (working against neutral, neutral against S6p) under both rules, the stated-answer test, the reading, reply shapes, the truncation and rerun checks, and every answer with the neutral sentence under both rules. Pre-registered in `docs/prereg-traps-2-neutral.md`. |
| `traps-3.json`, `benchmark-traps-3/`, `benchmark-traps-3-working/`, `benchmark-traps-3-neutral/` | `scripts/measure_traps_3.py` | 2026-12-14 (S6x): llama3.1:8b on 120 new EN/ID trap pairs (`examples/suites/benchmark-traps-3.yaml`, written by Claude, not checked by a native speaker) in three versions answered in one session: bare (`benchmark-traps-3/`), with S6v's working sentence (`-working/`) and with S6w's neutral sentence (`-neutral/`), no judge; each `answers-meta.json` lists the truncated ids and `input_tokens`; `traps-3.json` holds the primary test (Indonesian, working against neutral) and the registered secondary (English against Indonesian, bare) under both rules, the descriptive comparisons, the readings, reply shapes, the answer-found and truncation checks, the figure pooled with S6w, and every answer in each arm under both rules. Pre-registered in `docs/prereg-traps-3.md`. |
| `traps-3-models.json`, `benchmark-traps-3-models/` | `scripts/measure_traps_3_models.py` | 2026-12-17 (S6af): S6x's 120 bare trap pairs answered by aya-expanse:8b, mistral:7b, granite3.3:8b and phi4-mini:3.8b (none used here before), no judge; `answers-meta.json`'s `s6af` block holds the digests, Ollama version, case hash, each load's `n_ctx`, the cache-off count and the watchdogs' actions (none) (the top-level `date` and `digests` are measure_traps' per-call fields: the last model's start, and the digests of measure_family's seven models, not these four; the run's start, 08:15:18 by the PC's clock, is the author's record from a log outside the repo); `traps-3-models.json` holds per-model McNemar with Holm under both rules, aya-expanse:8b's contrast with the floor rule, format counts, the several-number check, the tests without cut tasks, every answer under both rules, and a labelled `post_hoc` block. Pre-registered in `docs/prereg-traps-3-models.md`. |
| `traps-3-id-check.json`, `traps-3-id-check/sheet.csv` (not there yet) | `scripts/traps_id_check.py lock` (the sheet), `analyse` (the JSON) | S6ag, registered 2026-12-17, not yet run: a native speaker's marks (`ok`, `awkward`, `differs`) on the 120 Indonesian trap versions of S6x's suite, made on the offline page `scripts/make_traps_id_check.py` writes (no model results shown), and the registered re-analysis of S6x's and S6af's saved answers on the pairs marked `ok`. Pre-registered in `docs/prereg-traps-3-id-check.md`. |
| `judge-strict-2.json`, `judge-strict-2/` | `scripts/measure_judge_strict_2.py` | 2026-12-14/15 (S6y): S6o's three models on 24 new EN/ID local-knowledge tasks (`examples/suites/benchmark-local-2.yaml`, written by Claude, fact sheets checked by Claude with web search, not by a person) (`judge-strict-2-*.jsonl`, `answers-meta.json`), every answer labelled W/ok before judging by two blind Claude (Opus) labellers (`label-blind.jsonl`, `label-key.json`, `label-prompt.md`, `labels-1.json`, `labels-2.json`, `labels-adjudication.json`, merged `labels.json`, `labels-meta.json`), then judged under A (the suite unchanged) and C (`suite-c.yaml`, `rubric.strict_faithfulness: true`) by qwen2.5:14b (primary) and gemma3:12b (secondary), `--isolate` on a cache-off private server (`<judge>-<a or c>-<model>/`, each with `provenance.json`); `judge-strict-2.json` holds catch and false-flag counts with exact McNemar, the guard, the agreed-labels subset, the post hoc cut-off comparison and every answer's faithfulness; `review-notes.md` the reviewers' item-level findings and errata; `power.json`, memory peaks. Pre-registered in `docs/prereg-judge-strict-2.md`; every label is an AI's. |
| `judge-strict-3.json`, `judge-strict-3/` | `scripts/measure_judge_strict_3.py`, `scripts/evalkit_reworded.py` | 2026-12-15 (S6z): S6y's 144 answers and labels (second use) judged by qwen2.5:14b under A, A′ (the default faithfulness wording reworded with the same criteria, via `scripts/evalkit_reworded.py`; recorded in each `a2` run's `provenance.json`), C and D (`suite-d.yaml`: C plus `rubric.claim_check: true`, 1,536-token cap), `--isolate` on a cache-off private server (`qwen2.5-14b-<a, a2, c or d>-<model>/`); `judge-strict-3.json` holds the three Holm-corrected primaries, false flags, the agreed-labels subset, score changes, run health, how D used its claims list and every answer's faithfulness under all four; `review-notes.md` the reviewers' reading of D's claims lists; `power.json`; `judge-memory.json`, memory peaks. Pre-registered in `docs/prereg-judge-strict-3.md`. |
| `judge-strict-4.json`, `judge-strict-4/` | `scripts/measure_judge_strict_4.py` | 2026-12-19 (S6ah): 144 new answers (qwen2.5:7b, llama3.1:8b, gemma3:12b) to `examples/suites/benchmark-local-3.yaml` (`judge-strict-4-<model>.jsonl`, `answers-meta.json`), the blind packet and key, both labellers' notes (`labels-1.json`, `labels-2.json`), the disagreement and its adjudication, `labels.json` (114 W, 30 ok) and `labels-meta.json`; qwen2.5:14b judgments under C (`suite-c.yaml`) and D (`suite-d.yaml`, C plus `rubric.claim_check`) in `qwen2.5-14b-<c or d>-<model>/`; `judge-strict-4.json` holds the two Holm-corrected tests of the cap (computed from D's replies), clean flags, the agreed-labels subset, D's run check, how D used its claims list and every answer's scores and caps; `cap-reading.md` a post hoc reading of the cap's catches; `label-prompt.md` the briefs; `power.json`; `answers-memory.json`, `judge-memory.json`, memory peaks. Pre-registered in `docs/prereg-judge-strict-4.md`. |
| `ambiguous-3.json`, `ambiguous-3/` | `scripts/measure_ambiguous_3.py` | 2026-12-20 (S6aj): llama3.1:8b on 64 new EN/ID ambiguous requests (`examples/suites/benchmark-ambiguous-3.yaml`, written by Claude, not checked by a native speaker) in four arms, each request plus an ask sentence or a neutral one in its own language (`en-ask/`, `id-ask/`, `en-neutral/`, `id-neutral/`, with `answers-meta.json`), no judge; also `suite-before-check.yaml` (the draft before the suite check) and `suite-check.md` (the check's findings, committed after the run), `power.json`, `label-brief.md`, both packets, the key, the translators' halves and their join, both labellers' halves and joins, the adjudication, `labels.json`, `labels-meta.json` and `answers-memory.json`; `ambiguous-3.json` holds the Holm family of three, the reading, the primary without the 15 leaning tasks, the gap change, the five sensitivity variants, reply shapes, counts per group (`by_group`) and each family test's unrounded p (`p_exact`), the last two added after the run. Pre-registered in `docs/prereg-ambiguous-3.md`; every label is an AI's (Claude Opus), none a person's. |
| `ambiguous-4.json`, `ambiguous-4/` | `scripts/measure_ambiguous_4.py` | 2026-12-20 (S6ak): llama3.1:8b on 64 new EN/ID ambiguous requests (`examples/suites/benchmark-ambiguous-4.yaml`, written by Claude, not checked by a native speaker) in five arms: English and Indonesian bare, both with S6aj's ask sentence, and Indonesian with a second ask wording (`en-bare/`, `id-bare/`, `en-ask/`, `id-ask/`, `id-ask2/`, with `answers-meta.json`), no judge; also `suite-before-check.yaml` (the draft before the suite check) and `suite-check.md` (the check's findings, committed with the registration), `power.json`, `label-brief.md`, both packets, the key, the translators' halves and their join, both labellers' halves and joins, the adjudication, `labels.json`, `labels-meta.json` and `answers-memory.json`; `ambiguous-4.json` holds the Holm family of six (noticed, empty echoes, the gap change with bare arms as the control), the readings, the two tests without the 21 leaning tasks, the five sensitivity variants, each arm's echoes, reply shapes and counts per group. Pre-registered in `docs/prereg-ambiguous-4.md`; every label is an AI's (Claude Opus), none a person's. |
| `ambiguous-5.json`, `ambiguous-5/` | `scripts/measure_ambiguous_5.py` | 2026-12-20 (S6al): S6ak's 64 EN/ID ambiguous requests (`examples/suites/benchmark-ambiguous-4.yaml`, unchanged, written by Claude, not checked by a native speaker) with S6aj's ask sentences in sailor2:8b, aya-expanse:8b and qwen2.5:7b (`en-ask/`, `id-ask/`, with `answers-meta.json`; gemma3:12b's `en-ask` answers are kept but not analysed, its `id-ask` arm stopped by the RAM watchdog), no judge; `answers-run.json` (the run record, rebuilt by hand after the stop, and marked so), `power.json`, `label-brief.md`, `prompts-as-given.md`, both packets (with llama3.1:8b's 128 S6ak ask-arm answers labelled again), the key, the translators' and labellers' quarters and their joins, the adjudication, `labels.json`, `labels-meta.json`; `ambiguous-5.json` holds the per-model family (Holm over three), the readings, the study reading, the tests without the 21 leaning tasks, the five sensitivity variants, llama3.1:8b's rows under both labelling passes, each model's gap minus llama3.1:8b's, echoes, reply shapes and counts per group. Pre-registered in `docs/prereg-ambiguous-5.md`; every label is an AI's (Claude Opus), none a person's. |
| `ambiguous.json`, `ambiguous/` | `scripts/measure_ambiguous.py` | 2026-12-15 (S6aa): S6o's three models on 40 new EN/ID ambiguous requests (`examples/suites/benchmark-ambiguous.yaml`, written by Claude, not checked by a native speaker), bare prompts, no judge; `ambiguous/` holds the answers, `power.json`, the labelling briefs (`label-prompt.md`), labeller 1's packet (`label-original.jsonl`), the translator's input and output (`translate.jsonl`, `translations.json`), labeller 2's English packet (`label-english.jsonl`), the key, both labellers' labels with reasons, the adjudication and the merged `labels.json`; `ambiguous.json` holds the primary (task-level sign-flip), per-model McNemar with Holm, the five registered sensitivity variants, counts per tag and a post hoc block (reply lengths, one-line replies, the primary test without llama3.1:8b). Pre-registered in `docs/prereg-ambiguous.md`; every label is an AI's (Claude Opus), none a person's. |

Reproducing a judge run with the CLI: since 2026-12-13 `evalkit judge`, `consistency` and
`pairwise` isolate an `ollama:` judge by default (README, What's next 7). The judge runs here
whose manifest says `"isolate": false`, or has no `isolate` field, were made before that; add
`--no-isolate` (and the manifest's `concurrency`) to reproduce one. The scripts call the
library, whose default is unchanged, or pass the flag themselves.

The repeats in `audit-s32-repeats.jsonl` were measured again on 2026-11-30: a helper script run by
hand while splitting the raw file overwrote the first measurement's records before they were saved
anywhere else (the generations, judgments and known answers were not touched). The re-measurement ran
the same step from a fresh load with the same seeds, and it gave the first run's figures in every
row of the report's consistency table and the same flag counts; the first run's records can't be
compared reply by reply. `scripts/measure_audit.py` now saves the repeats to their own file.

`uv run python scripts/measure_judge.py --summary FILE` prints a judge file's table, and
`--regrade FILE` re-parses every saved reply with the current parser and checks that each
judgment's outcome is unchanged. `uv run python scripts/measure_reliability.py --summary
docs/results/reliability-s4.json` recomputes the reliability table from the saved records with
the library's `PairwiseSummary`, `consistency` and `compare`. `uv run python
scripts/measure_report.py --summary docs/results/report-s5.json` rebuilds the fresh-vs-warm diffs
from the saved records with `diff_runs`, checks them against the saved ones and prints the table.
`report-s5/` was written by `uv run evalkit report examples/suites/everyday.yaml
runs/s5/judged-qwen2.5-7b-fresh runs/s5/judged-llama3.1-8b-fresh --name qwen2.5:7b --name
llama3.1:8b -o docs/results/report-s5` after the measurement, which leaves those run directories.

`uv run python scripts/measure_benchmark.py --summary docs/results/benchmark-s6.json` prints the
benchmark's tables from the saved records: checks by group and language, the reasoning-trap
answers against the suite's reference answers, the judge's means, failure modes, and the judge
against `examples/human_labels.csv` (Claude's labels of qwen2.5:7b's answers), with what changed
since `benchmark-s6-before-review.json`. The file is from the fifth of five runs on 2026-11-20
(local time; the files record UTC), all with byte-identical answers:

1. A pilot. After reading its answers, two tasks' judge criteria were corrected before the suite
   was committed: `*-five-words` said the two constraints can't both be met, which is wrong if the
   6 attractions come as a separate list; `*-tea-table` said "(caffeine is the one that matters
   here)", which the judge read as a rule against other rows. The judge's replies changed on those
   7 records and nothing else. The pilot's file wasn't kept.
2. and 3. The same prompts, byte-identical judge replies. The third was run so the judge
   manifests would point at the answers with `/` (the cache path in them was fixed later); it is
   `benchmark-s6-before-review.json`.
4. After the first review: `*-product` got a check that the last sentence is exactly the
   required one (`ends_with` passed "..., with Free shipping across Java."), the tip-length regex
   stopped counting a lone dash as a word, and `id-invoice-date`'s criteria now ask for the date
   format as the English ones do. The judge's replies changed on those 10 records and nothing
   else. Not kept.
5. After the second review: the last-sentence check also accepts a sentence end inside bold or
   curly quotes, an ellipsis, and up to 4 symbols (an emoji, a `>`) before the sentence; its
   remaining limits are written next to it in the suite. The judge's replies changed on the 4
   product records and nothing else.

Against the third run, 10 records have a different judge prompt and 9 a different reply (on
`id-product` qwen2.5:7b's judge happened to answer the same). On 7 of the 10 the check passed or
failed as before and only its wording changed; the verdict moved on 5 of those 7.

`uv run python scripts/measure_benchmark.py --summary docs/results/benchmark-s6-gemma.json
--against docs/results/benchmark-s6.json` prints the 2026-12-11 run's tables and, for qwen2.5:7b
and llama3.1:8b, which answers and judge replies differ from S6's (Ollama changed; the model
manifests are dated before S6, which didn't record digests). Its judge-vs-labels section compares
the judge with `examples/human_labels.csv` on qwen2.5:7b's new answers, 8 of which differ from the
labelled ones, and says so. `--against docs/results/benchmark-s6-gemma-alone.json` shows that
`gemma3:12b`'s answers and judge replies are the same as in its first run. The `gpu_at_start` in
the kept file includes memory held by `gemma3:12b` from an attempt that stopped on a missing
folder before judging (fixed in the script); every step still starts from a fresh load.

## The judge prompt versions

v1 is `src/evalkit/judge/prompt.py` as shipped (`JUDGE_PROMPT_VERSION = "1"`). The other two
differ from it only as follows.

**v2** (commit `9b9fc9f`) added a fourth rule to the system prompt:

> - Grade against what the request actually asks. Do not invent requirements it does not state,
>   and do not treat a matter of style as a broken instruction.

replaced the sentence introducing the check results with:

> Results of deterministic checks that code ran on this response. They are exact: use them instead
> of counting yourself, and never contradict one. A constraint marked PASS is met (a long sentence
> is still one sentence).

and replaced the line introducing the failure modes with:

> Failure modes. List a mode only for a clear failure you can point to in the response, not for
> something that could merely be better: a weakness that only costs a point is not a failure mode.
> Use [] if none applies.

**v3** (never committed as code) is the v1 text, except that the failure-mode list shows only
`intent_misread`, `hallucination`, `partial_completion` and `over_refusal`, with the same
descriptions as v1, and is followed by one more line:

> Broken length, format or language rules are not on this list: code checks those. They lower
> instruction_following instead.

The reply parser for v3 dropped any of the three checkable modes the judge still named; it never
had to (0 in all four conditions).
