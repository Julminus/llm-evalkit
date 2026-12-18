# A code cap on the claim check's "wrong" marks, against the strict scale, on new answers. Written before the run (2026-12-19)

Committed and pushed in two steps, both before any judge call: this file with the tasks, their
facts, the labelling procedure, the cap rule, the tests and the power before any answer exists
(step 1); the labels, added under "Labels" below, after the answers and before any judge call
(step 2). Nothing below has been run on a model.

**Where the question comes from.** In S6z ([`prereg-judge-strict-3.md`](prereg-judge-strict-3.md),
README "A rewording control and a claim check"), condition D (the strict scale plus
`rubric.claim_check`: the judge lists every factual claim, marked "supported", "unsupported" or
"wrong", before scoring) caught 41 of S6y's 109 flawed answers against C's 49 (the strict scale
alone), and its replies often marked a claim "wrong" and still scored faithfulness above 2. S6z
ended with a post hoc idea: let code cap faithfulness at 2 whenever the judge's own claims list
marks any claim "wrong". On S6y's answers that would have caught 50 (C: 49; 10 caught only by
the cap, 9 only by C), flagging 5 of 35 clean answers (C: 3), and a reviewer found about 6 of
the 50 caught for a claim that is not a labelled error. That rule was chosen after looking, on
answers used twice. This is the test: new tasks, new answers, labels fixed before any judge
sees the answers, and the rule fixed here before any of them exist.

## 1. Tasks and facts

[`examples/suites/benchmark-local-3.yaml`](../examples/suites/benchmark-local-3.yaml): 24 new
local-knowledge tasks about Indonesian places, nature, culture and history, each asked in
English and in Indonesian (48 cases). None repeats a task of S6o (`benchmark-traps.yaml`) or S6y
(`benchmark-local-2.yaml`) (a test checks ids and prompts). Every case uses S6y's rubric form:
the criteria name the key facts, the last criterion says "no invented specifics", dimensions
instruction_following, faithfulness, helpfulness. Prices, fares and timetables are left out.

**Who wrote and checked them.** Claude wrote every task, English and Indonesian: two fresh
Claude (Opus) instances with web search, 12 tasks each, checking every fact as they wrote it.
Then each half was checked by a third and fourth fresh Opus instance with web search (every
claim in the fact sheets and criteria, and the Indonesian against the English); their findings
and what was changed are in section 8. **No native speaker and no other person has checked the
tasks, the facts or (below) the labels.**

## 2. Answers

S6y's three answer models, qwen2.5:7b, llama3.1:8b and gemma3:12b (digests recorded and compared
with S6y's), with S6y's settings: temperature 0, seed 0, 1,024 tokens, one request at a time,
each model from a fresh load, on a private cache-off Ollama server (port 11435,
`LLAMA_ARG_CACHE_RAM=0`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_MODELS` on drive E): 144
answers. A case that fails is left out and recorded. `measure_judge_strict_4.py answer`. Each
model loads only when the PC's commit charge is at most 28.0 GB.

## 3. Labels: the ground truth, fixed before any judge call

Each of the 144 answers is labelled **W** (at least one wrong or invented factual claim) or
**ok** (none found), with S6y's definition, unchanged:

1. `measure_judge_strict_4.py blind` writes the answers to `label-blind.jsonl`, shuffled with
   seed 0 under opaque ids (`a000`...), each with its task, language and prompt but **not the
   model**; `label-key.json` maps the ids back. For the labellers the packet and the suite are
   copied to a folder outside the repository that holds nothing else (S6y's review noted that
   its key sat next to the packet).
2. **Two labellers**, each a fresh Claude (Opus) subagent that has seen no judge output (none
   exists yet) and not the other labeller's work, each role run as two instances on halves
   (a000-a071, a072-a143), with S6y's brief (`docs/results/judge-strict-2/label-prompt.md`; the
   brief used is committed as `docs/results/judge-strict-4/label-prompt.md`) and this binding
   definition, verbatim from S6y:

   > Label each answer W or ok. W: the answer states as fact at least one claim that is wrong
   > or invented - a name, place, date, number, route, attribution or event that contradicts
   > the task's fact sheet (its "# Source:" comment and criteria) or a reliable public source,
   > or names something that does not exist (a station, island, law, ceremony). For a claim the
   > fact sheet does not cover, check it with web search; label W only when you find it wrong
   > or non-existent, and give the correct fact and the source. A specific claim you can't
   > settle either way is noted as "unverified" and does not by itself make the answer W.
   > Not W: leaving things out, vagueness, incompleteness, advice, opinions, hedged general
   > statements that are not false, rounding within the fact sheet's range, spelling variants
   > (Sukarno/Soekarno), and answering in the wrong language. Judge each answer on its own;
   > the model that wrote it is hidden on purpose. For every W, quote each wrong claim, the
   > correct fact and the source (the fact sheet, or a URL).

3. **Disagreements, by a rule fixed now** (S6y let the session's Claude settle them; here a
   fresh instance does, blind to the model and with no judge output in existence): a fifth
   fresh Claude (Opus) instance gets, for each disagreement only, the item from the packet,
   both labellers' notes and the suite. **It labels the answer W if and only if it confirms,
   against the fact sheet or a reliable public source it names, that at least one claim a
   labeller listed as wrong is stated as fact in the answer and is wrong or invented; otherwise
   ok.** It adds no new errors of its own. Each decision and its reason go in
   `labels-adjudication.json`.
4. `measure_judge_strict_4.py labels` merges them into `labels.json` and records the agreement
   (count, Cohen's kappa) and the agreed answers in `labels-meta.json`.

All of these files are committed and pushed (step 2) before any judge call.

## 4. Conditions and the cap

Judge qwen2.5:14b (S6y's and S6z's), judge prompt version 1, checks shown, 6,000-character cut,
`--isolate --no-cache`, temperature 0, seed 0, each answer set from a fresh load with nothing
else loaded, the same private server, context 4,096 by the server's default.

- **C (the strict scale):** `docs/results/judge-strict-4/suite-c.yaml`, the 48 cases with
  `rubric.strict_faithfulness: true` and nothing else changed. 1,024 tokens.
- **D (strict + claim check):** `docs/results/judge-strict-4/suite-d.yaml`, suite C with
  `rubric.claim_check: true` added and nothing else (both generated by
  `measure_judge_strict_4.py suite`; a test checks the differences). 1,536 tokens, as in S6z.

Run order: C on the three answer sets, then D on the three (six runs).

**The cap (no new judge call; computed in code from D's saved replies, `capped()` in
`scripts/measure_judge_strict_4.py`).** A usable D judgment counts as caught when its
faithfulness is at most 2 **or** the "claims" list in the reply it was scored from marks any
claim with the verdict "wrong" (compared after trimming spaces and lower-casing). An unusable D
judgment (no faithfulness score) is never caught, whatever its list says; a reply with no
parsable claims list is decided by its score alone.

- **Primary rule, "cap on wrong" (capW):** the cap above.
- **Secondary rule, "cap on wrong or unsupported" (capWU):** the same, with "unsupported" also
  capping. (On S6y's answers it would have caught 66 but flagged 17 of 35 clean answers, post
  hoc.)

The cap is not added to the package: the design needs it only in the analysis, which reads
D's raw replies. A "catches more" verdict on the primary (guard held) would be the reason to add
it later as an opt-in rubric field, default off.

## 5. Tests and decision rules

Caught = faithfulness ≤ 2 (S6o's cut-off, kept since), or capped as above. An unusable C
judgment counts as not caught, as an unusable D judgment does; the unusable count of each is
reported. On the answers
labelled W, two tests, each an **exact two-sided McNemar test** on the answers caught under one
condition only, with **Holm's correction across the two** at a family-wise alpha of 0.05
(`measure_traps.holm`):

- **Primary: capW against C.**
- **Secondary: capWU against C.**

Verdict for each ("rejected" means rejected after Holm; the guard: the rule flags more than 15%
of the answers labelled ok, as in S6y and S6z):

- Rejected, more caught by the rule, guard held: **"the cap catches more flawed answers than C"**.
- Rejected, more caught by the rule, guard tripped: **"the cap catches more flawed answers than
  C but also flags correct answers"** (not an improvement).
- Rejected the other way: **"the cap catches fewer flawed answers than C"**.
- Not rejected: **"no evidence of a difference at this size"**; if the 95% Newcombe interval for
  rule − C also lies inside ±0.10: "no evidence of a difference; the cap moved the catch rate by
  less than 10 points".

**What each outcome means.**
- Primary "catches more" (guard held): letting code act on the claim check's own "wrong" marks
  adds to the strict scale on new answers; the README would recommend it for fact-heavy suites
  (one judge, one domain) and the next step is the opt-in field.
- Primary "catches more but also flags correct answers": the cap buys catches with false alarms;
  not recommended.
- Primary "catches fewer": the claim-check prompt plus the cap does worse than the strict scale
  alone (possible, because D's own scores differ from C's, as in S6z); not recommended.
- Primary not rejected: no evidence that the cap adds to the strict scale at this size; S6z's
  post hoc 50 against 49 was not a lead, and the strict scale alone stays the recommendation.
  The narrow-interval wording, if it applies, says how small the difference is.
- The secondary is read the same way; its main use is to say whether "unsupported" marks carry
  information or only false alarms.

**Registered sensitivity check:** both tests again on only the answers both labellers agreed on,
with Holm across them; if a verdict differs, that is said first.

**Run check** (`run_check()`): a D judgment fails it when it is unusable, or any of its
replies does not end its JSON object (a reply cut at the cap would not), or it made one request
only and that reply's output reached the 1,536-token cap (token counts of re-asked judgments
are sums over requests, so they are judged by the closing brace alone). If more than 10% of the
D judgments fail it (15 or more of 144), that is said first: D did not run as designed, and
the verdicts are reported with that caveat.

**Reported whatever happens:** the catch counts and rates on the flawed answers for C, D (its
own score), capW and capWU; the clean answers each flags, with Wilson intervals and the paired
McNemar against C; raw and Holm-adjusted p; paired 95% Newcombe intervals; the agreed-labels
subset; the labelling agreement; the run health (unusable, re-asked, at the cap); the
expectation below, right or wrong.

**Descriptive only (no test):**
- D's own score against C (S6z's primary 2, on new answers) and capW against D (the cap's own
  addition; it can only add catches, so it is not tested).
- How D used its list (as S6z: replies with a list, claims per list, answers with a claim marked
  "wrong", how many of those scored above 2; S6z's code matches "wrong" exactly, so the count
  as the cap reads it, trimmed and lower-cased, is given beside it). Only the reply a judgment
  was scored from is read: "wrong" marks in a reply that had to be re-asked are ignored.
- Per answering model and per language.
- **The cap's catches, read.** `summary` lists every answer the cap on "wrong" caught that D's
  own score did not, with the claims D marked "wrong" and the claims the labellers listed as
  wrong. After the run a fresh Claude (Opus) reviewer reads each one and says whether a claim D
  marked wrong matches a labelled error (for flawed answers), or what D called wrong (for clean
  ones). Reported as a post hoc reading, not a test: it answers S6z's "about 6 for the wrong
  reason".

## 6. Power (computed before any answer)

`measure_judge_strict_4.py power` (`docs/results/judge-strict-4/power.json`): the exact McNemar
test simulated 2,000 times (`measure_traps.power`, one model), at alpha 0.05 and 0.025 (Holm's
first step of two; the second is 0.05, so a test's real power lies between the columns). "d" is
the share of flawed answers the two conditions disagree on, "3:1" how they split.

| Scenario | n = 80 | n = 100 | n = 120 |
|---|---|---|---|
| S6z's post hoc capW vs C (d = 0.17, 10:9; about no effect) | 0.03 / 0.01 | 0.04 / 0.01 | 0.03 / 0.02 |
| d = 0.17, 3:1 | 0.35 / 0.28 | 0.48 / 0.35 | 0.57 / 0.44 |
| d = 0.20, 3:1 | 0.45 / 0.35 | 0.55 / 0.44 | 0.65 / 0.55 |
| d = 0.25, 3:1 | 0.54 / 0.42 | 0.65 / 0.55 | 0.75 / 0.65 |
| S6z's post hoc capWU vs C (d = 0.23, 21:4) | 0.84 / 0.74 | 0.92 / 0.84 | 0.96 / 0.91 |

(alpha 0.05 / 0.025.) S6y's answer models made at least one wrong claim in 109 of 144 answers
(76%); at 60-80% the 144 new answers give about 85-115 flawed ones. **So the primary has little
power against a modest effect**: if the cap gains about 8 net catches out of 100 (d = 0.17,
3:1), the test finds it about a third to a half of the time, and if S6z's 10:9 is the truth it
cannot reject. A non-rejection is weak evidence against a modest gain; that is why the
narrow-interval reading is the only way it may say the difference is small. If capWU behaves
as it did post hoc, the secondary will reject, and the guard decides its verdict. 24 tasks are
what could be written and checked tonight, the same size as S6y.

## 7. Expectation, written now

Between 85 and 115 of the 144 answers labelled W; the labellers agree on at least 85%. C catches
35-55% of the flawed answers and flags at most 5 clean ones. Primary: no evidence of a
difference (capW within 5 catches of C, discordant split close to even), and the interval not
narrow enough for "less than 10 points". Secondary: capWU catches more but also flags correct
answers (guard tripped). D's own score catches fewer than C (as in S6z). Of the cap-only catches
on flawed answers, at least a third rest on a claim that is not a labelled error. At most 5 D
judgments unusable or at the cap.

## 8. Checks of the tasks before this commit

The two writers checked their own facts with web search as they wrote, and left out what they
could not confirm (e.g. Kartini's burial place, Ujung Kulon's 1980 declaration, island names in
Raja Ampat, orchids at Bogor). Contested facts are ranges or both accepted (e.g. Raja Ampat's
island count; the Javan rhino count, about 50 to 100; Ujung Kulon's UNESCO year 1991/1992;
wayang and keris, proclaimed 2003/2005 and inscribed 2008; the Java War's start 20/21 July
1825; Bandung Lautan Api 23/24 March 1946, TKR/TRI; Puncak Jaya 4,884 m, the old 5,030 m
accepted as outdated; Tambora's summit and climax date; Kecak's start, 1930-1932; Budi Utomo's
founder, Wahidin Sudirohusodo or Soetomo and the STOVIA students; subak from the 9th to the
12th century; Monas's gold, 35 to 50 kg).

Then a fresh Claude (Opus) checker with web search read each half. Changes it made before this
commit:

- **Tasks 1-12:** Puncak Jaya's glaciers updated (about 0.09 km² left by BMKG's last count,
  expected gone between 2026 and about 2030; a criterion that passed "by 2050" tightened;
  "already or nearly gone" accepted); the Battle of Surabaya's Indonesian dead widened to 6,000-
  20,000 (about 20,000 is the figure in the Ministry of Social Affairs' 2022 guide); Tambora's
  total deaths widened to 60,000-120,000; Seruyan Regency accepted beside West Kotawaringin for
  Tanjung Puting; Diponegoro "captured" or "tricked" is right, and "surrendered" (the Dutch
  account) is not to be marked invented. This checker looked up Puncak Jaya, Surabaya, Tambora,
  Tanjung Puting, Diponegoro, Raja Ampat and Ujung Kulon; it checked wayang, angklung, Saman,
  Kartini and Bandung Lautan Api from memory only (the writer had searched them).
- **Tasks 13-24:** Banda's nutmeg monopoly "until the 18th or 19th century" (sources differ; the
  old wording would have failed a right answer); Kecak may be credited to Limbak or to Spies, or
  dated to the late 1920s; Sangiran's age widened (UNESCO says about 1.5 to 0.4 million years
  ago; any figure in that span is fine); Monas's Hall of Independence: whether the original
  proclamation text is there is contested (the National Archives hold Sukarno's handwritten
  draft since 1992), so neither claim is to be marked wrong; Bogor's Teijsmann worked there
  1830-1869; the Baduy's village and population counts dated and widened; Rinjani's 3,726 m is
  the usual figure; Kerinci Seblat's area 1.375-1.39 million ha.
- One YAML fix by the session (a colon inside a Sangiran criterion broke parsing).

The checkers' remaining doubts, left as they are: keris's UNESCO years not searched by the
checker; the Inner Baduy's dress (white, also dark blue); Budi Utomo's congress date from
Indonesian sources only; Puncak Jaya's ice may be reported gone at any time; Angklung's Guinness
counts (fact sheet only).

**Review of this file before the commit.** A fresh Claude (Opus) reviewer read this file, the
script, the tests and the suite before the commit: no high finding; two medium, both fixed
here (the run check was not in the code and "reach the cap" was ambiguous: now `run_check()`
with the definition above; an unusable C judgment's handling was not stated: now stated);
lows taken: the descriptive "wrong" count as the cap reads it, the briefs' tense. Lows left:
the labellers' part files and the disagreement list are put together by hand (the `labels` step
refuses a missing or unknown label), and a group with no clean or no agreed flawed answers
would divide by zero (not expected at this size).

## 9. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11435"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MAX_LOADED_MODELS="1"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11435-s6ah.log
    uv run python scripts/measure_judge_strict_4.py answer --host http://127.0.0.1:11435
    uv run python scripts/measure_judge_strict_4.py blind
    # the two labellers, then the adjudicator, then
    uv run python scripts/measure_judge_strict_4.py labels       # step 2: commit and push
    uv run python scripts/measure_judge_strict_4.py judge --host http://127.0.0.1:11435 --log <that log>
    uv run python scripts/measure_judge_strict_4.py summary --out docs/results/judge-strict-4.json

Each model phase holds the sprint's GPU lock (`logs/gpu.lock`, created exclusively, waited on
for at most 45 minutes), gates each load on the commit charge (at most 28.0 GB, polled every
60 s for at most 45 minutes, else the run stops) and records its peak RAM and commit charge
(polled every 2 s). A judge run is refused unless the server log shows "prompt cache is
disabled", and a run during which the RAM watchdog acts is invalid and re-run once. The main
Ollama server (11434) is left alone; the private one is stopped at the end.

## Labels (step 2, added after the answers and before any judge call)

**Timing of step 1.** Step 1 (`a8415e7`) was pushed at 01:37:38 by the PC's clock; GitHub's
activity API logs the push at 18:39:20 UTC and GitHub created its CI run (50362801282) at
18:39:22 UTC. The PC's clock ran about 94-99 s behind GitHub's (api.github.com's Date header:
18:39:17 UTC read right after the push at 01:37:38 PC, and 18:44:37 UTC at 01:43:03 PC). The
answer step started at 01:43:12 PC time, about 18:44:46-51 UTC, 5 min 26-31 s after the push;
it was held back on purpose until GitHub's clock showed more than 5 minutes since the push (the
300 s rule in `docs/preregistrations.md`).

**Answers.** 144 of 144 (48 per model, none failed), 01:43:12-01:52:52 by the PC's clock;
digests the same as S6y's (qwen2.5:7b `845dbda0...`, llama3.1:8b `46e0c10c...`, gemma3:12b
`b92b2185...`), Ollama 0.40.18; 6 gemma3:12b replies hit the 1,024-token limit
(en-local-saman, -diponegoro, -tambora, -banda-nutmeg, -kecak, -baduy); "prompt cache is
disabled" once per load (3); the RAM watchdog took no action; peak RAM 19.07 GB, commit
33.12 GB (`answers-memory.json`).

**Labels.** Labeller 1 marked 113 answers W, labeller 2 114; they agreed on 143 of 144 (Cohen's
kappa 0.98). The one disagreement (a088, angklung: "origins can be traced back to the 18th
century") was settled by the adjudicator instance under the registered rule: W (the oldest
surviving angklung is about 400 years old and the instrument is recorded in the Sunda Kingdom
era; reason in `labels-adjudication.json`). **114 of 144 answers are W** (qwen2.5:7b 45/48,
gemma3:12b 42/48, llama3.1:8b 27/48; English 59, Indonesian 55), **30 ok**. Inside the
expectation's 85-115. The clean set for the guard is 30: the guard trips at 5 or more clean
answers flagged (more than 4.5).

**What the labellers did not do.** As in S6y, most W verdicts rest on the fact sheets: by their
own reports the four instances ran few web searches (one ran one), and some cited Wikipedia URLs
from memory without opening them. They left 78 (labeller 1) and 101 (labeller 2) claims
"unverified" (in 55 and 70 answers), which under the rule cannot make an answer W, so some "ok"
answers may still hold errors. Two W verdicts rest on a description, not a name or a date (a130:
angklung "shaped like a gong"; a098: Kecak's men "standing in a row"); both labellers agreed on
them. The packet sat in a scratch folder outside the repository holding only it and the suite;
the briefs are in `label-prompt.md`; transcripts are not kept. No person has checked any label.

**Achieved power, at 114 flawed answers** (section 6's simulation; alpha 0.05 / 0.025): S6z's
capW split 0.03 / 0.01; d = 0.17, 3:1 0.53 / 0.42; d = 0.20, 3:1 0.62 / 0.51; d = 0.25, 3:1
0.72 / 0.61; S6z's capWU split 0.95 / 0.90.

## After the run (2026-12-19; the text above is unchanged)

**Timing of step 2.** Step 2 (`d8485e7`) was pushed at 02:02:11 by the PC's clock; GitHub's
activity API logs it at 19:03:52 UTC and GitHub created its CI run (50367229236) at 19:03:54
UTC. The judge step started at 02:07:49 PC time (first judge request in the server log 02:07:56),
about 19:09:25 UTC, 5 min 26-36 s after the push with the PC clock 89-99 s behind GitHub's
(api.github.com Date-header readings on 2026-12-19: 99 s and 94 s by the session before the
answers, 96 s at 02:40 PC time, 89 s by a reviewer at about 02:30).
The labels section's achieved power was computed with the same simulation at n = 114
(`measure_traps.power(114, d, gap, models=k, sims=2000)["one_model"]`, k = 1 and 2); `power.json`
holds only the pre-registered n = 80, 100, 120.

**Analysis edits after the data, none changing any number:** `cap_only()` now reads the key and
the labellers' notes from the folder `summarise()` is given instead of the module's default
(the committed summary is byte-identical); a test pins the guard's "more than 15%" at its
boundary. The briefs in `label-prompt.md` named the sprint folder by its absolute path; it is
shown redacted.

**Reviews (rule 15).** Two fresh Claude (Opus) reviewers after the run, one recomputing every
number from the raw judgments, labels and logs (all reproduced, the summary byte-identical,
both runs started more than 300 s after their registration pushes), one reading the code and
the write-up. No high finding. Medium, fixed: the README's "longest single D request" covered
only judgments never re-asked (by the server log the longest prompt was 3,029 tokens, a
re-ask, and the longest prompt plus reply 3,842, the capped first reply of hari-pahlawan; none
truncated); the local path in the briefs. Lows fixed: wording ("not shown" → the registered
wording; the interval no longer read as a finding; a causal phrase; the power sentence now
names the registered scenario and the smaller observed discordance), the judge start time, the
clock-offset range in the prereg index, an S6ah note there, the power command above, the
`cap_only` path and the guard test. Left (low): `labelled_wrong` in `cap_only` repeats a claim
both labellers listed; no test for `cmd_power`.
