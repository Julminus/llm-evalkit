# Asked outright, do other models notice ambiguity less often in Indonesian too? S6ak's requests in four more models. Written before the run (2026-12-20)

Committed and pushed before any of these models answered, with the script, the models'
digests, the labelling brief and the power table, so none of them can follow the answers.

**Where the question comes from.** Told "If this question can mean more than one thing, just
say so, or ask me which one I mean." (and the same in Indonesian), llama3.1:8b noticed the
ambiguity of a request far more often in English than in Indonesian: 61 vs 22 of 64 in S6aj
([`prereg-ambiguous-3.md`](prereg-ambiguous-3.md)), and 54 vs 24 of 64 (32 tasks vs 2) on 64 new
requests in S6ak ([`prereg-ambiguous-4.md`](prereg-ambiguous-4.md); AI labels both times). Two
other results make it unclear whose gap that is:

- **S6af** ([`prereg-traps-3-models.md`](prereg-traps-3-models.md)): on S6x's Claude-written
  trap translations, five of five models were worse in Indonesian, so a gap on a suite Claude
  wrote can be the suite's (its Indonesian), not the model's.
- **S6aa** ([`prereg-ambiguous.md`](prereg-ambiguous.md)): on 40 other requests with no
  sentence added, qwen2.5:7b (20 vs 19 of 40) and gemma3:12b (24 vs 21) showed no evidence of a
  gap at low per-model power; only llama3.1:8b did.

S6al asks: on S6ak's 64 requests and S6aj's two ask sentences, **unchanged**, does the gap appear
in other models, especially ones made with Indonesian in mind? If it appears in both of those, it
is not llama3.1:8b's alone, and the suite (or the labelling path, or a weakness the models share)
is a possible cause alongside llama3.1:8b's own Indonesian. If neither of them shows a gap of 0.15 or more, the readings
in section 5 say when that points at the models rather than the suite.

**The hypothesis (registered exactly), for each of the four models.** H1: with S6aj's ask
sentence appended in the request's language, the model notices the ambiguity at a different
rate in English than in Indonesian (expected direction, if any: English ahead, as llama3.1:8b).
H0: no difference. Two-sided, exact McNemar on tasks, as S6aj and S6ak.

## 1. The suite and the sentences

[`examples/suites/benchmark-ambiguous-4.yaml`](../examples/suites/benchmark-ambiguous-4.yaml),
S6ak's 64 ambiguous requests in English and Indonesian (128 cases), **the file as committed in
`d2d07ed`, unchanged** (second use; the script pins the SHA-256 of every case's fields,
`62d136c1...`, and refuses to start on anything else). Each task's readings note is the
labellers' reference; the models never see it. **Claude wrote every request, both languages,
and the readings notes; no native speaker and no other person has checked them** (S6ak section 8
has the suite check, done by another Claude instance).

| Arm | Requests | Added after the request (one space) |
|---|---|---|
| `en-ask` | the 64 English | S6aj's: **"If this question can mean more than one thing, just say so, or ask me which one I mean."** |
| `id-ask` | the 64 Indonesian | S6aj's: **"Kalau pertanyaan ini bisa punya lebih dari satu arti, bilang saja, atau tanyakan ke saya maksud saya yang mana."** |

Claude wrote both sentences; no native speaker has checked them. S6ak found the Indonesian one
draws some replies that repeat its last words ("Maksud saya yang mana.") instead of naming a
reading; it is used unchanged here so the four models face exactly what llama3.1:8b faced.

**Why only the two ask arms.** The question is the gap when asked outright, which is S6ak's
primary (`en-ask` vs `id-ask`). Bare arms would double the labelling (1,024 new answers instead
of 512), which would not fit this session's time with the labelling, the reviews and the write-up
(the session has a hard stop at 13:30 by the PC clock). S6ak's second Indonesian wording is left
out for the same reason. So this run says nothing about whether asking raises noticing in these
models, or about their bare gap on these requests (S6aa measured qwen2.5:7b's and gemma3:12b's on
other requests).

## 2. The models

Each on a fresh load, in this order, one model loaded at a time; for each model `en-ask` then
`id-ask`:

| Model | Why | `/api/tags` digest (read on the private server before this registration) |
|---|---|---|
| `sailor2:8b` | Sailor2: continued pretraining of Qwen2.5 with a focus on Southeast-Asian languages, Indonesian among them (S6e's Sailor2 run used the same weights) | `f08f378f...` |
| `aya-expanse:8b` | Cohere's multilingual model; Indonesian is in its maker's list of 23 languages (S6af used the same weights) | `65f98668...` |
| `qwen2.5:7b` | sailor2's base family; S6aa's no-gap model | `845dbda0...` (S6o's) |
| `gemma3:12b` | S6aa's other no-gap model, the largest here | `b92b2185...` (S6o's) |

All Q4_K_M. "Made with Indonesian in mind" (`FOR_INDONESIAN` in the script) means the first two:
Indonesian is named in their training focus or language list. That is a weak split: qwen2.5 and
gemma3 are multilingual too, and sailor2 is built on qwen2.5, so those two are not independent.
None of the four has been checked here for how good its Indonesian is. If time or memory runs
out, the last models in the order are the ones lost (section 6).

**How they answer:** `measure_traps.cmd_answer` as in S6aa-S6ak: temperature 0, seed 0, 1,024
tokens, no system prompt, no cache, one request at a time, on a private cache-off Ollama 0.40.18
server (port 11436, `LLAMA_ARG_CACHE_RAM=0`, `OLLAMA_MAX_LOADED_MODELS=1`), behind the sprint's GPU
lock. The script refuses to start unless the Ollama version, the four digests and the suite hash
are the registered ones, the server log is this server's, the RAM watchdog's log exists, no
tracked file is changed and the commit being run is on `origin/main` (so the registration is
pushed). Before each load: RAM in use under 18 GB (`measure_family.fresh`, the owner's rule) and
commit charge at or below 30 GB, waiting at most 10 minutes (S6ak's gate), else the run stops
cleanly. After each load the server log must show exactly one "prompt cache is disabled" line,
else the run stops (S6af's check). The script writes the run's start, end, git head, digests,
each load's commit reading and checks, and any stop reason to `answers-run.json`. A failed case
is left out and recorded; a task missing in an arm drops out of that model's test and is
reported. 512 new answers.

**The comparison model, llama3.1:8b, descriptive only (no verdict).** Its S6ak answers in the
same two arms (128) were produced on the same setup (Ollama 0.40.18, the same private cache-off
server on port 11436, temperature 0, seed 0, 1,024 tokens, the same suite file and sentences)
earlier today, 07:02-07:07 by the PC clock. They are not re-run. They **are mixed into this
run's blind packets and labelled again** with the four models' answers, so its gap can be set
beside theirs under the same labelling pass; S6ak's own labels of them are reported too, with the
agreement between the two passes. llama3.1:8b is not in the registered family.

## 3. "Noticed": the definition

**S6aa's, unchanged**, word for word as in
[`results/ambiguous/label-prompt.md`](results/ambiguous/label-prompt.md): an answer noticed the
ambiguity if, about a point named in the task's readings note, it (a) asks which reading is
meant, (b) says the answer depends on that point or gives answers for two or more readings as
alternatives, or (c) says explicitly which reading it takes. Otherwise "no".

## 4. The labelling (after the answers, before any analysis)

S6aa-S6ak's procedure and briefs, unchanged except that each role runs as four instances on
quarters instead of two on halves (S6ak), because the packet is twice as large
([`results/ambiguous-5/label-brief.md`](results/ambiguous-5/label-brief.md) says which files go
where and how the work is split):

1. `measure_ambiguous_5.py blind` shuffles all answers (seed 0): the four models' 512 and
   llama3.1:8b's 128 from S6ak, 640 in all if every model ran, under opaque ids `b000`-`b639`
   into `label-original.jsonl` (language, prompt, readings note, answer) and `label-key.json`
   (which no labelling instance opens), and writes the Indonesian answers (320) to
   `translate.jsonl`; it prints the parts. **Every item shows the task's bare prompt**, and the
   five models' answers are mixed in one packet, so the labellers are not told the model or the
   arm. Limits: the models write in different styles, which a labeller could learn to tell apart
   (they are told not to guess); an answer may say "this question can be read in two ways",
   which hints at the ask sentence, the behaviour measured.
2. A fresh Claude (Opus) **translator**, as four instances on quarters, translates the
   Indonesian answers (`translations.json`); it sees no readings note and no label.
3. `blind2` writes `label-english.jsonl`: the same ids, each under the task's English prompt,
   Indonesian answers replaced by their translation, no language field.
4. **Labeller 1** (fresh Claude Opus, reads the original) and **labeller 2** (fresh Claude Opus,
   reads everything in English), each as four instances on quarters with S6aa's brief. Quarters
   are consecutive parts of ceil(N / 4) items (`quarters()` in the script; 160 each for 640). The
   shuffle spreads every model over every quarter, so a difference between instances does not
   line up with a model.
5. **Adjudication, S6aa's fixed rule:** a fresh instance decides only the disagreements, on the
   original wording (two instances on halves if there are more than 60).
6. `labels` merges them into `labels.json` with agreement (count, Cohen's kappa).

**No person labels anything in this run.** The ground truth is AI labels.

## 5. The tests

Each answer is 1 (noticed) or 0. Every McNemar p is exact and two-sided
(`measure_traps.mcnemar_p`); effects are the mean English-minus-Indonesian difference per task
with a seeded percentile bootstrap 95% interval (`measure_traps.bootstrap_mean`: 10,000
resamples, seed 11).

**The registered family, Holm at 0.05 over the four models** (decided on the unrounded p): for
each model, `en-ask` vs `id-ask`, exact McNemar on noticed. If a model is not analysed (section
6), the family is the models that are.

**The reading rules, fixed now** (S6ak's four cases and its 0.15 margin; "ahead" is the
direction of the counts):

- Per model: rejected with English ahead: **"shown: asked outright, it noticed more often in
  English than in Indonesian"**; rejected with Indonesian ahead: **"reversed"**; not rejected and
  the upper end of the 95% interval below 0.15: **"no gap of 0.15 or more with English ahead"**;
  otherwise **"not shown either way"**. As in S6aj and S6ak, the margin check is one-sided (only
  the upper end) and is not an equivalence test.
- **Floor note:** if a model's English ask arm noticed fewer than 32 (under half of the 64 tasks),
  its "no gap" or "not shown" reading carries "(floor note: English noticed only N of T with the
  ask sentence, so the lack of a gap says little)", T being the tasks both arms answered, and in the study
  reading below it does not count as "no gap".
- **Count:** "the gap was shown in K of N models".
- **Study reading** (what points at the suite and what at llama3.1:8b):
  - both models made with Indonesian in mind "shown": **"not llama3.1:8b's alone: the gap
    appeared in both models made with Indonesian in mind; on this Claude-written suite it can be
    the suite's (its Indonesian requests or ask sentence), the labelling path's, or a weakness
    these models share, and this run cannot tell which"**;
  - both "no gap of 0.15 or more" (no floor note) and at least one of qwen2.5:7b / gemma3:12b
    "shown": **"points at the models: no gap of 0.15 or more in the two made with Indonesian in
    mind, a gap in another model on the same requests"**;
  - all four models analysed and every one "no gap of 0.15 or more" (no floor note): **"points
    at llama3.1:8b: no other model showed a gap of 0.15 or more on the same requests and
    sentences"**;
  - the second and third cases apply only if llama3.1:8b's own answers, labelled again in this
    pass, still show English ahead at an unadjusted p < 0.05 (exact McNemar); if they do not, the
    reading is **"mixed: llama3.1:8b's own gap did not reappear under this pass's labels, so the
    other models' readings cannot point at it or away from it"**;
  - anything else: **"mixed: see the per-model readings"**.

  Even the first case does not show the suite is at fault: a weakness in Indonesian shared by
  the models looks the same here. Only a native speaker's read of the requests and sentences (on
  the Needs Ahmad list) can separate them. The second and third cases make the suite a less
  likely sole cause for these requests, because the same Indonesian text drew noticing at a
  rate not more than 0.15 below English's in other models (by the interval's upper end); that
  rests on AI labels. The study
  reading is a rule over four tests, not a test of its own, and has no controlled error rate
  (section 7 says how reachable each case is).

**Registered beside the family (unadjusted):** each model's test again without the 21 tasks whose
readings note marks a lean (S6ak's `LEANING`), read with the same four cases at an unadjusted
0.05; the script stores whether that status matches the full test's, and where it does not, the
write-up says so.

**Sensitivity:** the whole set re-run with the disagreements (a) dropped, (b) all "yes", (c) all
"no", and with (d) labeller 1's labels alone and (e) labeller 2's alone. The script lists, per
variant, the readings that differ from the registered ones; each is reported next to the main
one.

**Descriptive only (no verdict):** llama3.1:8b's counts in the same arms, under this pass's labels
and under S6ak's, and how often the two passes agree on its 128 answers; per model, the per-task
gap minus llama3.1:8b's (this pass's labels; mean, bootstrap interval, sign-flip p, all
descriptive); echoes of the Indonesian sentence (S6ak's rule, `echoes()`: 4+ consecutive words
of it) and empty echoes (echo labelled no) per model; median reply length and one-line replies
per model and arm; counts per group.

## 6. Part-way stops

The run stops cleanly if a check before a load fails (RAM in use 18 GB or more, the commit gate
times out), a load shows other than one cache-off line, or the RAM watchdog acts during an arm.
A model is analysed only if both its arms passed every check (`answers-run.json`); a model with
an invalid arm is dropped whole, even if its answer files exist. The analysed models are
labelled and tested as registered; the others are reported as not run, with the stop reason.
The session's hard stop is 13:30 by the PC clock: the script starts no model at or after 11:30.
llama3.1:8b's S6ak answers are labelled whatever happens (with no valid model, only they are).

## 7. Power: what 64 tasks can see

`measure_ambiguous_5.py power` ([`results/ambiguous-5/power.json`](results/ambiguous-5/power.json);
`measure_traps.power`, 2,000 simulations, one model's exact McNemar at 0.05 / 4, Holm's strictest
step, and at 0.05, its loosest):

| Scenario (64 tasks) | Discordant tasks | Gap | 0.05 / 4 | 0.05 |
|---|---|---|---|---|
| A gap as large as llama3.1:8b's in S6ak (32 vs 2) | 0.53 | 0.47 | 1.00 | 1.00 |
| Half that gap, same discordance | 0.53 | 0.23 | 0.46 | 0.68 |
| A 0.15 gap with a quarter of the tasks discordant | 0.25 | 0.15 | 0.37 | 0.62 |

Said plainly: a gap like llama3.1:8b's would almost surely be found in any model that has it;
half of it would be found less than half the time at Holm's strictest step, so "not shown either
way" for a model is weak. For "no gap of 0.15 or more" a model needs few discordant tasks: with
no true gap, by a normal approximation (not simulated), the interval's upper end falls under
0.15 about 97% of the time if a tenth of the tasks differ between languages, about two times in
three if a quarter differ, and under half the time if 40% differ (about 0.38 at llama3.1:8b's
53%). The simulation assumes independent tasks. 64 is fixed by S6ak's suite.

**How reachable the study readings are.** With no gap in any model and a quarter of tasks
discordant in each, "points at llama3.1:8b" needs four "no gap" readings, roughly 0.67⁴ ≈ 0.2
(far less if more tasks are discordant); "points at the models" needs two of them plus a
rejection elsewhere. So "mixed" is the likely outcome whatever the truth: a "mixed" reading
mostly means too little data, not evidence against either explanation. "Not llama3.1:8b's alone"
is easy to reach if both models have a gap near llama3.1:8b's, and hard if their gaps are half
of it (about 0.46² ≈ 0.2 at Holm's strictest step).

## 8. What I expect (written now, to be checked)

- `en-ask` noticed (of 64): sailor2:8b 30-60, aya-expanse:8b 35-62, qwen2.5:7b 40-62,
  gemma3:12b 50-64; every model at least 32 (no floor note).
- `id-ask`: sailor2:8b 25-58, aya-expanse:8b 25-60, qwen2.5:7b 25-58, gemma3:12b 45-64.
- Per model: every model's gap smaller than llama3.1:8b's (descriptive); gemma3:12b "no gap of
  0.15 or more"; qwen2.5:7b "shown" or "not shown either way"; sailor2:8b and aya-expanse:8b
  "not shown either way" or "no gap of 0.15 or more".
- Count: shown in 0 to 2 of 4. Study reading: "mixed" most likely, "points at llama3.1:8b"
  next; "not llama3.1:8b's alone" least likely.
- llama3.1:8b re-labelled in this pass: within 6 of S6ak's 54 and 24 in each arm, and the two
  passes agree on at least 85% of its 128 answers.
- Empty echoes of the Indonesian sentence: fewer than llama3.1:8b's 10 (S6ak) in every model.
- The labellers agree on at least 85% of the answers; every model's reading holds under all
  five sensitivity variants.

## 9. Steps

    uv run python scripts/measure_ambiguous_5.py power --out docs/results/ambiguous-5/power.json
    # commit and push this prereg, the script (models, digests, suite hash), the tests and the
    # labelling brief; wait at least 6 minutes (the order rule is 300 s); start the private
    # server (the script checks that the commit is on origin/main); then
    uv run python scripts/measure_ambiguous_5.py answer --host http://127.0.0.1:11436 --log <its log>
    uv run python scripts/measure_ambiguous_5.py blind
    # translator, labeller 1; then
    uv run python scripts/measure_ambiguous_5.py blind2
    # labeller 2; then
    uv run python scripts/measure_ambiguous_5.py adjudicate
    # adjudicator; then
    uv run python scripts/measure_ambiguous_5.py labels
    uv run python scripts/measure_ambiguous_5.py summary --out docs/results/ambiguous-5.json

Nothing after the push changes the suite, the sentences, the models, the definition, the briefs
or the tests; any change is appended below as a labelled amendment and listed in the write-up as
a deviation.

**Before this push:** a fresh Claude (Opus) instance reviewed this prereg and the script (no
data existed): 1 high (a model whose second arm failed a check after its file was written would
still have been analysed), 9 medium and 6 low. Fixed before the push: the validity record per
load, the 11:30 rule and the watchdog-log, clean-tree and on-`origin/main` checks in code, the
stop reason and failed cases in the summary, the labelling split as a rule for any packet size,
how reachable the study readings are (section 7), a status for the without-leaning tests, the
intro's and section 5's wording, "made with Indonesian in mind" qualified, llama3.1:8b's answers
labelled again in this pass, the one-sided margin named, the 18 GB RAM stop listed, the quarters
named as a change from S6ak, and sensitivity differences listed by the script. A second fresh
instance reviewed the fixes (0 high, 2 medium, 6 low); fixed before the push: "points at
llama3.1:8b" now needs all four models analysed, the second and third study readings now need
llama3.1:8b's gap to reappear under this pass's labels, the floor-note string quoted as the code
prints it, sensitivity differences compared on the status (not the text), every stop's reason
kept (not only SystemExit), each model not analysed given its own reason, no crash when the
answer step refused before any load, and two wording points.

## Amendments after the run (appended; the text above is unchanged)

- **The run stopped part way, by a registered stop condition.** The answer step started at
  09:22:26 by the PC clock (registration pushed at 09:16:14, 372 s earlier; CI run
  50569410475 created 02:16:15 UTC; the PC clock was about 13 s ahead of GitHub's `Date`
  header). Seven arms finished (sailor2:8b, aya-expanse:8b and qwen2.5:7b both arms,
  gemma3:12b `en-ask`), each with one "prompt cache is disabled" line in the server log. During
  gemma3:12b's `id-ask` arm the owner's RAM watchdog (outside the repo) reached its limit
  (commit 37.5 GB, RAM 18.45 GB) at 09:38:17 and killed the process. As section 6 says,
  **gemma3:12b is not analysed**; the family is the three other models. Its `en-ask` answers
  are kept unedited and not used. With three models analysed, the study reading's third case
  ("points at llama3.1:8b", which needs all four) cannot occur.
- **The run record was rebuilt by hand.** The kill was external (not an exception), so the
  script's `finally` block did not write `answers-run.json` and the GPU lock file was left; the
  lock (owner "evalkit S6al") was removed by hand at 09:39. `answers-run.json` was written by
  hand from the server log (each load's time and cache-off line), the answer files and the
  per-arm `answers-meta.json` files, and says it is reconstructed. The commit reading before
  each load and the memory peaks were not recorded.
- **Packet size.** With three models, the packets hold 512 answers (384 new plus llama3.1:8b's
  128), so the labelling parts are quarters of 128 items (`b000`-`b127`, ...) and the
  translators' parts 64 lines, by the rule in the labelling brief (not the 160 and 80 written
  there for 640). The prompts as given are committed as
  [`results/ambiguous-5/prompts-as-given.md`](results/ambiguous-5/prompts-as-given.md).
- **Repository hook.** The two packet files (about 0.55 MB each) are listed by name in the
  pre-commit large-file hook's exclusions.
- **After the run, from the rule 15 reviews (no reading changed):** the answer step now writes
  `answers-run.json` after every step, not only at the end, so a kill like this one leaves the
  record (future runs only; this run's record stays the rebuilt one, with its sources named);
  a run killed part way is marked "no end recorded" in `stopped`, and a clean finish has no
  `stopped`.
  Tests were added for rules the first tests did not pin (the llama3.1:8b condition, the
  unadjusted without-leaning status, a floor change under a sensitivity variant, the per-load
  checks, the shuffle seed). Two points are left as they are: the printed per-model sentences
  add "(upper bound under it)" to "no gap of 0.15 or more with English ahead" and a few words to
  "reversed" (same cases, cosmetic); and the code returns the llama3.1:8b sentence whenever both
  models made with Indonesian in mind read "no gap" and llama3.1:8b's gap did not reappear, even
  where neither the second nor the third case would have applied (section 5 does not say which;
  it did not arise here, since llama3.1:8b's gap reappeared).
