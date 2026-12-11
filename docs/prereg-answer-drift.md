# Does the prompt cache explain S6b's warm-server answer drift? Written before the run (2026-12-12)

Committed before any answer below was generated.

**Question.** S6b found that two fresh loads of qwen2.5:7b gave the same 40 benchmark answers,
but a second run on the already-warm server changed 12 of 40 (README, "Temperature 0 and a
fixed seed are not enough"). The judge-order study then found that Ollama 0.40's llama-server
keeps earlier prompts in a host-memory cache and, when an identical prompt comes again,
restores the saved one (its log: "found better prompt ... f_sim = 1.000"), which changed
judge replies. The guess: a warm second run sends every prompt a second time, so each is
restored from the cache instead of computed the way the first run computed it.

**Method, fixed now.** `evalkit run examples/suites/benchmark.yaml -p ollama:qwen2.5:7b` with
S6's settings (temperature 0, seed 0, at most 1,024 tokens, `--concurrency 1`, `--no-cache`),
four runs:

- **F1, W1 on the PC's own server** (default 8,192 MiB prompt cache): F1 right after unloading
  every model (a fresh load), W1 straight after it on the warm server.
- **F0, W0 on a private server started with `LLAMA_ARG_CACHE_RAM=0`** (same build and model
  files), in the same way.

Compared: answers byte-identical, per pair.

**Expectation, written now:**

1. W1 differs from F1 on at least 4 of 40 answers (the drift reproduces with the cache on).
2. W0 matches F0 on at least 39 of 40 (with the cache off, a warm run is a fresh run).
3. F0 matches F1 on at least 39 of 40 (in a first pass no prompt repeats, so the cache has
   nothing identical to restore).

If 1 fails, the drift doesn't reproduce today and this says nothing. If 1 holds and 2 fails,
the cache isn't (all of) the cause.

*Erratum, added after the run (2026-12-12): the drift was found by the earlier runner
measurement (README, "Regression diffs on real runs"), not S6b, and on the everyday suite
(200 tokens, Ollama 0.40.16), not the benchmark. The method and the expectation are unchanged;
this run tests the mechanism on the benchmark suite and 0.40.18.*
