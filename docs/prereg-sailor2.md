# Does Southeast-Asian pretraining close the Indonesian gap? Written before the run (2026-12-11)

Committed before any answer below was generated, so the method can't follow the result.

**Question.** On the 40-case benchmark (20 tasks, each asked in English and in Indonesian),
every model so far scores lower in Indonesian. Sailor2-8B (Sea AI Lab) is Qwen2.5-7B with
continued pretraining on Southeast-Asian languages, Indonesian among them. Against
qwen2.5:7b, its own base, does that pretraining narrow the gap?

**Method, fixed now:**

1. **Run:** `scripts/measure_benchmark.py --models sailor2:8b qwen2.5:7b gemma3:12b
   llama3.1:8b --out docs/results/benchmark-sea.json`: every model from a fresh load, the same
   settings as S6 and S6b (temperature 0, seed 0, at most 1,024 tokens, one request at a
   time), judged by qwen2.5:14b with prompt v1. All four in one run on one Ollama build, so
   they compare with each other; the build is recorded in the manifests.
2. **The gap, per model and judged dimension:** for each task, the Indonesian score minus the
   English score (tasks where both versions got a usable score on that dimension); its mean,
   with a seeded bootstrap 95% interval over tasks (1,000 resamples, seed 7).
3. **The comparison that answers the question:** sailor2:8b's gap minus qwen2.5:7b's, per
   task, on the same tasks, with the same bootstrap. Also reported: each model's mean scores
   per language, and the reasoning-trap answers right in each language, as in S6.
4. **Reproducibility check:** `--summary docs/results/benchmark-sea.json --against
   docs/results/benchmark-s6-gemma.json` for the three models both runs share.

**Expectation, written now:** sailor2:8b's Indonesian gap is smaller than qwen2.5:7b's by more
than 0.1 points on at least two of the four dimensions, but no interval for the difference
excludes 0 (20 tasks are few). Its English scores are within 0.2 of qwen2.5:7b's.
