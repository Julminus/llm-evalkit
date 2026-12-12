# `consistency` and `pairwise` with `--isolate` on a live server. Written before the run (2026-12-13)

Committed before any judge reply below was generated.

**Question.** The judge-order study found that on a private Ollama 0.40.18 server with the
prompt cache off, a temperature-0 `judge` reply still depends on the request before it
(reversed order: 127 of 160 replies identical; reset before each case vs in order: 73 of 160),
and that a throwaway request before each judgment (`judge --isolate`) removes that. The
answer-order test found that for `run` (short answer prompts) neither the order nor
`run --isolate` changed any answer. `evalkit consistency` and `evalkit pairwise` take
`--isolate` since 2026-12-12, tested offline only. Not measured: whether their judge replies
depend on the order on a cache-off server, and whether `--isolate` makes them independent of it.
Their prompts are the judge's (long, several 512-token batches), and both send near-identical
prompts back to back: the 5 samples of one response (`consistency`), and a pair's two orders,
which share everything up to the first answer (`pairwise`).

**Method, fixed now.** The judge is qwen2.5:14b (S4's), with S4's inputs: the everyday suite
and the S2 answers in `examples/responses/`. Via the CLI, `-c 1`, `--no-cache`,
`--max-tokens 1024`, `--base-url` the private server:

- **consistency** (C): `evalkit consistency examples/suites/everyday.yaml
  examples/responses/everyday-s2-qwen2.5-7b.jsonl -j ollama:qwen2.5:14b -n 5` (temperature 0.7,
  seeds 0 to 4) on the suite's first 20 cases (en-01 to id-10, by `--case`): 100 judgments.
- **pairwise** (P): `evalkit pairwise examples/suites/everyday.yaml
  examples/responses/everyday-s2-qwen2.5-7b.jsonl examples/responses/everyday-s2-llama3.1-8b.jsonl
  -j ollama:qwen2.5:14b --temperature 0 --seed 0` on all 40 cases, both orders: 80 judgments.

"Reversed" runs a copy of the suite with its 40 cases in reverse order (prompts and checks
unchanged; the script checks that), so C reversed judges id-10 first and en-01 last; the 5
samples of a response and a pair's two orders keep their order. Before each condition marked
*fresh*, every model on that server is unloaded and `/api/ps` must be empty; the condition's
first request loads the model, with no warm-up request.

On a private server on port 11435 started with `LLAMA_ARG_CACHE_RAM=0` (its log must say
"prompt cache is disabled" on every load), for C and then for P, in this order:

- **O1**: fresh, suite order.
- **R**: fresh, reversed order.
- **I1**: fresh, suite order, `--isolate`.
- **IR**: fresh, reversed order, `--isolate`.
- **O2**: fresh, suite order (O1 again, last).

Then that server is stopped, and on a private server on port 11436 with the default prompt
cache (8,192 MiB; its log must say "prompt cache is enabled"), as the positive control, for C
and then for P:

- **H1**: fresh, suite order.
- **H2**: straight after H1, no reload, suite order (a warm re-run).

A condition is valid only if the server log shows exactly one model load during it (none
during H2), the cache setting above on that load, as many requests as the run's manifest
counts (twice that with `--isolate`), the model still loaded afterwards, no request that failed
at the server, and the memory watchdog took no action during it; otherwise it is rerun after
finding why. The log's per-request "cached n_tokens" and any "found better prompt" restores
are recorded per condition.

**Metric.** Per judgment (C: case x sample, 100; P: case x order, 80), whether the judge's raw
replies (re-asks included) are byte-identical, for the pairs O1-O2, O1-R, O1-I1, I1-IR, H1-H2;
secondary, per judgment whether the parsed result is the same (C: the four scores and the
failure modes; P: the preferred position), and per case whether P's verdict is the same; and
each run's headline numbers (C: cases with the same score in all 5 samples per dimension; P:
win rate and flip rate).

**Expectation, written now** (from the judge-order study; for each command separately):

1. O2 matches O1 on all judgments but at most 1 (the server is deterministic with the history
   fixed).
2. H2 differs from H1 on at least 4 judgments (a warm re-run with the cache on restores saved
   prompts; if not, the setup can't show that drift today and the rest says less).
3. I1 matches IR on all judgments but at most 1 (with the throwaway, the order doesn't matter).
4. R differs from O1 on at least 2 judgments (with the cache off the order still matters, as
   for `judge`). Less sure for C: only the first sample of each response follows a different
   request when reversed; its later samples follow its own earlier ones in both orders.
5. I1 differs from O1 on at least 10 of C's 100 and 8 of P's 80 judgments (in order, C's later
   samples and P's second order reuse almost the whole prompt computed before; isolated, every
   prompt is computed from the chat template's start).

**What I'll conclude.** If 1 fails for a command, its server isn't deterministic here and
nothing else is read for it. If 3 and 4 hold, with the cache off the order still changes that
command's replies and `--isolate` removes the dependence, so it is worth using there as for
`judge`. If 3 fails, `--isolate` doesn't make that command order-independent, and the README
says so. If nothing changes (R and I1 each match O1 on all but at most 1), then with the cache
off neither the order nor `--isolate` changed that command's replies on this subset; I'll then
report on how many judgments the shared start with the previous request actually differed
(from the log), which is what the test rests on, and not generalise past this subset. If R
matches O1 but I1 doesn't, reversing didn't matter here but isolating changes replies; the case
for `--isolate` then rests on the judge-order study, not on this. Whether a changed reply
changes a score or a verdict, and the headline numbers, are reported, not predicted. Any
result holds for this judge, these inputs, this build and this GPU only.

*Erratum, added after the run (2026-12-13): the Question's premise for `pairwise` was wrong.
Each request queues for the one concurrency slot, first come first served, so `pairwise` sends
every pair's A-first order and then every B-first one; a pair's two orders don't go out back to
back, and in order each judgment shares only the template's start (208 tokens) with the request
before it, so expectation 5's reason for P was wrong (it held: 45 of 80). A re-ask likewise goes
out after everything already waiting. The method, the expectations and what they lead to are
unchanged.*

*Note, added 2026-12-13 after the run (S6m): `consistency` and `pairwise` now isolate an
`ollama:` judge by default, so the in-order conditions (O1, R, O2, H1, H2) need `--no-isolate`
added to the commands above to run as they did; `scripts/measure_isolate_live.py` passes it.*
