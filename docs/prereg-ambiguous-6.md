# gemma3:12b on S6al's requests: the model the RAM watchdog stopped, run on its own. Written before the run (2026-12-21)

Committed and pushed before gemma3:12b answered in this run, with the script, the tests, the
labelling brief and the power table, so none of them can follow the answers.

**Where this comes from.** S6al ([`prereg-ambiguous-5.md`](prereg-ambiguous-5.md)) put S6ak's 64
ambiguous requests and S6aj's two ask sentences, unchanged, to four models. During gemma3:12b's
Indonesian arm the owner's RAM watchdog reached its commit limit (37.5 GB, 20 Dec 09:38) and
killed the run; as S6al's section 6 says, gemma3:12b was dropped whole and the family was the
other three. Its registered results: sailor2:8b **"shown"** (52 vs 40 of 64, 14 vs 2 tasks, p =
0.0042), aya-expanse:8b and qwen2.5:7b **"no gap of 0.15 or more with English ahead"** (p = 0.58
and 1.0), **"the gap was shown in 1 of 3 models"**, study reading **"mixed: see the per-model
readings"**. How much gemma3:12b's load added is not known exactly: S6al's rebuilt run record
says only that commit was at or below 30 GB (its gate) before every load, so the load and its
first arm added at least 7.5 GB; the author's log (PROGRESS.md, not in this repository) put commit
at about 27.4 GB before S6al's run, which would make it about 10 GB. (S6aa's three-model run, which
included gemma3:12b on a cache-off server like this one, peaked at 38.4 GB of commit from an
unrecorded start, so a cache-off gemma3:12b load can go past the watchdog's limit when the PC
starts high; hence the lower gate here.) Tonight the user's apps are closed and the PC
idles at about 19 GB of commit, so the load should fit under the watchdog's 37.5 GB.

S6an runs **gemma3:12b alone, on S6al's requests, arms, sentences, settings and weights**, labels
its answers by S6al's procedure, and completes S6al's registered family.

**The hypothesis (S6al's, registered exactly), for gemma3:12b.** H1: with S6aj's ask sentence
appended in the request's language, the model notices the ambiguity at a different rate in
English than in Indonesian (expected direction, if any: English ahead). H0: no difference.
Two-sided, exact McNemar on tasks.

## 1. What is the same as S6al, and what is not

The same: the suite file ([`examples/suites/benchmark-ambiguous-4.yaml`](../examples/suites/benchmark-ambiguous-4.yaml)
as committed in `d2d07ed`, pinned by the case hash `62d136c1...`), the two arms `en-ask` and
`id-ask` with S6aj's sentences, gemma3:12b's weights (`/api/tags` digest `b92b2185...`, S6o's,
S6aa's and S6al's), Ollama 0.40.18, temperature 0, seed 0, 1,024 tokens, no system prompt, a fresh
load per arm, one request at a time, a private cache-off server (port 11436,
`LLAMA_ARG_CACHE_RAM=0`, `OLLAMA_MAX_LOADED_MODELS=1`), the sprint's GPU lock, the check of one
"prompt cache is disabled" line per load, the watchdog-log, clean-tree and on-`origin/main`
checks, S6al's rule for a failed request (left out of the answers file and recorded; a task
missing in an arm drops out of the test and is reported; the load stays valid), the definition of "noticed", the four briefs, the reading rules, the floor note, the
sensitivity variants and the descriptive rows. **The code is S6al's**: the new script
[`scripts/measure_ambiguous_6.py`](../scripts/measure_ambiguous_6.py) imports
`scripts/measure_ambiguous_5.py` unchanged (last changed in `816c9b7`; since S6al's summary
commit `c768497` only its answer step changed, and S6am rebuilt S6al's summary byte-identical
from it) and calls its `noticed`,
`model_reading`, `overall`, `tests`, `blind_items`, `answered`, `not_run`, `by_group` and S6ak's
`paired`, `gap_status` and `arm_suite`.

Not the same, and why:

| | S6al | S6an |
|---|---|---|
| Models in the run | four, in order | gemma3:12b only |
| Commit gate before each load | at or below 30 GB, waiting at most 10 min | **at or below 24 GB, waiting at most 30 min** (S6al's load added about 10 GB; the watchdog stops at 37.5) |
| No arm started at or after | 11:30 (PC clock) | **09:00** (the GPU must be free by 09:30) |
| Run record | written after every step (since `9d199b7`) | the same, from the start; no `git_dirty` field (a changed tracked file stops the run before the record is written) |
| Earlier attempt in the folder | refused if an arm folder exists | refused if an arm folder **or** `answers-run.json` exists (so a retry cannot overwrite a stopped attempt's record) |
| Start rule | checked before each model | checked before each arm **and again after the commit wait** (which can last 30 minutes); by the PC clock an arm can start only between 00:00 and 09:00 |
| Packets | four models' 512 answers + llama3.1:8b's 128 S6ak answers | **gemma3:12b's 128 + llama3.1:8b's same 128 S6ak answers** (256) |
| Split per role | four instances on quarters (128 items each at 512) | **two instances on halves** (S6ak's split; 128 items each, S6al's load per instance) |

Also new, before the run: the PC's commit is checked by hand for any other large
`llama-server.exe` process; the user's main Ollama server (port 11434) is not touched.

**gemma3:12b's S6al English answers.** S6al kept its 64 `en-ask` answers unedited and unlabelled
([`results/ambiguous-5/en-ask/`](results/ambiguous-5/en-ask/)). This session has not opened them (a test reads that file
to compare, without printing it).
They are **not used**: both arms are generated afresh here, so that both arms of the test come
from one run. Descriptive only: how many of the 64 new English answers have exactly the same response text as the
kept ones (a fresh temperature-0 load on the same build reproduced answers exactly in S6g/S6k).

## 2. The labelling (after the answers, before any analysis)

S6al's procedure ([`results/ambiguous-6/label-brief.md`](results/ambiguous-6/label-brief.md)):
`blind` shuffles gemma3:12b's 128 answers and llama3.1:8b's 128 S6ak ask-arm answers (seed 0)
under opaque ids `b000`-`b255`, each under the task's bare prompt, so no instance is told the
model or the arm; a fresh Claude (Opus) translator (two instances on halves of the 128
Indonesian answers) translates the Indonesian answers; labeller 1 (original text) and labeller 2
(everything in English), each two fresh Opus instances on halves of 128; a fresh adjudicator
decides only the disagreements on the original wording (two on halves if there are more than
60); `labels` merges them. **No person labels anything.** S6al's three models keep S6al's labels
(not labelled again).

**Two labelling passes.** gemma3:12b's labels come from this pass; S6al's three models' from
S6al's. llama3.1:8b's 128 answers are in both packets (and in S6ak's), so its labels are the
bridge: the summary reports how often this pass agrees with S6al's pass and with S6ak's on those
128 answers (descriptive).

## 3. The tests

**The registered family: S6al's, completed.** Holm at 0.05 over the four models (decided on the
unrounded p): sailor2:8b, aya-expanse:8b and qwen2.5:7b with **S6al's committed labels and p as
they are** (0.00418, 0.581, 1.0), and gemma3:12b with this pass's labels: `en-ask` vs `id-ask`,
exact McNemar on noticed. Effect: mean English-minus-Indonesian per task with S6al's seeded
bootstrap (10,000 resamples, seed 11).

What that means, worked out now from S6al's committed p: **gemma3:12b is Holm-rejected exactly
when its p is under 0.05 / 3 = 0.0167** (if it is under sailor2:8b's 0.0042 it is first in line
and compared with 0.05 / 4; otherwise sailor2:8b is rejected first and gemma3:12b is compared
with 0.05 / 3). **S6al's three readings cannot change** under the four-model Holm: sailor2:8b's p
(0.0042) is under 0.05 / 4 wherever gemma3:12b falls, and aya-expanse:8b and qwen2.5:7b were not
rejected at a looser level. (A test pins both statements.)

**gemma3:12b's reading: S6al's four cases**, unchanged: rejected with English ahead **"shown:
asked outright, it noticed more often in English than in Indonesian"**; rejected with Indonesian
ahead **"reversed"**; not rejected and the 95% interval's upper end below 0.15 **"no gap of 0.15
or more with English ahead"** (one-sided, not an equivalence test); otherwise **"not shown either
way"**; S6al's floor note if English noticed fewer than 32 of the tasks.

**The count:** "the gap was shown in K of 4 models" (K is 1 or 2: sailor2:8b's stays).

**The study reading: S6al's rule over the four models, and what gemma3:12b can change (stated
before any answer).** S6al's first case needs both models made with Indonesian in mind
(sailor2:8b, aya-expanse:8b) "shown"; its second and third need both "no gap of 0.15 or more".
S6al found one of each, and neither can change. So **the study reading stays "mixed: see the
per-model readings" whatever gemma3:12b does**; the third case ("points at llama3.1:8b", which
S6al could not reach with three models) needed every model "no gap", and sailor2:8b already
rules it out. (S6al's condition on llama3.1:8b's own gap, needed only for the second and third
cases, is checked here in both passes, S6al's and this one's; it cannot change the reading.)
What gemma3:12b does change is the count and the description, read as follows (no new verdict):

- **"no gap of 0.15 or more"**: the gap was shown in 1 of 4 models; three of the four models in
  the family (aya-expanse:8b, qwen2.5:7b, gemma3:12b) noticed in Indonesian at a rate not more than 0.15
  below English's (each by a one-sided bound, on AI labels), sailor2:8b and llama3.1:8b did not.
- **"shown"**: the gap was shown in 2 of 4 models (sailor2:8b, gemma3:12b) besides llama3.1:8b; two
  models did not show it.
- **"not shown either way"** or a floor note: gemma3:12b adds nothing either way; the count stays
  1 of 4.
- **"reversed"**: gemma3:12b noticed more often in Indonesian; reported as such.

None of these says whose gap llama3.1:8b's is; that still needs a native speaker's read of the
requests and sentences (S6aj's item on the Needs Ahmad list).

**Registered beside the family (unadjusted):** gemma3:12b's test again without S6ak's 21 leaning
tasks, read with the same four cases at an unadjusted 0.05, with whether the status matches the
full test's (S6al's `tests`).

**Sensitivity:** the four-model family re-run with the disagreements (a) dropped, (b) all "yes",
(c) all "no", and with (d) labeller 1 alone and (e) labeller 2 alone, applying each rule to both
passes (S6al's labellers' files for the three, this pass's for gemma3:12b); the script lists,
per variant, the readings that differ from the registered ones. S6al's own variants already
move qwen2.5:7b's reading under three of them (S6al's README); that is S6al's finding, repeated
here, not new.

**Descriptive only (no verdict):** llama3.1:8b's counts in this pass, in S6al's pass and in S6ak's,
and the agreement of this pass with each on its 128 answers; gemma3:12b's per-task gap minus
llama3.1:8b's (this pass's labels); echoes and empty echoes of the Indonesian sentence; median
reply length and one-line replies per arm; counts per group; the count of identical response texts among the new
English answers against S6al's kept ones.

## 4. Part-way stops

The run stops cleanly if a check before a load fails (RAM in use 18 GB or more, the commit gate
times out after 30 minutes), a load shows other than one cache-off line, the RAM watchdog acts
during an arm, or the 09:00 rule is reached. gemma3:12b is analysed only if both arms passed
every check (`answers-run.json`). **If the run stops for any reason before both arms are valid
(the watchdog, the commit gate, a cache-off count other than one, an error that stops the
run, an interruption), one retry is allowed**, from scratch (both arms, fresh loads), under the same
conditions (commit at or below 24 GB, before 09:00); the stopped attempt's files are moved,
unedited, to `results/ambiguous-6/attempt-1/` and committed. A second stop of any kind is final: gemma3:12b is reported as not run, with the reason, and the
amendment says so. A stop before any model load (a refused pre-run check, the GPU lock or the
commit wait timing out, the 09:00 rule on the first arm) produces no answer and does not use up
the retry. If both arms passed every check, gemma3:12b is analysed even if something fails after
them (for example releasing the GPU lock); the record keeps that reason. If gemma3:12b is not analysed, nothing is labelled and S6al's results stand
as they are.

## 5. Power

`measure_ambiguous_6.py power` ([`results/ambiguous-6/power.json`](results/ambiguous-6/power.json);
S6al's scenarios, `measure_traps.power`, 2,000 simulations):

| Scenario (64 tasks) | Discordant | Gap | 0.05 / 4 | 0.05 / 3 (gemma3:12b's threshold) |
|---|---|---|---|---|
| A gap as large as llama3.1:8b's in S6ak (32 vs 2) | 0.53 | 0.47 | 1.00 | 1.00 |
| Half that gap, same discordance | 0.53 | 0.23 | 0.46 | 0.52 |
| A 0.15 gap with a quarter of the tasks discordant | 0.25 | 0.15 | 0.37 | 0.42 |

As in S6al: a gap like llama3.1:8b's would almost surely be found; half of it about half the time,
so "not shown either way" is weak; "no gap of 0.15 or more" needs few discordant tasks (by S6al's
normal approximation, about two times in three with no true gap and a quarter of tasks
discordant).

## 6. What I expect (written now, to be checked)

S6al's expectations for gemma3:12b, unchanged, plus this run's own:

- `en-ask` noticed 50-64 of 64 (no floor note); `id-ask` 45-64.
- gemma3:12b **"no gap of 0.15 or more with English ahead"** (S6aa found no evidence of a bare
  gap in it, 24 vs 21 of 40; S6al expected the same), so **"the gap was shown in 1 of 4 models"**
  and, as worked out above, study reading **"mixed: see the per-model readings"**.
- gemma3:12b's gap smaller than llama3.1:8b's (descriptive: the mean of `gap_minus_llama_gap`
  below 0); fewer empty echoes than llama3.1:8b's 10 in S6ak.
- gemma3:12b's reading the same under all five sensitivity variants and without the leaning
  tasks.
- The two labellers agree on at least 85% of the 256 answers; llama3.1:8b's counts in this pass
  within 6 of S6ak's 54 and 24 in each arm, and this pass agrees with S6al's pass and with S6ak's
  on at least 85% of its 128 answers.
- The new English answers identical in text to S6al's kept ones on at least 62 of 64.
- Peak commit during the run under 33 GB (19-21 GB now plus about 10 GB; a guess, since S6al's
  load was not measured exactly).

## 7. Steps

    # from the repository root (every path in the script is relative, as in S6al)
    uv run python scripts/measure_ambiguous_6.py power --out docs/results/ambiguous-6/power.json
    # commit and push this prereg, the script, the tests and the labelling brief; wait at least
    # 6 minutes after the push and after GitHub creates its CI run (the order rule is 300 s);
    # check commit <= 24 GB and no other large llama-server.exe; start the private server
    # (OLLAMA_HOST=127.0.0.1:11436 LLAMA_ARG_CACHE_RAM=0 OLLAMA_MAX_LOADED_MODELS=1
    # OLLAMA_MODELS=E:\ollama\models ollama serve); then
    uv run python scripts/measure_ambiguous_6.py answer --host http://127.0.0.1:11436 --log <its log>
    # stop the private server; then
    uv run python scripts/measure_ambiguous_6.py blind
    # translator, labeller 1; then
    uv run python scripts/measure_ambiguous_6.py blind2
    # labeller 2; then
    uv run python scripts/measure_ambiguous_6.py adjudicate
    # adjudicator; then
    uv run python scripts/measure_ambiguous_6.py labels
    uv run python scripts/measure_ambiguous_6.py summary --out docs/results/ambiguous-6.json

Nothing after the push changes the suite, the sentences, the model, the definition, the briefs
or the tests; any change is appended below as a labelled amendment and listed in the write-up as
a deviation.

**Before this push:** a fresh Claude (Opus) instance reviewed this prereg, the script and the
tests (no answer existed): 0 high, 5 medium, 12 low; it computed every one of the 2,145 possible
splits and confirmed that gemma3:12b is Holm-rejected exactly when p < 0.05 / 3 and that the
study reading is "mixed" for every outcome. Fixed before the push: the summary no longer
crashes when gemma3:12b is not analysed, the start rule is checked again after the commit wait,
the source of the memory figures, the retry rule for any stop, tests for every pre-run check (13
of 32 mutations survived before), a retry can no longer overwrite a stopped attempt's record,
and wording (the count line, "three of the four models in the family", a check rule for the gap
expectation, the docstring's commit). A second fresh instance
reviewed the fixed version (0 high, 2 medium, 5 low; 19 of 19 mutations of the script killed by
the tests); fixed before the push: a false remark about S6aa's memory peak (that run was cache-off
too, and its 38.4 GB peak was the whole three-model run's), S6al's rule for a failed request
stated, which stops use up the retry, and the labelling brief's "don't open any other file".

## After the run (appended; the text above is unchanged)

- **The run went as registered**, with no stop and no retry: the answer step was launched at
  05:47:59 by the PC's clock (its run record starts at 22:48:00 UTC; registration `34d1d3e` committed 05:41:14, push returned 05:41:18,
  CI run 50689992824 created 22:41:20 UTC; the PC was about 7 s ahead of GitHub's `Date` header);
  commit 18.6 and 18.7 GB before the two loads, one cache-off line each, no failed request, peak
  15.41 GB RAM / 31.44 GB commit, the watchdog did not act; the answers were committed in
  `59b0f4c`. No method, rule or reading changed.
- **Labelling.** Done as the brief says. Translator instance a added English glosses in
  brackets to some Indonesian expansions and example sentences and switched decimal and
  thousands separators (the brief says "add nothing"); the translation was used as written. The
  agents' part files were written with CRLF and no final newline; the repository's hooks
  normalised them in the data commit (no content change).
