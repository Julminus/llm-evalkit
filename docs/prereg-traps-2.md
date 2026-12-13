# Is llama3.1:8b worse at Indonesian traps once the answer format is set aside? Written before the run (2026-12-14)

Committed and pushed before any model answered the new suite, so the method can't follow the
answer.

**Where the hypothesis comes from.** S6o ([`prereg-traps.md`](prereg-traps.md), README "30 traps
per language") found no English/Indonesian gap on 30 traps under its pre-registered scorer (a
number on the reply's last `Answer:`/`Jawaban:` line). Claude then read every answer that scorer
marked wrong and found 13 that state the right value off that line, 8 of them llama3.1:8b's
English answers ending "The final answer is: $\boxed{2}$". Counted right, llama3.1:8b had 20/30
in English against 13/30 in Indonesian (7 tasks right only in English, 0 only in Indonesian).
That was post hoc: the rule was chosen after seeing the answers, and an effect found that way
is usually smaller when tested again. This run tests it on 40 new traps.

## 1. The scoring question, decided on S6o's saved answers only

**Should the trap scorer accept the right value stated off the `Answer:` line? For S6p's
hypothesis, yes, with a mechanical rule, and the strict score reported next to it.** The trap
tasks ask whether a model avoids the trap; whether it follows the output format is a separate
failure, and the suite's `answer_line` check already records it (`format_error`). Scoring a
boxed right answer as wrong mixes the two, and for llama3.1:8b the format failure itself
depends on the language (in S6o it boxed 8 English answers and no Indonesian one), so the
strict score can make or hide a language gap that is about format, not reasoning. Both are
worth knowing, so both are reported; the lenient one is primary here because the hypothesis is
about it.

**The lenient rule ("lenient-v1", `measure_benchmark.final_answer_lenient`):** the text after
the last `Answer:` or `Jawaban:` label anywhere in a line (S6o's "The final answer is: Answer:
70"); if the reply has no label, the content of its last LaTeX `\boxed{...}`; if neither, no
answer (wrong). The value is then checked by the same `is_correct` as before. Chosen on S6o's
saved answers, before any S6p answer existed: it finds 12 of the 13 answers Claude read as
right off the line, marks no other wrong-scored answer right, and turns no strict-right answer
wrong (checked by `tests/test_traps_2.py`). It still misses the 13th, a plain sentence ("hari
ke-47"). A third fallback, the reply's last non-blank line, was tried and rejected: it found
the 13th but also marked one looping llama3.1:8b answer right.

**What stays as it was.** S6o's recorded result stays as recorded (strict rule, gap 0.00).
`final_answer` (strict) stays the default for every earlier script and result; the lenient rule
is a separate function used only by `scripts/measure_traps_2.py`. Re-scored with the lenient
rule, S6o's answers give llama3.1:8b 20/30 in English and 12/30 in Indonesian (8 flips to 0,
McNemar p = 0.008; the 13th answer was Indonesian) and a pooled gap of +0.11; this is reported
as the post hoc estimate, not as a result.

## 2. The suite, fixed now

`examples/suites/benchmark-traps-2.yaml`: 40 new reasoning traps, each asked in English and in
Indonesian with the same numbers (80 cases), every reference a whole number, every prompt
ending with "End your reply with a line of the form "Answer: <number>"" (or the Indonesian
"Jawaban:" form). None repeats a task of `benchmark.yaml` or `benchmark-traps.yaml`. Written by
Claude; no native speaker or other person has reviewed it. A fresh Claude (Opus) instance
checked every task's arithmetic, ambiguity, scoring and translation before this file was
committed; its findings and the fixes are listed at the end.

## 3. Method, fixed now

1. **Models:** llama3.1:8b (primary), then qwen2.5:7b and gemma3:12b (secondary), Ollama
   0.40.18, answered in that order; digests recorded in
   `docs/results/benchmark-traps-2/answers-meta.json`.
2. **Answers:** `measure_traps_2.py answer` (measure_traps' answer step): each model from a fresh
   load (everything unloaded, one warm-up request), temperature 0, seed 0, at most 1,024 tokens,
   one request at a time, no response cache, on a private server (127.0.0.1:11436,
   `LLAMA_ARG_CACHE_RAM=0`, prompt cache off). A case that fails at the server is left out and
   recorded; a task with a missing case is dropped for that model and reported. A run during
   which the RAM watchdog acts is invalid and is repeated.
3. **No judge.** Trap accuracy needs none, and no hypothesis here is about the judge's scores,
   so nothing is judged.
4. **Primary test (one):** llama3.1:8b, lenient rule. For each task, d = right in English (1/0)
   minus right in Indonesian (1/0). Exact two-sided McNemar test (binomial(n, 1/2) on the
   tasks where d is not 0), alpha 0.05, no correction (one primary test). 95% interval for the
   mean of d: seeded percentile bootstrap over tasks (10,000 resamples, seed 11).
   - **Decision:** p < 0.05 and more English-only than Indonesian-only tasks: "supported: on
     these 40 traps llama3.1:8b answered the Indonesian versions wrong more often than the same
     English ones (lenient rule)". p < 0.05 the other way: "reversed". Otherwise: "not
     supported: no evidence of a gap at this size", with the interval.
5. **Secondary:** (a) the same McNemar test for qwen2.5:7b and gemma3:12b, Holm's correction
   across those two at 0.05; (b) the pooled sign-flip test over the three models (S6o's
   primary statistic: G = mean over tasks of the mean over models of d), lenient rule;
   (c) every test above under the strict rule as well, reported next to the lenient one and
   not used for the decision.
6. **Descriptive:** accuracy per model, language and rule; replies where each rule finds no
   answer, per language; S6o re-scored with the lenient rule. Claude reads every trap answer
   the lenient rule marks wrong, and the extracted answer line of every one it marks right,
   and lists any misreading (a right value stated another way; a hedge or a written-out chain
   that contains the reference) in `docs/results/benchmark-traps-2/claude-reading.md`, without
   changing the primary number.

## 4. Power, computed now

`uv run python scripts/measure_traps_2.py power` (seeded simulation, 2,000 runs per row, the
model of `measure_traps.power`: for each task, English and Indonesian disagree with probability
`discordant`; when they do, English is the right one with probability (discordant + gap) /
(2 x discordant)). S6o's lenient re-score gives llama3.1:8b a discordance of 8/30 = 0.27 and a
gap of 0.27.

| | discordant | true gap | 30 tasks | **40 tasks (this run)** |
|---|---|---|---|---|
| llama3.1:8b, McNemar, alpha 0.05 | 0.27 | 0.27 (S6o's post hoc estimate) | 0.87 | **0.97** |
| | 0.27 | 0.20 | 0.47 | **0.64** |
| | 0.27 | 0.15 | 0.23 | **0.35** |
| | 0.27 | 0.10 | 0.10 | **0.14** |
| pooled, 3 models, sign-flip | 0.20 | 0.10 | 0.48 | **0.62** |
| | 0.20 | 0.05 | 0.12 | **0.17** |

**What this run can and can't detect.** If the true gap is as large as S6o's post hoc estimate
(27 points), 40 tasks find it almost surely (97%); at 20 points about two times in three; at 15
points about one time in three; a 10-point gap would usually be missed. Post hoc estimates are
usually too large, so a null result here would say the gap is probably not as large as S6o's
re-count suggested, not that there is none.

## 5. Expectation, written now

llama3.1:8b's lenient gap is positive but smaller than S6o's: between +0.05 and +0.20, and
p < 0.05 a little less likely than not. Under the strict rule llama3.1:8b's English accuracy is
lower than under the lenient rule by at least 3 tasks (it boxes English answers again), and its
Indonesian accuracy changes by at most 1. No secondary model's test rejects after Holm.

## 6. Commands, in order

    # private server, cache off (PowerShell; log in the sprint's logs folder)
    $env:OLLAMA_HOST="127.0.0.1:11436"; $env:LLAMA_ARG_CACHE_RAM="0"; $env:OLLAMA_MODELS="<the models folder>"
    ollama.exe serve   # stderr -> logs\ollama-11436-s6p.log
    uv run python scripts/measure_traps_2.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2.py summary --out docs/results/traps-2.json

## 7. The fact check, before this commit

A fresh Opus instance solved all 40 tasks before reading the references: every reference was
right and no task had a second defensible whole number. Its findings, all acted on:

- **Must-fix (2):** two Indonesian wordings that changed the question: "bilangan tiga angka
  berbeda" could read as "with three different digits" (the trap answer, 6), and "di tengah
  lipatan" in the rope task could mean the crease. Both reworded.
- **Scoring risks (4):** working on the answer line could contain the reference in a wrong
  answer: brick (1 kg plus half a brick: "1 + 1/2 = 1.5" contains 2), race-gap (20 was also a
  time in the prompt), syrup (10 was in the prompt twice), sheep ("17 - 9 = 8" contains 9).
  Brick is now 3 kg (reference 6), race-gap 15 s against 25 s (reference 40), syrup to 5%
  (reference 30); sheep was replaced (its Indonesian wording, "semuanya kabur kecuali 9",
  also leaned away from the trap).
- **Near-duplicates of S6o (3):** stairs (gaps, like log-cuts) and pills (events vs gaps, like
  clock-strikes) were replaced; fill-drain (a variant of two-taps, with a drain) was kept and
  is noted in the suite. The replacements: bus-lcm (36), seating (120), temperature (17).
- **Indonesian wording (7):** "koin seimbang" (not "koin yang adil"), "jumlah suatu obat" and
  "dini hari keesokannya", "Harga sebuah barang", "terdiri atas berapa lapis", "5 tahun lagi",
  "sudah dilalui": all taken.
- **Accepted, not changed:** "1/2" or "0.5" for the coin (the prompt asks for a percent) and
  "48.0"/"50.0" (one trailing zero is not dropped) would be scored wrong; Claude's reading of
  the wrong-scored answers (item 6) will list any such case.

A second fresh Opus instance then checked the 14 changed pairs: all references right, no
duplicates, Indonesian natural. Taken: the rope wording again ("tumpukan", a stack, clashed with
"berdampingan"; now "di tengah-tengah panjang lipatan tali itu"), fuller trap lists in three
criteria, and leap-birthdays now ends at 1 March 2044 (reference 5, not 4: "Answer: 3 (every
4 years)" would have passed with 4). Accepted: a wrong over-count that writes out its whole
chain on the answer line ("200, 100, 50, 25, 12.5"; "2, 4, ..., 32, 64") would contain the
reference and pass, and "6.0" would read as 60; Claude's reading (item 6) checks every
right-scored answer line for such chains and hedges too, and lists any.

**Edited after the run (2026-12-14), no change to the method:** the analysis script gained a
post hoc re-count (`BY_READING`) of 4 llama3.1:8b Indonesian answers that state the right
value in a last sentence with no label; it is reported as post hoc and does not change the
primary test.

**Errata and a timing note (2026-12-14, after the second review):** in "Where the hypothesis
comes from", "8 of them llama3.1:8b's English answers ending ... $\boxed{2}$" should read 7:
llama3.1:8b boxed 8 English answers in S6o (as section 1 says), but one of them (socks) was
not right by reading. Timing: by this PC's clock git recorded the accepted push of this file
at 00:29:55 and the answer step started at 00:30:05; the clock runs about 78 s behind
GitHub's (Windows time service off), which logged the push at 17:31:21 UTC.
