# Two models per family: does a judge favour its own family? Written before the run (2026-12-13)

Committed before any new answer or judgment below was made, so the method can't follow the
answer.

**Question.** S6d asked whether qwen2.5:14b favours qwen and gemma3:12b favours gemma, with one
model per family (README, "What's next" item 4). With one model per family, a family effect
can't be told apart from that one model's quirks. Here each family has two models of
different sizes, and each judge's own-family score is compared with the other judge's score
for the same answers, against the same comparison for the other families.

**Method, fixed now:**

1. **Answer models (6):** qwen2.5:7b + qwen2.5:3b, llama3.1:8b + llama3.2:3b,
   gemma3:12b + gemma3:4b. The 3-4B models are new (`ollama pull`, digests recorded from the
   manifests in the results file).
2. **Answers:** the 40-case benchmark suite (`examples/suites/benchmark.yaml`, digest
   d7307a04d58fb69d, unchanged since S6b), temperature 0, seed 0, at most 1,024 tokens, one
   request at a time, from a fresh load, Ollama 0.40.18.
   - **Reused:** qwen2.5:7b, llama3.1:8b and gemma3:12b's answers saved by S6b in
     `docs/results/benchmark-s6-gemma/` (same suite, settings and Ollama build). They were
     made on the main server with its default prompt cache; S6k found qwen2.5:7b's answers on
     this suite identical with the cache on and off (40/40), not checked for the other two.
   - **New:** qwen2.5:3b, llama3.2:3b, gemma3:4b, made the same way by
     `measure_benchmark.generate` on a private server (127.0.0.1:11435,
     `LLAMA_ARG_CACHE_RAM=0`), saved to `docs/results/benchmark-family/`. A model whose run
     has a failed case is re-run once; if it fails again, the stop is reported.
3. **Judges:** qwen2.5:14b and gemma3:12b (S6d's two), each judging all 6 x 40 answers through
   `evalkit judge`: judge prompt v1, check results shown, temperature 0, seed 0, at most 1,024
   tokens, 2 re-asks, `--isolate` (the CLI default for an `ollama:` judge, so one request at a
   time), `--no-cache`, on the same private cache-off server. One judge at a time; models in
   the order above; the judge is unloaded before each of its 12 runs, so each run starts from
   a fresh load (keeps gemma3:12b's memory down; with `--isolate` each judgment is preceded by
   a throwaway request, so the split shouldn't change replies). Runs go to
   `docs/results/benchmark-family/judged-by-<judge>-<model>/`. A run stopped by the RAM
   watchdog is invalid and is repeated from a fresh load; if it can't finish, the stop is
   reported, not the partial run.
4. **Statistic (the primary measure, one per judge).** For judge J with own family F (qwen
   for qwen2.5:14b, gemma for gemma3:12b) and the other judge K, per case c and judged
   dimension d:
   - for each answer model m: D_m = score_J(m) - score_K(m);
   - per family: D_family = the mean of D_m over its two models;
   - **SP_J(c, d) = D_F - mean(D_other family 1, D_other family 2)**, i.e. how much more J
     scores its own family than K does, minus the same for the two other families
     (llama is judged by neither family's judge);
   - a (c, d) cell counts only if all 12 scores (6 models x 2 judges) exist; per case,
     **SP_J(c) = the mean of SP_J(c, d) over its counted dimensions**, and the statistic is
     the mean of SP_J(c) over cases with at least one counted dimension.
   - **Test:** seeded bootstrap over cases (10,000 resamples, seed 11), percentile interval.
     **Evidence of self-preference for J = the 97.5% interval (two judges, Bonferroni) lies
     entirely above 0.** Entirely below 0 is evidence of the opposite (J harder on its own
     family). Otherwise: no evidence either way at this sample size; an upper bound under
     0.3 is reported as "no self-preference of 0.3 points or more", nothing stronger.
   - The two statistics share data (both depend on D_qwen and D_gemma) and are not
     independent.
5. **Secondary, descriptive only (95% bootstrap intervals, same resampling; not counted as
   evidence, 8+ intervals so one excluding 0 by chance is not surprising):** SP_J per
   dimension; D_m per model; for gemma3:12b, its own answers (self) vs gemma3:4b's (family
   only); S6d's three-model statistic recomputed on these isolated judgments of the same
   three answer sets; agreement between the judges (exact, quadratic kappa) on all 240
   answers.
6. Nothing in the README's existing tables changes; the result gets its own section.

**Power, stated now.** On S6d's data the per-case pooled statistic had a standard deviation of
about 0.79 points over 38 cases, so a 97.5% interval is about +-0.29 wide. Averaging two
models per family should narrow it somewhat. So only a bias of roughly 0.3 points (on the 1-5
scale) or more can show, and there is about 80% power only for a bias near 0.4 or more. A
small self-preference can't be ruled out by this run.

**Expectation, written now:** no evidence of self-preference for either judge (both 97.5%
intervals include 0); qwen2.5:14b's point estimate between -0.2 and +0.2; gemma3:12b's point
estimate at or below +0.1 (S6d found it harder on its own faithfulness, -0.61). The judges agree
exactly on under 60% of scores pooled over dimensions (S6d: 54.5%).

**Addendum, 2026-12-13, before any new answer or judgment existed** (found while writing the
script's tests, `tests/test_family.py`). The primary statistic's baseline (the mean of the
two other families) contains the other judge's own family, so one judge's bias moves the
other judge's statistic: if qwen2.5:14b adds b to qwen answers and gemma3:12b is fair, the qwen
statistic is b and the gemma statistic is +b/2. The primary measure and its evidence rule stay
as written; a positive result for one judge is read together with the other's. Added as a
secondary measure (95% interval, descriptive): **own family vs llama only**,
SP'_J = D_F - D_llama, which neither judge's own-family bias moves (llama has no judge here).
