# Is llama3.1:8b's English-over-Indonesian trap gap a llama-family pattern or a one-model result? Written before the run (2026-12-14)

Committed and pushed before any model answered, so the method can't follow the answers.

**Where the question comes from.** S6p ([`prereg-traps-2.md`](prereg-traps-2.md), README "the
post hoc llama3.1:8b gap, tested on 40 new traps") found, as pre-registered, that llama3.1:8b
answered the Indonesian versions of 40 traps wrong more often than the English ones under the
lenient rule: 31/40 against 16/40, 16 tasks right only in English and 1 only in Indonesian,
McNemar p = 0.0003. qwen2.5:7b and gemma3:12b showed no gap. Under the strict rule llama3.1:8b
reversed (9 against 14), because 25 of its 40 English replies box the answer
("The final answer is: $\boxed{...}$") and 28 have no `Answer:` line of their own; none of its
Indonesian replies boxes. One model can't say whether this belongs to the model or its family.

## 1. The question and the models

**Question:** does the S6p gap show up in another llama model, and in models of other families
at a similar size? Models already on this PC (none pulled), Ollama 0.40.18, answered in this
order:

| Model | Family | Why |
|---|---|---|
| llama3.2:3b | llama (same as llama3.1:8b) | the family question |
| qwen2.5:3b | qwen | another family, same size range |
| gemma3:4b | gemma | another family, same size range |

The size confound is plain: all three are smaller than S6p's models (8B, 7B, 12B), so "the
other llama shows it" would also be "a 3B model shows it". The other two families at about
the same size are the control for that: if they show the gap too, it is not a llama pattern.

## 2. The suite used once already: what that does and doesn't affect

The suite is S6p's [`benchmark-traps-2.yaml`](../examples/suites/benchmark-traps-2.yaml),
unchanged (80 cases, 40 traps x EN/ID), scored with S6p's two rules, unchanged
(`final_answer_lenient` primary, `final_answer` strict beside it). It has been used once, and
its results are known (above). **What that doesn't affect:** the three models here have not
answered it, their weights were fixed long before the suite was written (published on
GitHub on 2026-12-14), and nothing about the suite or the scorers is changed after seeing S6p's
answers, so the new models' answers are a fresh test of them. **What it does affect:** the
question was chosen because S6p found a gap on this suite, so this run asks whether a known
result generalises across models, not across suites; any property of these 40 tasks that made
the Indonesian versions harder (wording by a non-native writer who knew the hypothesis, and
S6o's llama3.1:8b answers, when writing it) is carried over unchanged, so a gap here could
come from the suite rather than the language. A gap on this suite in another model is "on
this suite"; a new suite would be needed to separate suite from language. S6p's own result is
not re-tested here.

## 3. Method, fixed now

1. **Answers:** `scripts/measure_traps_2_small.py answer` (measure_traps' answer step, as in
   S6o and S6p): each model from a fresh load (everything unloaded, one warm-up request),
   temperature 0, seed 0, at most 1,024 tokens, one request at a time, no response cache, on a
   private server (127.0.0.1:11436, `LLAMA_ARG_CACHE_RAM=0`, prompt cache off), one model
   loaded at a time and unloaded after. Answers in `docs/results/benchmark-traps-2-small/`,
   digests in its `answers-meta.json`. A case that fails at the server is left out and
   recorded; a task with a missing case is dropped for that model and reported. A run during
   which the RAM watchdog acts is invalid and is repeated.
2. **No judge.** Trap accuracy needs none, and nothing here is about a judge's scores.
3. **Primary tests (three):** for each model, lenient rule, d = right in English (1/0) minus
   right in Indonesian (1/0) per task; exact two-sided McNemar test (binomial(n, 1/2) on the
   tasks where d is not 0); **Holm's correction across the three models at alpha 0.05**; 95%
   interval for the mean of d by seeded percentile bootstrap over tasks (10,000 resamples,
   seed 11). Per model: Holm rejects and more English-only tasks: "gap"; Holm rejects the
   other way: "reversed"; otherwise "no evidence of a gap at this size", with the interval.
4. **The answer to the question** (computed by `family_reading` from the three verdicts):
   - llama3.2:3b "gap", neither other: "consistent with a llama-family pattern" (one more
     llama, a smaller one, on this suite);
   - llama3.2:3b "gap" and another "gap": "not llama-specific";
   - llama3.2:3b not "gap", another "gap": "not a llama-family pattern";
   - no "gap": "not shown beyond llama3.1:8b", read with the power below (a 20-point gap in
     one model would usually be missed, so this would not show it is one model's alone).
5. **Beside it, not used for the decision:** the same tests under the strict rule; the pooled
   sign-flip statistic over the three models (descriptive).
6. **The mechanism S6p found, counted:** per model and language, the replies that contain a
   `\boxed{}` and the replies with no `Answer:`/`Jawaban:` line of their own (strict finds
   nothing); S6p's saved answers counted the same way for comparison (llama3.1:8b: 25 boxed
   and 28 without a line in English, 0 and 16 in Indonesian; qwen2.5:7b and gemma3:12b box
   none). Descriptive.
7. **A mechanical check instead of S6p's full reading:** every right-scored answer whose
   extracted answer holds more than one number is listed (a hedge or a written-out chain could
   pass by containing the reference). Claude reads those, and samples wrong-scored answers
   only to describe them; no answer is re-scored by reading.

## 4. Power, computed now

`uv run python scripts/measure_traps_2_small.py power`: `measure_traps.power`'s seeded
simulation (2,000 runs per row; for each task English and Indonesian disagree with probability
`discordant`; when they do, English is the right one with probability (discordant + gap) /
(2 x discordant)), one model's McNemar at alpha 0.05 / 3, Holm's strictest step (a model
tested after another rejection gets 0.025 or 0.05, so these are lower bounds). Discordance
0.425 is llama3.1:8b's in S6p (17 of 40 tasks); 0.27 its in S6o's lenient re-score. Smaller
models may disagree more often between languages, which (at a fixed gap) lowers power.

| discordant | true gap | power, one model, 40 tasks, alpha/3 |
|---|---|---|
| 0.425 | 0.375 (S6p's llama3.1:8b) | 0.95 |
| 0.425 | 0.30 | 0.69 |
| 0.425 | 0.20 | 0.26 |
| 0.425 | 0.10 | 0.05 |
| 0.27 | 0.20 | 0.45 |
| 0.27 | 0.10 | 0.06 |

**What this run can and can't detect.** A gap as large as llama3.1:8b's (37.5 points) in any
of these models would almost surely be found; 30 points about two times in three; 20 points
about one time in four (at S6p's discordance); 10 points almost never. So a "gap" verdict
means a large gap, and "no evidence" does not rule out a gap of 20 points.

## 5. Expectation, written now

llama3.2:3b boxes English answers too (at least 10 of 40 boxed in English, at most 2 in
Indonesian) and has a positive lenient gap, but Holm rejection for it is less likely than not;
qwen2.5:3b and gemma3:4b box few answers (at most 2 per language) and neither rejects. The
most likely reading is "not shown beyond llama3.1:8b". All three models answer fewer traps
right than S6p's larger models in both languages.

## 6. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6s.log
    uv run python scripts/measure_traps_2_small.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2_small.py summary --out docs/results/traps-2-small.json

**Timing note (2026-12-14, after the run; the text above is unchanged).** By this PC's clock
git recorded the accepted push of this file (`5a439eb`) at 02:04:53 +07:00 and the answer
step started (`answers-meta.json`, `date`) at 02:05:10, 17 s later. The PC's clock runs about
85 s behind GitHub's (measured with GitHub's activity API; Windows time service off), so GitHub's own push time reads later than
the start of the run; both times above come from the same clock, so the order holds.

**Analysis edits after the data (2026-12-14), none changing a number:** `summary` gained the
per-answer table under both rules (`trap_answers`, as S6p's has); the multi-number check now
keeps to trap cases (all 80 are); the pooled statistic no longer carries a verdict, since it
is descriptive here. `summary` gives the same per-model numbers before and after.
