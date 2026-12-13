# More of the benchmark where it found something: 30 traps per language. Written before the run (2026-12-13)

Committed before any model answered the new suite, so the method can't follow the answer.

**Question.** On S6's five reasoning traps, qwen2.5:7b was right 4 times in English and 2 times
in Indonesian on the same problems, and an exact paired test on its two flips gave p = 0.5
(README, Results). Over the three models since S6b, the five traps gave 10/15 right in English
and 7/15 in Indonesian. The README's "What's next" 2 asks for at least 20 traps per language
before calling the English/Indonesian gap a result, and for more of the two other groups where
the models failed most: local knowledge (places, transport, history) and ambiguous requests.

**The suite, fixed now:** `examples/suites/benchmark-traps.yaml` (92 cases; `benchmark.yaml` is
not changed, so S6-S6n stay reproducible). Written by Claude, not reviewed by a native speaker
or any person. A fresh Claude (Opus) instance checked every task's facts, arithmetic and
criteria first (web sources for the local facts); its findings were fixed before this file was
committed: the KRL-to-Bandung criteria (the Argo Parahyangan became the Parahyangan in February
2025; a slow chain of KAI commuter trains does reach Bandung, so "not directly" is the answer;
Whoosh's Karawang station), Borobudur asked by regency (several towns are "closest"), the
Netherlands' 2023 recognition of 17 August 1945 allowed, the rupiah range updated to 2025-2026,
required and optional parts split in two criteria, two Indonesian trap wordings that leaned
towards the trap ("potongan" = piece in the log problem; "bekerja sama" = cooperate), English
prompts now write rupiah the English way (Rp 11,000; "Rp 11.000" could read as 11), and the
dots in the Indonesian "9.11 atau 9.9" kept on purpose (a time reading too, noted in the suite).

- 30 reasoning traps, each asked in English and in Indonesian with the same numbers (60 cases),
  ending with an `Answer:` / `Jawaban:` line; every reference is a whole number or one word.
- 8 local-knowledge tasks (places, transport, history; 16 cases), sources in YAML comments.
- 8 ambiguous requests (16 cases).

**Method, fixed now:**

1. **Models:** qwen2.5:7b, llama3.1:8b, gemma3:12b (the three S6b families), Ollama 0.40.18,
   digests recorded in `docs/results/benchmark-traps/answers-meta.json`.
2. **Answers:** `measure_traps.py answer`: each model from a fresh load (everything unloaded,
   one warm-up request), temperature 0, seed 0, at most 1,024 tokens, one request at a time,
   no response cache, on a private server (127.0.0.1:11436, `LLAMA_ARG_CACHE_RAM=0`, so its
   prompt cache is off). A case that fails at the server is left out of the answers file and
   recorded. A run during which the RAM watchdog acts is invalid and is repeated.
3. **Judge:** qwen2.5:14b, `measure_traps.py judge`, which runs `evalkit judge` once per answer
   set from a fresh load: judge prompt v1, check results shown, temperature 0, seed 0, at most
   1,024 tokens, `--isolate` (the CLI default for an `ollama:` judge, one request at a time),
   `--no-cache`, on the same cache-off server; a run is refused unless the server log shows
   "prompt cache is disabled" for it. The judge is descriptive here; the primary statistic
   needs no judge.
4. **Trap scoring:** `measure_benchmark.final_answer` + `is_correct` (a number anywhere on the
   last `Answer:`/`Jawaban:` line with separators ignored, or the word; a reply with no such
   line is wrong). One change since S6, made now before any answer, from the fact check: a
   trailing ",00" / ".00" is also tried dropped (Indonesian accounting style "Rp 500,00" read
   as 50000 before; "US$49.00" likewise). Re-grading S6's, S6b's and S6e's saved answers with
   the new rule gives the same trap results, line for line. The primary statistic uses the scorer as it is; Claude
   reads every trap answer it marks wrong and the README lists any misreading, without
   changing the primary number.
5. **Primary statistic (one):** for trap task t and model m, d(t, m) = right in English (1/0)
   minus right in Indonesian (1/0). **G = mean over tasks of the mean over the three models of
   d(t, m)**, the pooled English-minus-Indonesian accuracy gap. A task counts only if all three
   models answered both its cases (a dropped task is reported).
   - **Test:** exact two-sided paired permutation (sign-flip) test over tasks on
     s(t) = sum over models of d(t, m): under H0 each task's s(t) is as likely to be +s as -s.
     95% interval for G: seeded percentile bootstrap over tasks (10,000 resamples, seed 11).
   - **Decision (alpha 0.05):** p < 0.05 and G > 0: "on these 30 traps the three models,
     together, answered the Indonesian versions wrong more often than the same English ones".
     p < 0.05 and G < 0: the opposite. Otherwise: "no evidence of a gap at this size", with the
     interval, and "a pooled gap of 0.2 or more is unlikely" only if the interval's upper end is
     below 0.2.
6. **Secondary, per model (3 tests):** exact McNemar test (two-sided binomial on the discordant
   pairs), Holm's correction across the three models at 0.05; gap with a 95% bootstrap interval
   over tasks. Reported as evidence only where Holm rejects.
7. **Descriptive, not tested:** accuracy per model and language; replies with no answer line
   per language; S6's 5 traps + these 30 pooled (35 tasks); the judge's means per model, group
   and language, and the count of answers with `faithfulness` 1-2 per group; for the
   local-knowledge group, Claude's reading of all 48 answers (wrong or invented facts per
   answer, read before looking at the judge's scores), as in S6.

**Power, computed now** (`uv run python scripts/measure_traps.py power`, seeded simulation, 2,000
runs per row). Model: for each task and model, English and Indonesian disagree with probability
`discordant` (S6/S6b's 5 traps x 3 models: 5 of 15 = 0.33); when they disagree, English is the
right one with probability (discordant + gap) / (2 x discordant). Models are taken as
independent given the task, which is optimistic: if a problem is hard in Indonesian for all three
models at once, the effective sample is smaller.

| tasks | discordant | true gap | pooled sign-flip (alpha 0.05) | one model, McNemar (alpha 0.05/3) |
|---|---|---|---|---|
| 5 (S6) | 0.33 | 0.3 | 0.00 | 0.00 |
| 20 | 0.33 | 0.2 | 0.71 | 0.10 |
| **30 (this run)** | 0.33 | 0.1 | **0.30** | 0.04 |
| **30 (this run)** | 0.33 | 0.2 | **0.90** | 0.23 |
| **30 (this run)** | 0.33 | 0.3 | **1.00** | 0.71 |
| 30 | 0.2 | 0.1 | 0.48 | 0.04 |
| 40 | 0.33 | 0.1 | 0.41 | 0.05 |

**What this run can and can't detect.** With 30 tasks, the pooled test has about 90% power for a
true gap of 20 points (the size S6b's five traps suggested: 10/15 vs 7/15) and about 30% for 10
points; a 10-point gap would need well over 40 tasks. Per model, only a gap of about 30 points
has a fair chance (71%); a 20-point gap in one model will usually not be significant (23%). A
null result is therefore informative only about large gaps. Five traps (S6) could not reach
p < 0.05 at all, whatever the answers.

**Expectation, written now:** G > 0 (English better), point estimate between 0.05 and 0.20;
whether p < 0.05 is a toss-up. No per-model test rejects after Holm. Local knowledge: by
Claude's reading, at least one answer per model contains a wrong or invented fact. Ambiguous:
the judge's `instruction_following` mean below 3.5 for every model in both languages (S6:
qwen2.5:7b 3.20, llama3.1:8b 2.50).

**Commands, in order** (after the other agent's model jobs on 127.0.0.1:11435 have finished):

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6o.log
    uv run python scripts/measure_traps.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps.py judge --host http://127.0.0.1:11436 --log <that log>
    uv run python scripts/measure_traps.py summary --out docs/results/traps.json

**Edited after the run (2026-12-14), no change to the method:** the models folder in the
commands above was a local path and is now a placeholder. The analysis script gained, after
the run, a post hoc re-count of answers that state the right value off the `Answer:` line (reported as post hoc in the README), and its verdict and Holm
steps now use unrounded p values (a review fix; the primary p is 1.0 either way). The suite
note above that every reference is "a whole number or one word" missed two clock times
(13:20, 13:00 and their Indonesian forms).
