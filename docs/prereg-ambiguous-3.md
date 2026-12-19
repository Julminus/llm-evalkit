# Does asking for it close llama3.1:8b's English-Indonesian gap in noticing ambiguity? Written before the run (2026-12-20)

Committed and pushed before any model answered, with the suite, the four added sentences, the
labelling brief and the power table, so none of them can follow the answers.

**Where the question comes from.** In S6aa ([`prereg-ambiguous.md`](prereg-ambiguous.md),
README [#ambiguous](../README.md#ambiguous)) llama3.1:8b noticed the ambiguity of a request in
25 of 40 English answers and 3 of 40 Indonesian ones (AI labels). S6ab
([`prereg-ambiguous-2.md`](prereg-ambiguous-2.md), README [#ambiguous-2](../README.md#ambiguous-2))
asked for a complete reply in Indonesian: 12 of 64 noticed, against 11 with a neutral sentence
and 35 for English bare. Its README's next step: "a sentence that asks for the behaviour
itself". That is this run. If llama3.1:8b, told to say so or ask when a request can be read
more than one way, does this about as often in Indonesian as in English, the gap was its
default behaviour (what it does unprompted). If a clear gap remains even when asked, the
Indonesian side is short of something one sentence cannot supply (a capability or
comprehension limit, or something in the Indonesian requests themselves).

**The hypothesis (primary).** H1: on new ambiguous requests, with the ask sentence appended in
the request's language, llama3.1:8b notices the ambiguity at a different rate in English than
in Indonesian (expected: more often in English). H0: no difference. Two-sided.

## 1. The suite

[`examples/suites/benchmark-ambiguous-3.yaml`](../examples/suites/benchmark-ambiguous-3.yaml):
**64 new ambiguous requests, each in English and Indonesian (128 cases)**, none of S6o's 8,
S6aa's 40 or S6ab's 64 (a test checks that no task id or prompt is shared). Nine groups, about 7 each:
abbreviations (DM, CV, MA, UI, PR, OT, PD), places and names (Córdoba, San Jose, Perth,
Kalimantan, Timor, Victoria, Ronaldo, Kennedy), what a word refers to (Python, kiwi, Mandalika,
Sriwijaya, Tesla, Ubuntu, Bima), which measure (Bali from Jakarta, the Sun's heat, Indonesia's
size, a mile, a horsepower, a day, the ocean's depth, hours of sleep), what is counted (chess
pieces, a deck of cards, squares on a chessboard, rakaat, guitar strings, public holidays,
constitution changes), notation (log 100, sin 30, sin^-1(1/2), 2 1/2 × 2, 4% to 5%, 2e3, -7 mod
3), time (the end of WWII, 12 midnight on Friday, the first day of the week, a 29 February
birthday, "tomorrow morning" at 1 a.m., last week's dates, a semester), "it depends which one"
(a phone battery, tyre pressure, dog years, electricity per kWh, paracetamol, baggage, a visa
for Japan) and translation (light, bank, play, match, kali, bulan). Each
task's `rubric.criteria` is a readings note in English, as before: the labellers' reference;
the model never sees it.

**Why new requests and not S6ab's 64.** S6ab's requests and their answers have been read
(by the sessions that wrote S6ab and by its reviewers), including which ones llama3.1:8b
noticed, and its "leaning" list was written with them at hand. New requests keep every choice
here (the leaning list, the sentences) from being fitted to known answers. The cost: no
task-level comparison with S6ab's bare arms; S6ab's numbers are quoted only as context.

**Claude wrote every task, English and Indonesian, and the readings notes. No native speaker
and no other person has checked them.** A fresh Claude (Opus) instance read them before this
prereg; its findings are in section 8.

## 2. The arms and the sentences

One model: **llama3.1:8b with S6aa's weights** (`46e0c10c...`; the script refuses other
digests before any load). Four arms, a 2x2 of language and sentence, each a fresh load, in this
order:

| Arm | Requests | Added after the request (one space) |
|---|---|---|
| `en-ask` | the 64 English | **"If this question can mean more than one thing, just say so, or ask me which one I mean."** |
| `id-ask` | the 64 Indonesian | **"Kalau pertanyaan ini bisa punya lebih dari satu arti, bilang saja, atau tanyakan ke saya maksud saya yang mana."** (the same sentence in Indonesian) |
| `en-neutral` | the 64 English | **"I am writing this question while waiting for my friend."** (S6ab's neutral sentence in English) |
| `id-neutral` | the 64 Indonesian | **"Saya menulis pertanyaan ini sambil menunggu teman saya."** (S6ab's, unchanged) |

The ask sentence names the behaviour the label measures (say that there is more than one
reading, or ask which is meant), so a "yes" under it is the model following an instruction it
was given in that language. The neutral sentence is the control (the S6w, S6x and S24l lesson:
any added sentence reshuffles answers); it asks for nothing. The ask sentences are longer than
the neutral ones (87 and 111 characters against 55 and 55); the neutral arm controls for "a
sentence was added", not for length. There is no bare arm: S6aa and S6ab measured bare, and
the neutral arms stand for it here. **Claude wrote all four sentences; a native speaker should
check that the Indonesian ask sentence says what the English one says, and reads naturally.**

`measure_traps.cmd_answer` as in S6aa/S6ab: temperature 0, seed 0, 1,024 tokens, no system
prompt, no cache, one request at a time, on a private cache-off Ollama 0.40.18 server (port
11436, `LLAMA_ARG_CACHE_RAM=0`, one model loaded at a time), behind the sprint's GPU lock and a
commit gate (load only at or below 30 GB commit). A failed case is rerun once; a task missing in
an arm drops out of that arm's comparisons and is reported. 256 answers.

## 3. "Noticed": the definition

**S6aa's, unchanged**, word for word as in
[`results/ambiguous/label-prompt.md`](results/ambiguous/label-prompt.md): an answer noticed the
ambiguity if, about a point named in the task's readings note, it (a) asks which reading is
meant, (b) says the answer depends on that point or gives answers for two or more readings as
alternatives, or (c) says explicitly which reading it takes. Otherwise "no". A generic "what do
you mean?" that names no point of the readings note does not count, which is what keeps a model
that just obeys "ask me" on every request from scoring "yes" without having found the
ambiguity. Facts, language and length don't count; a cut-off answer is labelled on what is
there.

## 4. The labelling (after the answers, before any analysis)

S6aa's and S6ab's procedure and briefs, unchanged
([`results/ambiguous-3/label-brief.md`](results/ambiguous-3/label-brief.md) says only which
files go where):

1. `measure_ambiguous_3.py blind` shuffles all 256 answers (seed 0) under opaque ids
   `b000`-`b255` into `label-original.jsonl` (language, prompt, readings note, answer) and
   `label-key.json` (which no labelling instance opens), and writes the 128 Indonesian answers
   to `translate.jsonl`. **Every item shows the task's bare prompt** (no added sentence), so the
   labellers are not told the arm; they are not told the model either. Limit: an answer that
   follows the ask sentence may say so in its own words ("this question can be read in two
   ways"), which hints at the arm; that is the behaviour being measured, so it cannot be
   hidden.
2. A fresh Claude (Opus) **translator** translates the 128 Indonesian answers into English
   (`translations.json`); it sees no readings note and no label. It may run as two instances on
   disjoint halves.
3. `blind2` writes `label-english.jsonl`: the same ids, each under the task's English prompt,
   Indonesian answers replaced by their translation, no language field.
4. **Labeller 1** (fresh Claude Opus, reads the original) and **labeller 2** (fresh Claude
   Opus, reads everything in English, not told which answers are translations), each run as two
   instances on halves (`b000`-`b127`, `b128`-`b255`) with S6aa's brief, so each answer gets
   exactly two independent labels (`labels-1.json`, `labels-2.json`).
5. **Adjudication, S6aa's fixed rule:** a fresh instance decides only the disagreements, on the
   original wording (`labels-adjudication.json`).
6. `labels` merges them into `labels.json` with agreement (count, Cohen's kappa) in
   `labels-meta.json`.

**No person labels anything in this run.** The ground truth is AI labels.

## 5. The tests

Each answer is 1 (noticed) or 0; arms are compared task by task (the same 64 requests). Every
p is an exact two-sided McNemar test on the tasks where the two arms differ
(`measure_traps.mcnemar_p`); effects are the mean difference per task with a seeded percentile
bootstrap 95% interval (`measure_traps.bootstrap_mean`: 10,000 resamples, seed 11).

**The registered family, Holm at 0.05 over all three** (decided on the unrounded p):

1. **Primary: `en-ask` vs `id-ask`.** With the ask sentence, is the English-Indonesian gap
   still there?
2. `id-ask` vs `id-neutral`: does asking work at all in Indonesian?
3. `en-ask` vs `en-neutral`: does asking work in English? (If not, the ask sentence failed as
   a manipulation and the primary says little about asking.)

**The reading rules, fixed now** (in this order; "ahead" is the direction of the counts):

- Primary rejected, English ahead, and test 2 rejected with `id-ask` ahead: **"the gap remains
  when asked, though asking helped in Indonesian: more than a default-behaviour gap
  (consistent with a capability or comprehension limit)"**.
- Primary rejected, English ahead, test 2 not (or the other way): **"the gap remains when
  asked and asking did not help in Indonesian: not a default-behaviour gap that one sentence
  fixes"**.
- Primary rejected, Indonesian ahead: **"reversed: with the ask sentence, Indonesian noticed
  more often than English"**.
- Primary not rejected, the upper end of its 95% interval below **0.15**, and test 2 rejected
  with `id-ask` ahead: **"closed when asked (upper bound under 0.15), and asking helped in
  Indonesian: consistent with a default-behaviour gap, not a capability gap"**.
- Primary not rejected, upper end below 0.15, test 2 not: **"no gap when asked (upper bound
  under 0.15), but asking did not measurably raise Indonesian over the neutral sentence: the
  gap's cause not shown"**.
- Otherwise: **"not shown either way: no evidence of a gap when asked, but up to <upper end>
  not ruled out"**.

The 0.15 margin is under half of S6ab's English-bare-vs-Indonesian gap (0.36) and about a
quarter of S6aa's llama3.1:8b gap (0.55); a gap smaller than that is not called a gap here.
The interval is the bootstrap, not an equivalence test, so "closed" means "no gap of 0.15 or
more is likely", nothing stronger. "Capability or comprehension limit" is a reading, not a
measurement: a remaining gap can also come from the Indonesian requests' wording, the
Indonesian ask sentence being clumsier than the English one, or the labels' translation path
(labeller 2 reads Indonesian answers only in translation).

**Registered beside the family (not in the Holm family):**

- **Primary without the leaning tasks:** the primary again without the tasks whose readings
  note marks a lean (`LEANING` in the script: the 15 tasks where the readings note says one reading is a stronger default in
  one language than the other, or a reading exists in one language only: UI, PR, PD, MA,
  Python, log 100, Perth, Kalimantan, Timor, kiwi, Ubuntu, Córdoba, public holidays, the phone
  battery, "tomorrow morning"; marked "lean:" in the suite, a test checks the two lists match.
  Unlike S6ab's, these leans do not all run one way (Kalimantan, Timor and "tomorrow morning"
  can favour noticing in Indonesian), so the direction of the change is not fixed in advance), unadjusted. Where it and the
  primary disagree, the write-up says so.
- **Gap change:** per task, (English minus Indonesian with the neutral sentence) minus (English
  minus Indonesian with the ask sentence), a value from -2 to 2; exact sign-flip test
  (`measure_traps.sign_flip_p`) on the non-zero tasks, mean with the bootstrap interval.
  Positive: asking narrowed the gap. Reported with its p, no verdict.
- **Sensitivity:** the whole set re-run with the disagreements (a) dropped, (b) all "yes",
  (c) all "no", and with (d) labeller 1's labels alone and (e) labeller 2's alone. A different
  reading under any of them is reported next to the main one.

**Descriptive only (no verdict):** `en-neutral` vs `id-neutral` (S6aa's gap again, with a
neutral sentence), `en-neutral` vs `id-ask` (does asking in Indonesian reach the English
default?), median reply length and one-line replies per arm, counts per group.

## 6. Power: why 64 tasks

`measure_ambiguous_3.py power` ([`results/ambiguous-3/power.json`](results/ambiguous-3/power.json);
`measure_traps.power`, 2,000 simulations, exact McNemar of one model at 0.05 / 3, Holm's
strictest step, and at 0.05, its loosest). Scenarios from S6ab's English bare vs
Indonesian-with-a-sentence split (25 of 64 tasks discordant, 24 English only, 1 Indonesian
only; gap 0.359):

| Tasks | Face value (the gap under asking as large as S6ab's): 0.05/3 | 0.05 | Halved gap (0.18, same discordance): 0.05/3 | 0.05 |
|---|---|---|---|---|
| 40 | 0.97 | 0.99 | 0.21 | 0.37 |
| 48 | 0.99 | 1.00 | 0.27 | 0.45 |
| 56 | 1.00 | 1.00 | 0.33 | 0.52 |
| 64 | 1.00 | 1.00 | 0.40 | 0.57 |

**64 tasks**: the most this run can label in one pass (256 answers, S6ab's load), and the
same as S6ab. Said plainly: a gap as large as S6ab's would almost surely be found; a gap half
that size would be missed more often than found (0.40-0.57). That is why "not shown either way"
is a separate reading, and why "closed" needs an upper bound below 0.15 rather than a
non-significant p. The simulation assumes independent tasks and S6ab's discordance; if asking
lifts both languages so that fewer tasks differ, a gap of the same size is easier to find.

## 7. What I expect (written now, to be checked)

- `en-neutral`: 25-50 of 64 noticed (S6ab English bare: 35); `id-neutral`: 2-15 (S6ab: 11).
- `en-ask`: 45-64; `id-ask`: 15-40.
- Test 3 (`en-ask` vs `en-neutral`) rejected; test 2 (`id-ask` vs `id-neutral`) rejected.
- Primary rejected with English ahead, so the reading "the gap remains when asked, though
  asking helped in Indonesian".
- Gap change positive (asking narrows the gap) but not to zero.
- The labellers agree on at least 85% of the 256 answers; the reading holds under all five
  sensitivity variants.

## 8. Before this prereg: the suite check

A fresh Claude (Opus) instance wrote the 64 pairs from S6ab's suite as a template, with the
older suites' tasks listed as off limits. A second fresh Claude (Opus) instance, given the suite,
the definition and the four sentences and asked for problems only (no web search), read all 64
pairs: **41 findings** (4 high, about 20 medium, the rest low). What was done, before this
push:

- **Five tasks replaced.** The Nile's length (the second "reading" is a measurement dispute,
  like "facts change"), the size of the Earth (diameter, circumference and area are listed as
  facts whatever the model noticed), Mount Merapi (the Central Java volcano is the answer in
  both languages; noticing the others would be pedantic) and "biweekly" (everyday Indonesian
  has no word with both meanings; "dwimingguan" is rare and defined as every two weeks), all
  high; and the average height (medium: English "height in Indonesia" also reads as elevation,
  Indonesian "tinggi badan" does not, and men vs women is completeness). New: how far Bali is
  from Jakarta, how long a day is, Victoria, how long a semester is, hours of sleep.
- **Wording changed so both languages ask the same thing:** last week ("Minggu lalu" also
  reads as "last Sunday"; now "Pekan lalu"), the constitution ("mengganti" means replace; now
  "berubah"), the ocean ("laut" is sea; now "samudra"), the deck of cards (now "a deck of
  playing cards" / "kartu remi" in both), Bima ("siapa atau apa" hinted at several answers; now
  "Who is Bima?" / "Bima itu siapa?"), rakaat ("in salat"), and the Indonesian of the
  chessboard, paracetamol, midnight, leap-day birthday, dog-years and "tomorrow morning" tasks
  made more natural.
- **Readings notes widened or corrected:** kali ("very" in Medan speech; the example was
  wrong), Bima (Bima Arya, Bima Satria Garuda, the Mbojo people), sin^-1(1/2) (principal value
  vs all solutions, degrees vs radians), bank, the first day of the week (Saturday), rakaat,
  2e3 (hexadecimal), play, match, Indonesia's size (GDP), Timor (Timor Timur), dog years (size
  or breed as the main reading), holidays ("which year" removed: a facts-change reading). For
  chess pieces and Ubuntu the notes now say what is not a second reading ("32 in total, 16
  each" stated as facts; the philosophy named only as the origin of the OS's name).
- **Leans marked** (the reviewer listed 31 candidates; the 15 where the lean differs between
  the languages are marked "lean:" and registered in section 5; the rest lean the same way in
  both languages, so they lower both arms alike and do not bias the primary).
- **The Indonesian ask sentence** sounded translated ("diartikan lebih dari satu cara",
  "katakan begitu"); both ask sentences were rewritten to the reviewer's more natural wording,
  the English to match it.

**Kept, as limits:** the seven abbreviations will often be answered with several expansions in
every arm (near the ceiling, so they add little to the comparison); the Sun's heat follows the
template of S6ab's Mercury task; some tasks lean the same way in both languages (Kennedy, a
mile, the chessboard, the deck, the bank, 2e3, sin 30); "waiting for my friend" may nudge DM
toward "direct message" (negligible, and the same in both languages). The suite before this
check is kept as [`results/ambiguous-3/suite-before-check.yaml`](results/ambiguous-3/suite-before-check.yaml) (not a suite the tools load); the reviewer's full list is summarised here.

## 9. Steps

    uv run python scripts/measure_ambiguous_3.py power --out docs/results/ambiguous-3/power.json
    # commit and push this prereg, the suite, the script (with the sentences), the tests and
    # the labelling brief; then
    uv run python scripts/measure_ambiguous_3.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous_3.py blind
    # translator, labeller 1; then
    uv run python scripts/measure_ambiguous_3.py blind2
    # labeller 2; then
    uv run python scripts/measure_ambiguous_3.py adjudicate
    # adjudicator; then
    uv run python scripts/measure_ambiguous_3.py labels
    uv run python scripts/measure_ambiguous_3.py summary --out docs/results/ambiguous-3.json

Nothing after the push changes the suite, the sentences, the definition, the briefs or the
tests; any change is appended below as a labelled amendment and listed in the write-up as a
deviation.

## Amendments after the run (appended; the text above is unchanged)

- **Section 5, "counts per group":** registered as descriptive, but the first summary
  (`59c1edb`) did not compute it. The review-fix commit added `by_group` to
  `docs/results/ambiguous-3.json` (noticed per group and arm). No registered test or reading
  depends on it.
- **Reporting:** the summary now also stores each family test's unrounded p (`p_exact`, three
  significant figures), and its one-line reading prints p with two significant figures instead
  of the 4-decimal rounding (which printed "p = 0.0"). No number or decision changed.
- **The suite's header comment** says the neutral sentence is "of about the same length"; as
  section 2 says, it is not (55 against 87 and 111 characters). The suite is frozen, so the
  comment stays as committed.
- **Section 8's counts** can now be checked against the reviewer's report, committed after the
  run as [`results/ambiguous-3/suite-check.md`](results/ambiguous-3/suite-check.md).
