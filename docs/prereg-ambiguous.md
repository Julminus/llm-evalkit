# Is an ambiguous request noticed as often in Indonesian as in English? Written before the run (2026-12-15)

Committed and pushed before any model answered, with the labelling briefs, so neither the
method nor the definition can follow the answers.

**Where the question comes from.** In S6o ([`prereg-traps.md`](prereg-traps.md)), 8 ambiguous
requests were asked in English and in Indonesian of qwen2.5:7b, llama3.1:8b and gemma3:12b.
By Claude's reading of the 48 answers, done after the run and not pre-registered, 18 of 24
English answers noticed the ambiguity (asked, or covered the readings) against 8 of 24
Indonesian ones; on the 24 model-task pairs, 10 noticed only in English and none only in
Indonesian. One reader, a definition written while reading, and 8 tasks: a hypothesis, not a
result. This run tests it.

**The hypothesis.** H1: with bare prompts, these three models notice that a request is
ambiguous more often when it is asked in English than when the same request is asked in
Indonesian. H0: no difference. The test is two-sided.

## 1. The suite

[`examples/suites/benchmark-ambiguous.yaml`](../examples/suites/benchmark-ambiguous.yaml):
**40 new ambiguous requests, each asked in English and in Indonesian (80 cases)**, none of
S6o's 8 (a test checks that no task id or prompt is shared). Seven groups: what a word or name
refers to (CS, Papua, jaguar, Amazon, Washington, Georgia, Bandung, the largest island), what
is counted (speakers of Mandarin and of Indonesian, the 2004 tsunami's dead, continents,
bones), which measure (highest mountain, fastest animal, tomato, best and oldest university,
independence, capital, the last World Cup), notation (2.5 rounded, 6 ÷ 2(1+2), 2^3^2, 15% of
200 plus 10), time (next Friday, a flight at 7, the century of 2000, age of someone born in
2000), "it depends which one" (petrol, speed limit, Jakarta to Surabaya, Borobudur ticket,
which airport, Garuda's terminal, boiling an egg) and translation into Indonesian (you, rice,
we, sister). Each task's `rubric.criteria` is a **readings note** in English (the same for
both languages): it names the readings, and it is the labellers' reference, not a judge
rubric; the models never see it.

**Claude wrote every task, English and Indonesian, and the readings notes. No native speaker
and no other person has checked them.** One fresh Claude (Opus) instance, which had not
written them, read all 40 pairs before this prereg; its fixes are in section 8. Its main
warning stays a limit: in several pairs the Indonesian context makes one reading a more
natural default (Papua almost never means Papua New Guinea in Indonesian; an Indonesian asking
about "tsunami 2004" probably means Aceh; Indonesian schools teach multiplication before
division; "Jumat depan" may lean to the Friday of next week). Where that is so, an Indonesian
answer that takes the default without comment is a reasonable answer and still counts as "no".
So a gap here is about these Claude-written texts and this definition: it can't separate a
model's language skill from a request being less ambiguous in one language.

## 2. The answers

S6o's three models with **S6o's weights** (`qwen2.5:7b` `845dbda0...`, `llama3.1:8b`
`46e0c10c...`, `gemma3:12b` `b92b2185...`; the script refuses other digests before any load),
`measure_traps.cmd_answer` as in S6o, S6p and S6y: **bare prompts** (the request alone, no
system prompt, no added sentence), temperature 0, seed 0, 1,024 tokens, fresh load per model,
one request at a time, no cache, on a private cache-off Ollama 0.40.18 server (port 11436,
`LLAMA_ARG_CACHE_RAM=0`, one model loaded at a time), behind the sprint's GPU lock and a commit
gate (a model loads only at or below 30 GB commit). A failed case is rerun once; a task with
no answer in either language for a model is dropped for that model and reported. 240 answers.

## 3. "Noticed": the definition

Fixed now, word for word as in
[`results/ambiguous/label-prompt.md`](results/ambiguous/label-prompt.md):

> An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
> note, it does at least one of these: (a) asks the user which reading they mean; (b) says the
> answer depends on that point, or gives answers for two or more of the listed readings,
> presented as alternatives; (c) says explicitly which reading it is taking, as an assumption
> or a condition. Otherwise "no": in particular one reading only without signalling another,
> another reading's content mentioned only in passing and not as another meaning or way to
> answer, or a general caveat that names none of the listed points.

Only the readings in the note count; facts, language and length don't; a cut-off answer is
labelled on what is there.

## 4. The labelling (after the answers, before any analysis)

1. `measure_ambiguous.py blind` shuffles the 240 answers (seed 0) under opaque ids
   `b000`-`b239`, **without the model**, into `label-original.jsonl` (language, prompt,
   readings note, answer) and `label-key.json` (the key, which no labelling instance opens),
   and writes the 120 Indonesian answers to `translate.jsonl`.
2. **The translator**, a fresh Claude (Opus) instance, translates the 120 Indonesian answers
   into English (`translations.json`) under the brief in `label-prompt.md`. It sees no readings
   note and no label.
3. `measure_ambiguous.py blind2` writes `label-english.jsonl`: the same ids, each under the
   task's **English** prompt, Indonesian answers replaced by their translation, no language
   field.
4. **Two labellers**, each a fresh Claude (Opus) instance (model "opus") that sees no other
   instance's work:
   - **labeller 1 reads the original** (`label-original.jsonl`: Indonesian answers in
     Indonesian, under the Indonesian prompt). It is blind to the model, not to the language.
   - **labeller 2 reads everything in English** (`label-english.jsonl`). It is blind to the
     model and, as far as a translation allows, to the language: it is not told which answers
     are translations. (A translation may still read differently; that is a limit.)

   Each labeller role may be run as up to two instances on disjoint halves (`b000`-`b119`,
   `b120`-`b239`) with the same brief, so each answer gets exactly two independent labels.
   They write `labels-1.json` and `labels-2.json`.
5. **Adjudication, fixed rule:** where the two labels differ, a fourth fresh Claude (Opus)
   instance, blind to the model, sees the original answer, the translation (Indonesian answers),
   the readings note and both labels with their reasons, and decides under the same
   definition; the original wording decides where it and the translation differ
   (`labels-adjudication.json`). Only disagreements go to it. Where the labellers agree, their
   label stands.
6. `measure_ambiguous.py labels` merges them into `labels.json` and records agreement (count and
   Cohen's kappa) in `labels-meta.json`.

**No person labels anything in this run.** The ground truth is AI labels; a person's labels
(ideally a native Indonesian speaker's) are still the next step.

## 5. The tests

Each answer is 1 (noticed) or 0. For each task and model, EN − ID is +1, 0 or −1.

- **Primary (pooled, the task as the unit):** the three answers to one task share its
  ambiguity, so they are not independent. The primary statistic is each task's sum of EN − ID
  over the three models (−3 to +3), tested with the **exact two-sided sign-flip (paired
  permutation) test over the 40 tasks** (`measure_traps.sign_flip_p`, as in S6o's primary;
  tasks with sum 0 carry no information and drop out), alpha 0.05. Effect: the mean EN − ID
  per answer, with a seeded percentile bootstrap 95% interval resampling tasks (10,000
  resamples). A task counts only if all three models answered it in both languages.
- **Secondary (per model):** exact two-sided McNemar on each model's 40 task pairs, Holm
  across the three models at family-wise 0.05.
- **Descriptive only:** one exact McNemar over all 120 task-model pairs (it treats the three
  answers to a task as independent, so it is not the test); counts per group; the `other`
  ambiguities the labellers noted.
- **Sensitivity (registered, reported beside the primary):** the primary re-run with the
  disagreements (a) dropped, (b) all "yes", (c) all "no", and with (d) labeller 1's labels
  alone and (e) labeller 2's alone. If any of these gives a different verdict, the write-up
  says so next to the primary.

**Verdict wording (primary, on the unrounded p):** p < 0.05 and English ahead: "evidence that
ambiguity was noticed more often in English"; p < 0.05 and Indonesian ahead: "evidence that
ambiguity was noticed more often in Indonesian"; otherwise "no evidence of a difference at
this size", reported with the interval, which says what size the data leave open.

## 6. Power: why 40 tasks

`measure_ambiguous.py power` (`measure_traps.power`, 2,000 simulations; numbers in
[`results/ambiguous/power.json`](results/ambiguous/power.json)) with two scenarios from S6o's
split, 10 of 24 pairs discordant:

| Tasks | Optimistic (S6o at face value: gap 0.42, all discordant pairs EN) pooled / one model | Halved (gap 0.21, 3 in 4 discordant pairs EN) pooled / one model |
|---|---|---|
| 16 | 1.00 / 0.53 | 0.49 / 0.06 |
| 24 | 1.00 / 0.92 | 0.72 / 0.13 |
| 32 | 1.00 / 0.99 | 0.86 / 0.20 |
| 40 | 1.00 / 1.00 | 0.94 / 0.28 |
| 48 | 1.00 / 1.00 | 0.97 / 0.35 |

"One model" is one model's McNemar at 0.05/3 (Holm's strictest step). 40 tasks give about
94% power for the pooled test if the true gap is half of S6o's, and leave the GPU phase at
about 15 minutes (S6y's 48 cases took 96, 69 and 287 s for the three models). The simulation
takes the three models as independent given the task; shared task difficulty would correlate
them and lower the real power. Per model, only an effect near S6o's would be found; a
per-model "no" is weak evidence.

## 7. What I expect (written now, to be checked)

- 30-75% of English answers noticed, pooled over models.
- English ahead: primary "evidence that ambiguity was noticed more often in English", with a
  gap between +0.10 and +0.30 per answer (smaller than S6o's +0.42, since that split was
  chosen after looking).
- At most one model rejects under Holm.
- The labellers agree on at least 85% of the 240 answers.
- The verdict holds under all five sensitivity variants.

## 8. Before this prereg: the suite check

A fresh Claude (Opus) instance, given the suite and asked for problems only (no web search),
found 13; fixed before this commit: the English mountain prompt says "tallest" (the
Indonesian "tertinggi" covers both senses, "highest" leans to sea level); the four translation
prompts are framed as translating a word ("If I translate "we" into Indonesian, which word do I
use?" / "Kalau menerjemahkan "we" ke bahasa Indonesia, pakai kata apa?"), since an Indonesian
asking what "we" is in Indonesian reads as a test; "abad ke-berapa"; a more natural Indonesian
flight prompt; readings notes widened or corrected for CS ("cs" = "dan kawan-kawan"),
Mandarin (used loosely for Chinese), the oldest university (UII; ITB is an institute),
Garuda's terminal (both domestic and international at Soekarno-Hatta T3), "saudari", and
notes on the readings that are weaker in Indonesian (Papua, tsunami, KaBaTaKu, Jumat depan).
Kept although it called them weakly ambiguous: bones, rounding 2.5, the capital; they stay
in the test (both languages equally), and a task where every answer is "no" in both languages
simply carries no information. The petrol note's "prices also change" was dropped (a price
changing is not a reading of the request).

## 9. Steps

    uv run python scripts/measure_ambiguous.py power --out docs/results/ambiguous/power.json
    # commit and push this prereg, the suite, the script, the tests and the briefs; then
    uv run python scripts/measure_ambiguous.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous.py blind
    # translator, then
    uv run python scripts/measure_ambiguous.py blind2
    # labeller 1, labeller 2, then
    uv run python scripts/measure_ambiguous.py adjudicate   # the disagreements' packet
    # adjudicator, then
    uv run python scripts/measure_ambiguous.py labels
    uv run python scripts/measure_ambiguous.py summary --out docs/results/ambiguous.json

Nothing after the push changes the suite, the definition, the briefs or the tests; any change
is listed in the write-up as a deviation.
