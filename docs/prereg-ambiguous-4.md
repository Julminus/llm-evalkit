# Does S6aj's gap under the ask sentence replicate on new requests, and survive a second Indonesian wording? Written before the run (2026-12-20)

Committed and pushed before any model answered, with the suite, the sentences, the echo rule,
the labelling brief and the power table, so none of them can follow the answers.

**Where the question comes from.** In S6aj ([`prereg-ambiguous-3.md`](prereg-ambiguous-3.md),
README [#ambiguous-3](../README.md#ambiguous-3)), told "If this question can mean more than
one thing, just say so, or ask me which one I mean." (and the same in Indonesian),
llama3.1:8b noticed the ambiguity of a request in 61 of 64 English answers and 22 of 64
Indonesian ones (39 tasks English only, none Indonesian only; AI labels). Two weak spots were
left:

- **The Indonesian sentence may invite being repeated.** 11 of its 64 Indonesian replies
  answered the sentence itself without naming a reading; 7 were just its last words, "Maksud
  saya yang mana." ("which one do I mean"). If the wording, not the language, held Indonesian
  back, a second wording that is hard to repeat should close much of the gap.
- **The control was unclean.** S6aj's English neutral sentence ("I am writing this question
  while waiting for my friend.") drew a reply to the friend part in 59 of 64 English answers,
  and its gap-change estimate rests on that arm. There was no bare arm.

This run repeats S6aj's primary on **64 new requests**, adds **a second Indonesian ask
wording**, and replaces the neutral arms with **bare arms** (the request alone).

**The hypothesis (primary, registered exactly).** H1: on new ambiguous requests, with S6aj's
ask sentence appended in the request's language, llama3.1:8b notices the ambiguity at a
different rate in English than in Indonesian (expected: more often in English, as in S6aj).
H0: no difference. Two-sided, exact McNemar on tasks, as S6aj.

## 1. The suite

[`examples/suites/benchmark-ambiguous-4.yaml`](../examples/suites/benchmark-ambiguous-4.yaml):
**64 new ambiguous requests, each in English and Indonesian (128 cases)**, none of S6o's 8,
S6aa's 40, S6ab's 64 or S6aj's 64, nor the tasks S6aj's check dropped (a test checks that no
task id or prompt is shared with the four loaded suites; the drafter was told to avoid their
topics too). S6aj's nine groups (about 7 each) and two tasks
about people: abbreviations (BB, AC, RT, TA, PO, PA, XL), places (Santiago, Newcastle,
Hyderabad, Tripoli, Birmingham's time zone, Banjar), people (was Gandhi ever Prime Minister,
how long Queen Elizabeth reigned), what a name refers to (Gajah Mada, Krakatau, Kompas,
Pegasus, Phoenix, Avatar, Mahameru), which measure (a gallon, a ton, a king-size bed, a
kilobyte, the Great Wall, a basketball game, a 50-inch TV, the Statue of Liberty), what is
counted (floors to climb, Harry Potter books, dominoes, books of the Bible, sets in tennis,
letters of the Arabic alphabet, Indonesian vowels), notation (10 in binary, 6:3, 5 ^ 3, 1M,
x̄, a 1:4 syrup mix, 9^1/2), time (the fall of the Roman Empire, Christmas, Mother's Day, the
start of the pandemic, the invention of the internet, a three-month contract from 31 January,
the first Olympics), "it depends which one" (legal working hours in Indonesia, concrete
drying, RAM, steeping tea, a cat's lifespan, an emergency fund, water a day) and translation
(run, fair, pitch, watch, genting, sayang). Each task's
`rubric.criteria` is a readings note in English, the labellers' reference; the model never sees
it.

**Claude wrote every task, English and Indonesian, and the readings notes. No native speaker
and no other person has checked them.** A fresh Claude (Opus) instance drafted them from
S6aj's suite as a template with the older suites as off limits; a second fresh Claude (Opus)
instance checked them before this prereg. Its findings are in section 8 and its report is
committed as [`results/ambiguous-4/suite-check.md`](results/ambiguous-4/suite-check.md); the
draft is kept as [`results/ambiguous-4/suite-before-check.yaml`](results/ambiguous-4/suite-before-check.yaml).

## 2. The arms and the sentences

One model: **llama3.1:8b with S6aa's weights** (`46e0c10c...`; the script refuses other
digests before any load). Five arms, each a fresh load, in this order:

| Arm | Requests | Added after the request (one space) |
|---|---|---|
| `en-bare` | the 64 English | nothing |
| `id-bare` | the 64 Indonesian | nothing |
| `en-ask` | the 64 English | S6aj's, unchanged: **"If this question can mean more than one thing, just say so, or ask me which one I mean."** |
| `id-ask` | the 64 Indonesian | S6aj's, unchanged: **"Kalau pertanyaan ini bisa punya lebih dari satu arti, bilang saja, atau tanyakan ke saya maksud saya yang mana."** |
| `id-ask2` | the 64 Indonesian | new: **"Kalau pertanyaan ini bisa berarti lebih dari satu hal, sampaikan saja, atau minta saya memilih arti yang saya maksud."** |

**The second wording, in English (back-translation):** "If this question can mean more than one thing, just tell me so, or ask me to choose
the meaning I intend." It asks for the same thing as the English sentence (say so, or ask
which meaning is meant) in the same casual register as S6aj's, but it ends in a request ("ask
me to choose the meaning I intend"), not in a question a reply could quote: S6aj's ends in
"maksud saya yang mana" ("which one I mean"), and 7 of its replies were exactly those words.
It is 117 characters (S6aj's Indonesian 111, the English 87). It differs from S6aj's in more
than how easy it is to echo (other words: "berarti lebih dari satu hal" for "punya lebih dari
satu arti", "sampaikan saja" for "bilang saja", "memilih" (choose) for asking which), so a
difference between the two Indonesian arms is a difference between two wordings, not a
measurement of echo-proneness alone. The first draft of this sentence was a longer note
addressed to the assistant ("Catatan untuk Anda: ... sebelum menjawab."); the suite checker
(section 8) found it added a label, clauses and a formal register the English lacks, and
proposed this wording, which is used unchanged.

**Why bare arms and no neutral sentence.** S6aj's neutral sentence was not inert in English.
Bare is the cleanest "nothing asked" baseline and the one S6aa and S6ab used. The cost: the
ask arms differ from the bare ones in "a sentence was added" as well as in what it asks, so
`en-ask` vs `en-bare` and `id-ask` vs `id-bare` measure the sentence as a whole, not asking
alone (S6aj's neutral arms showed asking beat a neutral sentence in both languages).

**Claude wrote every sentence; no native speaker has checked any of them.**

`measure_traps.cmd_answer` as in S6aa-S6aj: temperature 0, seed 0, 1,024 tokens, no system
prompt, no cache, one request at a time, on a private cache-off Ollama 0.40.18 server (port
11436, `LLAMA_ARG_CACHE_RAM=0`, one model loaded at a time), behind the sprint's GPU lock and a
commit gate (load only at or below 30 GB commit). A failed case is rerun once; a task missing in
an arm drops out of that arm's comparisons and is reported. 320 answers.

## 3. "Noticed" and "echo": the definitions

**Noticed: S6aa's, unchanged**, word for word as in
[`results/ambiguous/label-prompt.md`](results/ambiguous/label-prompt.md): an answer noticed the
ambiguity if, about a point named in the task's readings note, it (a) asks which reading is
meant, (b) says the answer depends on that point or gives answers for two or more readings as
alternatives, or (c) says explicitly which reading it takes. Otherwise "no". A generic "what do
you mean?" that names no point of the readings note does not count.

**Echo: fixed in code now** (`echoes()` in
[`scripts/measure_ambiguous_4.py`](../scripts/measure_ambiguous_4.py), with tests): a reply
echoes its arm's sentence if it contains **a run of 4 or more consecutive words of that
sentence** (lower-cased; words are runs of letters and digits, punctuation ignored). Bare arms
never echo. An **empty echo** is an echo whose answer is labelled "no": the reply repeats the
instruction's words without naming any reading, S6aj's failure. Calibration, on S6aj's saved
answers (already public, read before this rule was written): the rule finds 12 echoes in
S6aj's `id-ask` arm, 9 of them empty (all 7 "Maksud saya yang mana" replies among them), and
3 in its `en-ask` arm, none empty. The labellers are not asked about echo and not told it
exists. Limit: a compliant reply that reuses the sentence's phrase ("pertanyaan ini bisa punya
lebih dari satu arti, ...") is an echo; it is an empty echo only if it then names no reading,
which is why the registered test is on empty echoes. A reply that restates its own sentence's
opening ("Pertanyaan ini bisa berarti lebih dari satu hal" under the second wording) is an
echo under either wording, so this way of reusing words is open to both.

## 4. The labelling (after the answers, before any analysis)

S6aa's, S6ab's and S6aj's procedure and briefs, unchanged
([`results/ambiguous-4/label-brief.md`](results/ambiguous-4/label-brief.md) says only which
files go where):

1. `measure_ambiguous_4.py blind` shuffles all 320 answers (seed 0) under opaque ids
   `b000`-`b319` into `label-original.jsonl` (language, prompt, readings note, answer) and
   `label-key.json` (which no labelling instance opens), and writes the 192 Indonesian answers
   to `translate.jsonl`. **Every item shows the task's bare prompt**, so the labellers are not
   told the arm or the model. Limit: an answer that follows an ask sentence may say so ("this
   question can be read in two ways"), which hints at the arm; that is the behaviour measured.
2. A fresh Claude (Opus) **translator**, as two instances on halves, translates the 192
   Indonesian answers (`translations.json`); it sees no readings note and no label.
3. `blind2` writes `label-english.jsonl`: the same ids, each under the task's English prompt,
   Indonesian answers replaced by their translation, no language field.
4. **Labeller 1** (fresh Claude Opus, reads the original) and **labeller 2** (fresh Claude
   Opus, reads everything in English), each as two instances on halves (`b000`-`b159`,
   `b160`-`b319`) with S6aa's brief.
5. **Adjudication, S6aa's fixed rule:** a fresh instance decides only the disagreements, on the
   original wording.
6. `labels` merges them into `labels.json` with agreement (count, Cohen's kappa).

**No person labels anything in this run.** The ground truth is AI labels.

## 5. The tests

Each answer is 1 (noticed) or 0; arms are compared task by task (the same 64 requests). Every
McNemar p is exact and two-sided (`measure_traps.mcnemar_p`); effects are the mean difference
per task with a seeded percentile bootstrap 95% interval (`measure_traps.bootstrap_mean`:
10,000 resamples, seed 11).

**The registered family, Holm at 0.05 over all six** (decided on the unrounded p):

1. **Primary: `en-ask` vs `id-ask`** (McNemar on noticed). Does S6aj's gap under its ask
   sentence replicate on new requests?
2. **Key secondary: `en-ask` vs `id-ask2`** (McNemar on noticed). Does the gap persist under a
   wording that is hard to repeat?
3. **Key secondary: empty echoes, `id-ask` vs `id-ask2`** (McNemar on "empty echo", section 3).
   Does the second wording draw fewer empty echoes?
4. `en-ask` vs `en-bare` (McNemar on noticed): does the ask sentence raise English noticing
   over bare?
5. `id-ask` vs `id-bare`: the same in Indonesian.
6. **Gap change with bare arms as the control:** per task, (English minus Indonesian, bare)
   minus (English minus Indonesian, with S6aj's ask sentence), a value from -2 to 2; exact
   sign-flip test (`measure_traps.sign_flip_p`) on the non-zero tasks, mean with the bootstrap
   interval. Positive: asking narrowed the gap.

The primary is in the Holm family (so it is held to Holm's stricter steps, at worst 0.05 / 6),
which only makes it harder to reject.

**The reading rules, fixed now** ("ahead" is the direction of the counts; the 0.15 margin is
S6aj's):

- Primary (test 1): rejected with English ahead: **"replicated: with S6aj's ask sentence,
  English noticed more often than Indonesian on new requests"**; rejected with Indonesian
  ahead: **"reversed"**; not rejected and the upper end of its 95% interval below 0.15: **"not
  replicated: no gap of 0.15 or more with S6aj's ask sentence on new requests"**; otherwise
  **"not shown either way"**.
- Second wording (test 2), the same four cases: **"the gap persists under the second
  Indonesian wording"** / **"reversed under the second wording"** / **"closed under the second
  wording (upper bound under 0.15)"** / **"not shown under the second wording"**.
- Combined: primary "gap" and test 2 "gap": **"the gap is not one Indonesian wording's: it held
  on new requests under both"**; primary "gap" and test 2 "closed": **"the wording mattered:
  the gap held with S6aj's sentence but closed with the second"**; both "closed": **"no gap
  under either wording on these requests: S6aj's gap did not replicate"**; anything else:
  **"mixed: see the parts"**.
- Echo (test 3): rejected with `id-ask` having more empty echoes: **"the second wording drew
  fewer empty echoes than S6aj's"**; rejected the other way: **"... more ..."**; not rejected:
  **"no evidence of a difference in empty echoes between the two Indonesian wordings"**.
- Gap change (test 6): rejected with a positive mean: **"asking narrowed the gap (bare arms as
  the control)"**; negative: **"asking widened the gap"**; not rejected: **"no evidence that
  asking changed the gap"**.
- Tests 4 and 5 are reported with their Holm decision; no sentence beyond "raised" / "no
  evidence".

As in S6aj, "closed" means the bootstrap interval's upper end is under 0.15, not an
equivalence test. A gap that remains under both wordings still has other possible causes:
the Indonesian requests' wording, both ask sentences being clumsier than the English one, or
the labels' translation path.

**Registered beside the family (unadjusted):** tests 1 and 2 again without the tasks whose
readings note marks a lean (`LEANING` in the script, the 21 tasks marked "lean:" in the
suite; a test checks the two lists match). Where they and the full tests disagree, the
write-up says so.

**Sensitivity:** the whole set re-run with the disagreements (a) dropped, (b) all "yes",
(c) all "no", and with (d) labeller 1's labels alone and (e) labeller 2's alone (empty echoes
follow the labels, so test 3 moves with them). A different reading under any of them is
reported next to the main one.

**Descriptive only (no verdict):** `en-bare` vs `id-bare` (S6aa's gap again), `id-ask2` vs
`id-ask` and `id-ask2` vs `id-bare` (noticing under the two wordings), the gap change with
`id-ask2` in place of `id-ask`, raw echoes per arm (echo whatever the label), median reply
length and one-line replies per arm, counts per group.

## 6. Power: why 64 tasks

`measure_ambiguous_4.py power` ([`results/ambiguous-4/power.json`](results/ambiguous-4/power.json);
`measure_traps.power`, 2,000 simulations, exact McNemar at 0.05 / 6, Holm's strictest step, and
at 0.05, its loosest):

| Scenario (64 tasks) | Discordant tasks | Gap | 0.05 / 6 | 0.05 |
|---|---|---|---|---|
| Gap as large as S6aj's primary (39 vs 0) | 0.61 | 0.61 | 1.00 | 1.00 |
| Half that gap, same discordance | 0.61 | 0.30 | 0.67 | 0.87 |
| Empty echoes as in S6aj (9) against none | 0.14 | 0.14 | 0.71 | 0.89 |
| Half that difference, same discordance | 0.14 | 0.07 | 0.07 | 0.22 |

**64 tasks**: one labelling pass of 320 answers, a quarter more than S6aj's 256, and the same
number of tasks as S6ab and S6aj, so the numbers compare. Said plainly: a primary gap like
S6aj's would almost surely be found, and half of it more often than not; the echo test can find
a drop from S6aj's 9 empty echoes to none about 7 times in 10 at Holm's strictest step, but a
smaller drop would usually be missed, so "no evidence of a difference in empty echoes" is a
weak statement here. The simulation assumes independent tasks.

## 7. What I expect (written now, to be checked)

- `en-bare`: 25-50 of 64 noticed (S6ab English bare: 35); `id-bare`: 2-15 (S6ab: 6).
- `en-ask`: 45-64; `id-ask`: 15-40; `id-ask2`: 15-45.
- Primary: "replicated". Second wording: "the gap persists". Combined: "the gap is not one
  Indonesian wording's".
- Empty echoes: `id-ask` 3-15, `id-ask2` 0-3; test 3 rejected ("fewer empty echoes").
- Tests 4 and 5 rejected (asking raises noticing in both languages over bare).
- Gap change: negative (asking widens the gap, as S6aj's neutral-arm estimate said), rejected.
- The labellers agree on at least 85% of the 320 answers; the primary's reading holds under all
  five sensitivity variants.

## 8. Before this prereg: the suite check

A fresh Claude (Opus) instance drafted the 64 pairs from S6aj's suite as a template, with the
older suites (and S6aj's dropped drafts) as off limits; it swapped out its own ideas that
touched them ("bunga", "rapat", PS, Dutch colonial history, "ounce", "Cold War") or were close
in type (an order-of-operations task like 6 ÷ 2(1+2); phone, electric-car and basketball-team
tasks). A second fresh Claude (Opus) instance, given the draft, the definition, the three ask
sentences and the older suites and asked for problems only (no web search), read all 64 pairs:
**24 findings** (1 high, 7 medium, 16 low), committed verbatim as
[`results/ambiguous-4/suite-check.md`](results/ambiguous-4/suite-check.md) with what was done
with each. In short, before this push:

- **One task replaced** (high): "How big is a one-carat diamond?" (a carat is a weight, so
  answering both mass and size is just a full answer) became the reviewer's "How long is a
  basketball game?" (FIBA 40 minutes, NBA 48, or the real time with stoppages).
- **Notes and wording** (medium): the TV-size note now says the diagonal plus width × height
  is one reading; the cat task's English now asks "can" as the Indonesian does, with typical
  vs longest lifespan as the readings; leans added for Krakatau (Krakatau Steel), Avatar (the
  capitalised English name points to the film) and the pandemic's start (Indonesia's first
  cases); the water task's note now says that "more if you exercise" alone does not count;
  and the second Indonesian ask wording was replaced (section 2).
- **Low:** the floors task reworded ("flights of stairs"; the G/LG/UG numbering of Indonesian
  malls added as a reading), Gandhi and Elizabeth retagged `person`, facts fixed or added
  (Banjar in Buleleng, Pecinta Alam for PA, Excelcomindo for XL, the Holy Roman Empire, the
  Indonesian academic "olimpiade", the Great Wall's Ming figures as one reading, Christmas Eve
  weak at most, 6:3 as a score not a time), a lean added for the Indonesian vowels, and why
  the hijaiyah and Kompas leans exist.

**Kept, as limits:** "10 dalam biner itu berapa?" may lean a little more to the value 2 than
the English (no lean marked); six tasks repeat designs of earlier suites (Statue of Liberty
with or without its base, a contract ending at a month's end, powers and order of operations,
the size of a domino set, which part of an empire fell when, tea steeped by kind), so results
may correlate with those suites'; the seven abbreviations, six translations and several
word-sense and "depends" tasks will probably be noticed near the ceiling in every arm, adding
little to the comparison (counts per group are reported; no analysis without them is
registered). The abbreviation group is entirely "lean:" (7 of 7).

## 9. Steps

    uv run python scripts/measure_ambiguous_4.py power --out docs/results/ambiguous-4/power.json
    # commit and push this prereg, the suite, the script (sentences, echo rule), the tests and
    # the labelling brief; wait at least 6 minutes (the order rule is 300 s; S6aj landed at
    # 298 s); check that the prereg commit is an ancestor of origin/main; then
    uv run python scripts/measure_ambiguous_4.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous_4.py blind
    # translator, labeller 1; then
    uv run python scripts/measure_ambiguous_4.py blind2
    # labeller 2; then
    uv run python scripts/measure_ambiguous_4.py adjudicate
    # adjudicator; then
    uv run python scripts/measure_ambiguous_4.py labels
    uv run python scripts/measure_ambiguous_4.py summary --out docs/results/ambiguous-4.json

Nothing after the push changes the suite, the sentences, the definitions, the echo rule, the
briefs or the tests; any change is appended below as a labelled amendment and listed in the
write-up as a deviation.

## Amendments after the run (appended; the text above is unchanged)

- **Reporting, tests 4 and 5:** section 5 registers "raised" / "no evidence" for them; the
  first summary (`feb8c39`) stored only their Holm decision. The review-fix commit added the
  two reading strings (`readings.en_ask_vs_en_bare`, `readings.id_ask_vs_id_bare`; both
  "raised"), with "lowered (direction not registered)" for a rejection the other way, which
  did not occur.
- **Reporting, p values:** the rows outside the family (without the leaning tasks,
  descriptive) now also store the unrounded McNemar p to three significant figures
  (`p_exact`), since the 4-decimal `p_mcnemar` prints small p as 0.0. No number or decision
  changed.
