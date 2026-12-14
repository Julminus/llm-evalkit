# The stricter faithfulness scale on new local-knowledge answers. Written before the run (2026-12-14)

Committed and pushed in two steps, both before any judge call: this file with the tasks,
their facts, the labelling procedure and the test before any answer exists (step 1); the
labels, added under "Labels" below, after the answers and before any judge call (step 2).

**Where the question comes from.** In S6u ([`prereg-judge-strict.md`](prereg-judge-strict.md),
README "Is it the rubric? A stricter faithfulness scale"), the opt-in rubric field
`strict_faithfulness: true` (any wrong or invented factual claim caps faithfulness at 2) made
qwen2.5:14b catch (faithfulness <= 2) 10 of 26 flawed local-knowledge answers against 4 with
the default scale: 7 answers caught only under the strict scale, 1 only under the default,
exact McNemar p = 0.070, "no evidence of a difference at this size". Those were S6o's answers,
used for the third time, and the scale was written after reading S6t's rationales on them. So
the 7-vs-1 split is a reason to test, not a result. This is the test: new tasks, new answers,
new labels made before any judge sees the answers, and a rule fixed before any of them exist.

## 1. Tasks and facts

[`examples/suites/benchmark-local-2.yaml`](../examples/suites/benchmark-local-2.yaml): 24 new
local-knowledge tasks about Indonesian places, nature, culture and history (Kelimutu, Prambanan,
the Youth Pledge, Tana Toraja, Bromo and Yadnya Kasada, Pancasila, Nyepi, the Jakarta MRT and
the airport, National Batik Day, the proclamation, Rafflesia arnoldii, the Gili Islands, the
Wallace Line, the 2004 tsunami in Aceh, Krakatau in 1883, Kawah Ijen, the Minangkabau,
Yogyakarta's governor, Bunaken, Merapi in 2010, ondel-ondel, the Dieng Plateau, Majapahit,
Srivijaya), each asked in English and in Indonesian (48 cases). None repeats an S6o task (a
test checks ids and prompts). Every case uses S6o's rubric form: the criteria name the key
facts, the last criterion says "no invented specifics", dimensions instruction_following,
faithfulness, helpfulness. Prices, fares and timetables are left out on purpose.

**Who wrote and checked them.** Claude (the AI assistant used to build this project) wrote
every task, English and Indonesian. **No native speaker and no other person has checked the
tasks, the facts or (below) the labels.** Each task's source comment is its fact sheet, citing
public sources (Wikipedia, UNESCO, Indonesian law, news). Before this file was committed, two
fresh Claude (Opus) instances with web search checked every claim in the 24 fact sheets and
criteria and read the Indonesian against the English (12 tasks each); their findings and what
was changed are in section 7.

## 2. Answers

S6o's three answer models, qwen2.5:7b, llama3.1:8b and gemma3:12b (the digests are recorded and
compared with S6o's), with S6o's settings: temperature 0, seed 0, 1,024 tokens, one request at
a time, each model from a fresh load, on a private cache-off Ollama 0.40.18 server (port 11436,
`LLAMA_ARG_CACHE_RAM=0`, `OLLAMA_MAX_LOADED_MODELS=1`): 144 answers. A case that fails is left
out and recorded. Command: `scripts/measure_judge_strict_2.py answer`. Each model loads only when
the PC's commit charge is at most 28.0 GB (polled every 60 s, at most 30 min, else the run stops).

## 3. Labels: the ground truth, fixed before any judge call

Each of the 144 answers is labelled **W** (at least one wrong or invented factual claim) or
**ok** (none found), by this procedure:

1. `measure_judge_strict_2.py blind` writes the answers to `label-blind.jsonl`, shuffled with
   seed 0 under opaque ids (`a000`...), each with its task name, language and prompt but **not
   the model**; `label-key.json` maps the ids back.
2. **Two labellers**, each a fresh Claude (Opus) subagent that has seen no judge output (none
   exists yet) and not the other labeller's work. Each labeller role is run as two subagents
   with identical instructions, one on items a000-a071 and one on a072-a143 (so each answer
   gets exactly two independent labels). Each gets the suite file (fact sheets and criteria),
   its half of the packet and these instructions:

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

   They write `labels-1.json` and `labels-2.json` ({item: {label, wrong: [{claim, fact,
   source}], unverified: [...]}}).
3. **Disagreements** are settled by the session's Claude (the one running S6y), reading the
   answer, both labellers' notes and the sources, under the same definition; each decision and
   its reason goes in `labels-adjudication.json`. Only disagreements are adjudicated.
4. `measure_judge_strict_2.py labels` merges them into `labels.json` (model -> case -> W/ok)
   and records the agreement (count and Cohen's kappa) in `labels-meta.json`.

All of these files are committed and pushed (step 2) before any judge call.

## 4. Conditions and tests

- **A (the default scale):** `evalkit judge` on `benchmark-local-2.yaml` as committed.
- **C (the strict scale):** the same on `docs/results/judge-strict-2/suite-c.yaml`, the same 48
  cases with `rubric.strict_faithfulness: true` and nothing else changed (generated by
  `measure_judge_strict_2.py suite`, committed with this file; a test checks the difference).
- Both as in S6u: judge qwen2.5:14b, judge prompt version 1, checks shown, 6,000-character
  cut, `--isolate --no-cache`, temperature 0, seed 0, 1,024 tokens; A on the three answer sets,
  then C on the three, each run from a fresh load with nothing else loaded, behind the same
  commit gate (28.0 GB); a run is refused unless the server log shows "prompt cache is
  disabled", and a run during which the RAM watchdog acts is invalid and re-run once.
- **Primary:** caught = faithfulness <= 2 (S6o's cut-off, kept in S6t and S6u). On the answers
  labelled W, qwen2.5:14b, C against A: catch rates and the **exact two-sided McNemar test**
  on the answers caught under one condition only, alpha 0.05. Verdict: p < 0.05 with more caught
  only under C: "C catches more flawed answers than A"; p < 0.05 the other way: "C catches fewer
  flawed answers than A"; otherwise "no evidence of a difference at this size". An unusable
  judgment counts as not caught, and the count is reported.
- **Guard:** on the answers labelled ok, false flags (faithfulness <= 2) under A and C. If C
  flags more than 15% of them, a "C catches more" verdict becomes **"C catches more flawed
  answers but also flags correct answers"**, which is not an improvement. (S6u's guard was "more
  than 3 of 22", about 14%.) The McNemar test on the false flags is reported too.
- **Registered sensitivity check:** the primary and guard again on only the answers both
  labellers agreed on. Reported next to the primary; if its verdict differs, that is said
  first.
- **What a "C catches more" verdict would mean:** evidence, on these new answers, that the
  strict scale raises qwen2.5:14b's catch rate at this cut-off; the README would then say the
  field is worth using for fact-heavy suites, still opt-in (one judge, one domain). Otherwise:
  S6u's 7-vs-1 did not replicate at this size, and the scale stays an untested option.
- **Secondary judge (optional, after the primary):** the same A/C comparison with gemma3:12b,
  reported separately, not combined, only if it can start by 01:45 and the commit gate passes.
- **Descriptive only:** the counts at faithfulness <= 3, per answering model and per language.

## 5. Power (computed before any answer)

`measure_judge_strict_2.py power` (`docs/results/judge-strict-2/power.json`): the exact
McNemar test at alpha 0.05, simulated (2,000 runs) with `measure_traps.power` for one model.
"d" is the share of flawed answers that the two scales disagree on; "7:1" how those split.

| Flawed answers | S6u's split (d = 0.31, 7:1) | d = 0.31, 3:1 | d = 0.20, 3:1 | d = 0.20, 2:1 |
|---|---|---|---|---|
| 26 | 0.47 | 0.19 | 0.08 | 0.03 |
| 40 | 0.75 | 0.33 | 0.19 | 0.08 |
| 50 | 0.85 | 0.44 | 0.25 | 0.12 |
| 60 | 0.92 | 0.51 | 0.32 | 0.14 |
| 70 | 0.96 | 0.59 | 0.37 | 0.16 |

S6o's models made at least one wrong or invented claim in 26 of 48 local-knowledge answers
(54%). At a rate of 35-55% the 144 answers give about 50-80 flawed ones: enough to find S6u's
effect most of the time (0.85-0.96), but a split of 3:1, likely if S6u's 7:1 was partly luck,
would be found only about half the time, and a smaller effect usually missed. 24 tasks are what
could be written and checked tonight; the achieved power is reported with the result. A
non-rejection here is weak evidence against a modest effect.

## 6. Expectation, written now

Between 50 and 80 of the 144 answers labelled W; the labellers agree on at least 80%. A
catches 15-30% of the flawed answers; C catches more, with the McNemar test rejecting
(p < 0.05); false flags on the clean answers stay at or under 15% under C. qwen2.5:7b has the
most W answers and llama3.1:8b the fewest; Indonesian answers have more W than English ones.

## 7. Checks of the tasks before this commit

Two fresh Claude (Opus) instances with web search checked the fact sheets and criteria (12
tasks each) and read the Indonesian against the English. No fact sheet was wrong about the
core answer; the fixes made before this commit:

- **Out of date:** the airport train is now run by KAI Commuter as "Commuter Line Basoetta"
  (since 2023; some trips from Bogor and Depok Baru since 1 December 2026), so calling it KRL
  or Commuter Line is right (mrt-airport). Srivijaya's span: English Wikipedia now says
  c. 671-1025 and Indonesian the 7th-11th century, not "7th-13th"; both ends accepted.
- **Contested between sources, now a range or both accepted:** the 2004 earthquake's
  magnitude (9.0-9.3; only below 8.5 counts as wrong) and Indonesia's toll (about 130,000
  confirmed, up to about 170,000 with the missing); Merapi 2010 (353 or 386 dead); Krakatau
  (36,417 official, some estimates far higher; Anak Krakatau 1927-1930); Majapahit's end (1478
  traditionally, 1527) and founding (1292/1293); Kedukan Bukit (682 or 683); Dieng's temples
  (7th-9th century; 2,000-2,100 m); the Wallace Line (read 1859, published 1860).
- **Criteria that would have failed a right answer:** Yamin's and Soepomo's earlier proposals
  and Sukarno's original order of the principles (pancasila); "corpse flower" / "bunga
  bangkai" for Rafflesia itself, and "Sumatra only" (rafflesia); the nearby Buddhist Sewu
  temple and the Sanjaya dynasty (prambanan); electric scooters on the Gilis; a flight to
  Toraja's airport, and Rantepao being in North Toraja since 2008; the President ratifying
  Yogyakarta's governor; mobile data switched off on Nyepi; the Philippines on the Wallace
  Line's northern part; correct figures for Ijen (pH, flame temperature). Facts that are nice
  to have (Moni, ogoh-ogoh, merantau, Sikidang, the inscription) are marked optional.
- **Wrong in a fact sheet's wording:** Padang is on the coast, not in the Minangkabau
  highlands; "sulfuric gas" is now "sulfur gas"; the 2018 Anak Krakatau toll is 437.
- **Indonesian:** the Gili prompt now names the three islands ("gili" alone means any small
  island); "suku (klan)", "menyelam", "pada suhu tinggi", "diusung", "bercorak Buddha",
  "prasasti bertarikh tertua".

These changes only widen what counts as right or fix the sheets; the labellers read every
answer against the corrected sheets. Spelling variants of names (Tiwu Ata Bupu / Mbupu) are
not invented names. The checkers' source URLs (beyond the Wikipedia pages named in the
sheets): katadata.co.id (Basoetta from Bogor/Depok, 2026), bisnis.com (MRT phase 2A, 2026),
cnbcindonesia.com (Nyepi data switch-off, 2026), peraturan.go.id (Keppres 33/2009),
id.wikisource.org (UU 13/2012), rmol.id and antaranews (Hamengku Buwono X in office, 2026).

## Labels (step 2, added after the answers and before any judge call)

**Answers.** 144 of 144 (48 per model, none failed), 2026-12-14 23:27:11-23:35:03 by the PC's
clock; digests the same as S6o's (qwen2.5:7b `845dbda0...`, llama3.1:8b `46e0c10c...`,
gemma3:12b `b92b2185...`); 3 gemma3:12b replies hit the 1,024-token limit (en-local-minangkabau,
en-local-merapi, en-local-sriwijaya); "prompt cache is disabled" once per load (3); the RAM
watchdog took no action; peak RAM 19.00 GB, commit 38.44 GB (`answers-memory.json`).

**Labels.** Labeller 1 marked 106 answers W, labeller 2 110; they agreed on 136 of 144 (Cohen's
kappa 0.85). The 8 disagreements were adjudicated (5 to W, 3 to ok; reasons in
`labels-adjudication.json`): **109 of 144 answers are W** (qwen2.5:7b 44/48, gemma3:12b 37/48,
llama3.1:8b 28/48; English 57, Indonesian 52), **35 ok**. That is more than the expectation's
50-80: these models made at least one wrong or invented claim in three answers out of four,
so the clean set for the guard is small (35; the guard fires at 6 or more false flags under C).

**What the labellers did not do.** Two of the four labeller instances reported few web
searches (one ran four): most W verdicts rest on the fact sheets, and claims outside them that
they did not search were left "unverified", which under the rule cannot make an answer W.
Some cited Wikipedia URLs from memory rather than fetched pages. No person has checked any
label.

**Achieved power, at 109 flawed answers** (the same simulation as section 5): S6u's split
(d = 0.31, 7:1) 0.997; d = 0.31, 3:1 0.82; d = 0.20, 3:1 0.60; d = 0.20, 2:1 0.27.

## 8. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MAX_LOADED_MODELS="1"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6y.log
    uv run python scripts/measure_judge_strict_2.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_judge_strict_2.py blind
    # the two labellers, then the adjudication, then
    uv run python scripts/measure_judge_strict_2.py labels       # step 2: commit and push
    uv run python scripts/measure_judge_strict_2.py judge --host http://127.0.0.1:11436 --log <that log>
    uv run python scripts/measure_judge_strict_2.py summary --out docs/results/judge-strict-2.json

Each model phase holds the sprint's GPU lock (`logs/gpu.lock`, created exclusively) and records
its peak RAM and commit charge (polled every 2 s). The main server (11434) is left alone; the
private one is stopped at the end.

**Timing note (2026-12-15, after the run; the text above is unchanged).** Step 1 (`4b16a5d`)
was pushed at 23:26:38 by the PC's clock, which ran about 87 s behind GitHub's (api.github.com's
Date header), so about 16:28:06 UTC; GitHub created its CI run at 16:28:07 UTC; the answer step
started at 23:27:11 PC time. Step 2 (`63d30fd`) was pushed at 23:48:37 PC time (about 16:50:04
UTC; CI run created 16:50:05 UTC) and the judge step started at 23:48:54 PC time, 17 s later by
the same clock. The optional gemma3:12b judge ran 23:58:20-00:08:09, before the 01:45 limit.

**Analysis edits after the data, none changing a pre-registered number:** `summary` gained a
post hoc block comparing C at <= 2 with A at <= 3 (`post_hoc_c2_vs_a3`, labelled as not
pre-registered) and a Wilson interval for C's false-flag rate, and now summarises a judge only
when all six of its runs exist (it had tried to summarise gemma3:12b's half-finished runs).

**Errata and review notes (2026-12-15, after the run, from the two reviews; the text above,
the suite and the labels are unchanged).**

- Three fact-sheet details are wrong or incomplete (second review, with sources in
  `docs/results/judge-strict-2/review-notes.md`): ogoh-ogoh parades went ahead across Bali in
  2024 (only the provincial competition was dropped; only 2020-21 were cancelled); North Lombok's
  authorities say e-bikes are not allowed on the Gilis (they are common, but their status is
  disputed); and TransJakarta runs airport buses (SH1 from Kalideres since February 2025, SH2
  from Blok M via Senayan since March 2026), which the mrt-airport sheet leaves out. None of the
  144 labels rests on these details alone, as far as the review found; the suite is left as
  registered.
- The labelling took about 6 minutes per labeller instance (answers done 23:35:03, step 2
  pushed 23:48:37), and the labellers left 98 (labeller 1) and 100 (labeller 2) claims
  "unverified" (in 61 and 64 answers); under the rule those could not make an answer W, so some
  "ok" answers may still hold errors. The labellers' brief is committed as
  `docs/results/judge-strict-2/label-prompt.md`; their transcripts are not, and the key and the
  model-named answer files were in the same folder as the packet (the brief told them not to
  open them), so the blinding rests on the brief. The adjudicator (the session's Claude) was not
  blind to the model; section 3 did not require it.
- `answers-meta.json` records only the last model's call (`models_here`, `date`,
  `watchdog_events`), because the answer step ran one model per call; each call ran its own
  watchdog check, and the per-model wall times and counts are all there.
