# Does the English/Indonesian trap gap show up in four models never used here, one built for many languages? Written before the run (2026-12-17)

Committed and pushed before any model answered, so the method can't follow the answers.

**Where the question comes from.** Under the lenient answer rule, llama3.1:8b answered
Indonesian traps wrong more often than the same English ones twice, each time pre-registered:
31 right in English against 16 in Indonesian of S6p's 40 traps
([`prereg-traps-2.md`](prereg-traps-2.md), McNemar p = 0.0003) and 77 against 44 right of
S6x's 120 bare prompts (S6x's registered secondary, [`prereg-traps-3.md`](prereg-traps-3.md),
p < 0.0001). On S6p's 40 traps qwen2.5:7b and
gemma3:12b showed no gap, and three smaller models (llama3.2:3b, qwen2.5:3b, gemma3:4b, S6s,
[`prereg-traps-2-small.md`](prereg-traps-2-small.md)) showed none that survived Holm (two of
them +0.20, unadjusted p 0.057 and 0.039). Every model so far came from three families, all
chosen because they were already on this PC. This run asks the question of four models from
four other makers, one of them trained for many languages, Indonesian included.

## 1. The question and the models

**Question:** on S6x's 120 bare trap pairs, does each of four models never used in this
repository answer the Indonesian version wrong more often than the English one (lenient rule)?
And is the multilingual model's gap smaller than the other three's?

| Model (Ollama tag) | Maker | Why |
|---|---|---|
| aya-expanse:8b | Cohere | made for 23 languages, Indonesian among them: the only one of the four whose maker lists Indonesian as supported |
| mistral:7b | Mistral AI | a general model of similar size; no supported-language list naming Indonesian |
| granite3.3:8b | IBM | a general model of similar size; its card lists 12 languages, not Indonesian |
| phi4-mini:3.8b | Microsoft | a smaller general model; its card lists about 20 languages, not Indonesian |

(The language lists are from the model cards as remembered when writing this, not re-checked
online; Granite and Phi-4-mini are themselves described as multilingual, so the contrast is
"lists Indonesian" against "doesn't", not "multilingual" against "English-only".)

Answered in that order. All four were pulled on 2026-12-17 for pdp-rag-eval's S24s (as answer
generators there, another repository); none has answered anything in this one. **Disclosure:**
the session that started this run also ran S24s, where these four models answered Indonesian
questions about Indonesia's data-protection law, so it had seen how they did there; the
writer of this file did not read S24s's per-model results before writing section 6, but the
choice of models and of the hypothesis came from that session. Checked before
writing this: `git log --all --oneline -S <name>` in this repository finds no commit for
`aya-expanse`, `mistral`, `granite3.3`, `granite`, `phi4-mini` or `phi4`, and no file in the
working tree names them. Weights fixed by their Ollama digests (`/api/tags` on the private
server below, read before this commit; all Q4_K_M), pinned in the script, which refuses to
answer with any other:

| Model | Digest |
|---|---|
| aya-expanse:8b | `65f986688a01b456158c57b042bc48afcb85d060646a82d491d1c0a01375b10e` |
| mistral:7b | `6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf` |
| granite3.3:8b | `fd429f23b90980ed1bef53b990894e7b0199331f6ae90c5650240a7d5b70f1f7` |
| phi4-mini:3.8b | `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753` |

**What one model per kind can't say.** aya-expanse:8b differs from the other three in much
more than its language mix: its maker, its data, its instruction tuning, its chat template.
Size differs too (phi4-mini:3.8b is about half the others). So "aya-expanse:8b shows a smaller
gap" would be a fact about this model, consistent with multilingual training helping but not
evidence that it is the cause.

## 2. The suite: S6x's 120 traps, bare prompts, used once already

[`examples/suites/benchmark-traps-3.yaml`](../examples/suites/benchmark-traps-3.yaml),
unchanged: 120 trap tasks, each in English and Indonesian with the same numbers (240 cases),
the bare prompts only (no working or neutral sentence). Fixed by the SHA-256 of every
case's fields as loaded (id, language, prompt, system, context, rubric with the reference
answer, tags; `json.dumps([case.model_dump(mode="json"), ...], sort_keys=True)`),
`7310e107223effc014f22edf1703ad9fbb7c859f91d91f6e789c54d263a943c4` (line endings don't change
it; git blob `d3502789d0443b03a5bc16788e4d7ee0a209cc14`), which the script checks before any
load and again before scoring. Scored with S6p's two rules, unchanged: `final_answer_lenient` decides, `final_answer`
(strict) is reported beside it.

**Why this suite and not S6p's 40.** Power (section 5): at Holm's strictest step for four
models (alpha 0.05/4) and S6x's discordance (0.41), a 20-point gap is found 81% of the time
with 120 tasks and 21% with 40; a 27.5-point gap (S6x's llama3.1:8b) 99% against 52%. The
existing tooling already runs it (`measure_traps.cmd_answer` on any suite, both scorers).
S6p's 40 have been used at least four times (S6p, S6s, S6v, S6w); these 120 once.

**What the earlier use does and doesn't affect.** S6x had llama3.1:8b answer these prompts
(bare prompts: 77 right in English against 44 in Indonesian, of 120). These four models have not answered them, their weights
were fixed before the suite was published (2026-12-14), and nothing in the suite or the scorers
changes, so their answers are a fresh test. But the suite was written by Claude (four
instances, no native speaker has checked any of it), who knew S6p's hypothesis, so any
property of these 120 tasks that makes the Indonesian versions harder carries over: a gap here
is "on this suite", and a gap in every model would point at the suite as much as at the
models.

## 3. Method, fixed now

1. **Answers:** `scripts/measure_traps_3_models.py answer`, which calls measure_traps' answer
   step (as in S6o, S6p, S6s, S6x) once per model, in the order above: everything unloaded,
   then a fresh load with one warm-up request, temperature 0, seed 0, at most 1,024 tokens,
   one request at a time, no response cache. Private Ollama server only (0.40.18 on
   127.0.0.1:11435, `LLAMA_ARG_CACHE_RAM=0`, `OLLAMA_MAX_LOADED_MODELS=1`; the main server on
   11434 is not used), one model loaded at a time, unloaded after. Default context (the
   server's `llama_context: n_ctx` per load is recorded). Answers in
   `docs/results/benchmark-traps-3-models/`.
2. **Guards, checked by the script before the first load:** the four digests above; the
   case hash above; Ollama 0.40.18; the output folder doesn't exist; the `--log` file is this
   server's log (it has the `Listening on 127.0.0.1:11435` line); both watchdog logs exist.
   **Before each load:** committed memory at most 28 GB (read with `GlobalMemoryStatusEx`;
   if it can't be read, no load) and RAM in use under 18 GB (else it stops). **After each
   model:** exactly one "prompt cache is disabled" line in the server log for that model's
   load, else it stops. **Recorded in `answers-meta.json`** (`s6af`): the digests, the Ollama
   version, the case hash, each load's `n_ctx`, the number of loads whose server log says
   "prompt cache is disabled", every line either watchdog wrote other than a peak reading,
   and the list of problems found (`problems()`, which `summary` runs again and refuses to
   score an invalid run).
   **A run is invalid** if: any stop before all four models finish (a guard, a crash, a
   watchdog); either watchdog wrote any line other than a peak reading during the answers
   (an action, or a restart); the "prompt cache is disabled" count and the `n_ctx` count are
   not both exactly 4 (one load per model; a fifth means a reload mid-run); more than 2
   failed cases in any model; or the weights, cases or Ollama version are not the
   registered ones. **What then:** the folder is renamed `benchmark-traps-3-models-invalid-1`
   and kept, and the whole run (all four models) is repeated once into the registered
   folder; if the repeat is invalid too, there is no primary result, and both runs are
   described. Otherwise **one run per model, final**: no model is re-run because of its
   answers.
3. **Failed and cut replies.** A case that fails at the server (after evalkit's retries) is
   left out and recorded; a task with a missing case is dropped for that model and reported
   (more than 2 in a model make the run invalid, above). A reply cut at 1,024 tokens is
   scored as it stands (usually no answer, so wrong), as in S6p and S6x; the per-model counts
   are reported, and a descriptive re-run of the tests without every task that has a cut reply
   in any model.
4. **No judge.** Every reference is a whole number and both rules compare the extracted answer
   with it in code (`measure_benchmark.is_correct`); no model reads the answers.
5. **Primary tests (four):** for each model, lenient rule, d = right in English (1/0) minus
   right in Indonesian (1/0) per task; exact two-sided McNemar test (binomial(n, 1/2) on the
   tasks where d is not 0); **Holm's correction across the four models at alpha 0.05**; 95%
   interval for the mean of d by seeded percentile bootstrap over tasks (10,000 resamples,
   seed 11). Per model (S6s's wording): Holm rejects with more English-only tasks: **"gap"**;
   Holm rejects the other way: **"reversed"**; otherwise **"no evidence of a gap at this
   size"**, with the interval.
6. **The answer to the question** (`question_reading`): "shown in k of 4 new models" (named)
   when k ≥ 1 models get "gap"; otherwise **"not shown"**, read with the power below (a
   10-point gap would usually be missed, so "not shown" would not mean "no gap").
7. **Registered secondary: aya-expanse:8b against the others.** Per task (tasks all four
   models answered in both languages), aya-expanse:8b's d minus the mean of the other three's
   d; its mean, with a 95% percentile bootstrap interval over tasks (10,000 resamples, seed
   11). Interval entirely below 0: **"smaller: aya-expanse:8b's gap is smaller than the other
   three's mean"**; entirely above 0: **"larger"**; otherwise **"not shown"**. Not corrected
   for multiplicity with the primary tests (it is one further interval, reported as such).
   Each model's English right count on those tasks is reported beside it. **Floor rule:** a
   weak English leaves less room for a gap, so if the reading is "smaller" and
   aya-expanse:8b's English right count is more than 15 points (0.15 x tasks) below the other
   three's mean, the reading adds "but its English is more than 15 points below theirs, so
   this may be a floor, not support".
8. **Beside them, not used for any decision:** the same tests and contrast under the strict
   rule; the pooled sign-flip statistic over the four models (descriptive, no verdict);
   S6x's llama3.1:8b on the same bare prompts (77 against 44) for comparison only, no test
   across runs.
9. **Format, counted (descriptive):** per model and language, replies with a `\boxed{}` and
   replies with no `Answer:`/`Jawaban:` line of their own (S6s's `format_counts`). Every
   right-scored answer whose extracted answer holds more than one number is listed (S6s's
   mechanical check for hedges); Claude reads those, and may read wrong-scored answers to
   describe them, labelled post hoc; no answer is re-scored by reading.

## 4. Tooling

`scripts/measure_traps_3_models.py` (this commit) reuses `measure_traps` (answer step,
McNemar, Holm, bootstrap, power), `measure_traps_2` (the two rules, the per-answer table) and
`measure_traps_2_small` (verdict wording, format counts, the several-numbers check), all
unchanged; `tests/test_traps_3_models.py` checks the case hash, the digests' shape, Holm
across four, both readings, the contrast and its floor rule, the provenance parser, and that
each invalid condition above makes `problems()` refuse, on made-up data.

**Before this commit:** a fresh Claude (Opus) reviewer read this file, the script and the
tests (no model run). It found 2 high (`summary` would score a run `answer` had called
invalid; no rule for failed cases), 6 medium (cache lines counted in total, not per load;
checks only at the end; no rule for stops part-way; the hash left out the references; S24s
not disclosed and the "multilingual" contrast overstated; the contrast can't tell a gap from
a weak English) and 9 low. All high and medium were fixed above, and lows 9 to 16 except a
record of the watchdogs' process ids and the per-call watchdog note (the RAM watchdog's
lines are now read over the whole run instead).

## 5. Power, computed now

`uv run python scripts/measure_traps_3_models.py power`: `measure_traps.power`'s seeded
simulation (2,000 runs per row, all printed by that command; per task, English and Indonesian disagree with probability
`discordant`; when they do, English is the right one with probability (discordant + gap) /
(2 x discordant)), one model's McNemar at alpha 0.05/4, Holm's strictest step (a model tested
after another rejection gets 0.05/3 to 0.05, so these are lower bounds). Discordance 0.41 is
llama3.1:8b's on these bare prompts in S6x (49 of 120 tasks); 0.30 for a model that agrees
with itself more often across languages.

| discordant | true gap | power, one model, 120 tasks, alpha/4 | (40 tasks) |
|---|---|---|---|
| 0.41 | 0.275 (S6x's llama3.1:8b) | 0.99 | 0.52 |
| 0.41 | 0.20 | 0.81 | 0.21 |
| 0.41 | 0.15 | 0.48 | 0.09 |
| 0.41 | 0.10 | 0.17 | |
| 0.41 | 0.05 | 0.03 | |
| 0.30 | 0.20 | 0.95 | |
| 0.30 | 0.15 | 0.67 | |
| 0.30 | 0.10 | 0.25 | |
| 0.30 | 0.05 | 0.05 | |

**The secondary** (`contrast_power`, 2,000 runs, a normal approximation to the bootstrap
interval, so a guide only; models independent given the task), discordance 0.41: aya 0 vs
others 0.20: 0.84; aya 0.05 vs others 0.20: 0.61; aya 0 vs others 0.10: 0.32; aya 0.05 vs
others 0.15: 0.32.

**What this run can and can't detect.** A gap as large as llama3.1:8b's would almost surely
be found in any model; 20 points about four times in five; 15 points about half the time; 10
points rarely. "No evidence" for a model therefore does not rule out a 10- to 15-point gap.
The secondary finds aya-expanse:8b's gap smaller only when the difference is large (about 15
to 20 points or more).

## 6. Expectation, written now

Guesses, with numbers, so they can be wrong. Lenient rule, right of 120 (English / Indonesian):
aya-expanse:8b 75 / 70 (+0.04, no Holm rejection); mistral:7b 55 / 35 (+0.17, rejected);
granite3.3:8b 80 / 62 (+0.15, rejected); phi4-mini:3.8b 75 / 45 (+0.25, rejected). So the
question's reading "shown in 3 of 4 new models" (all but aya-expanse:8b), and the secondary
"smaller" (aya minus others about −0.15), which at that size has only about even odds of
being found. Fewer boxed answers than llama3.1:8b's (at most 10 per model and language),
and more cut replies for phi4-mini:3.8b and granite3.3:8b than for the other two.

**How I'll read it.** If "smaller" carries the floor note, it is not support for the
hypothesis. If aya-expanse:8b shows no gap and the others do, that fits multilingual
training helping, for this one model on this one suite; it doesn't show the training is the
cause (section 1). If every model shows a gap, aya-expanse:8b's included, the suite becomes a
likelier explanation than any one model (section 2). If no model shows one, the gap is "not
shown" beyond llama3.1:8b on these 120 tasks, which is not evidence that these models have
none.

## 7. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11435"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MAX_LOADED_MODELS="1"
    $env:OLLAMA_MODELS="<the models folder>"; ollama.exe serve   # stderr -> logs\ollama-11435-s6af.log
    uv run python scripts/measure_traps_3_models.py answer --log <that log>
    uv run python scripts/measure_traps_3_models.py summary --out docs/results/traps-3-models.json
