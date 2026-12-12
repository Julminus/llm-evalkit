# Do answers depend on the request before them, with the cache off? Written before the run (2026-12-13)

Committed before any answer below was generated.

**Question.** The judge-order study found that on a private Ollama 0.40.18 server with the
prompt cache off, a temperature-0 judge reply still depends on the request before it
(reversed order: 127 of 160 replies identical), and that `evalkit judge --isolate` (a
throwaway request before each one) removes that. The answer-drift test found that, for
answers, turning the cache off was enough to make a warm re-run match a fresh one (40/40).
Not measured: whether an *answer* depends on the request before it when the cache is off,
and whether `evalkit run --isolate` (added 2026-12-12, tested offline only) changes any
answer beyond what the cache-off server already gives.

**Method, fixed now.** `evalkit run` (the CLI) with the answer-drift test's settings:
`examples/suites/benchmark.yaml`, `-p ollama:qwen2.5:7b`, temperature 0, seed 0,
`--max-tokens 1024`, `-c 1`, `--no-cache`. "Reversed" runs a copy of the suite with the 40
cases in reverse order (prompts and checks unchanged; the script checks that). Before each
condition marked *fresh*, every model on that server is unloaded and `/api/ps` must be empty;
the condition's first request loads the model, with no warm-up request (as the answer-drift
test's fresh runs).

On a private server on port 11435 started with `LLAMA_ARG_CACHE_RAM=0` (its log must say
"prompt cache is disabled" on every load), in this order:

- **O1**: fresh, suite order.
- **R**: fresh, reversed order.
- **I1**: fresh, suite order, `--isolate`.
- **IR**: fresh, reversed order, `--isolate`.
- **O2**: fresh, suite order (O1 again, last, so it spans the session).

Then that server is stopped, and on a private server on port 11436 with the default prompt
cache (8,192 MiB), as the positive control:

- **H1**: fresh, suite order.
- **H2**: straight after H1, no reload, suite order (a warm re-run).

A condition is valid only if the server log shows exactly one model load during it (none
during H2) and the memory watchdog took no action during it; otherwise it is rerun after
finding why. The log's per-request "cached n_tokens" (the start a prompt shares with what the
server last computed) and any "found better prompt" restores are recorded per condition.

**Metric.** Answers byte-identical, per case, for these pairs: O1-O2, O1-R, O1-I1, I1-IR,
H1-H2; and, as secondary checks, O1 against the answer-drift test's F0 (same build and
setting, a day earlier) and H1 against O1 (cache on vs off, both fresh).

**Expectation, written now.** The answer prompts are short (36 to 162 tokens with the template, one
512-token batch each), and at the character level no two cases share more than the chat
template's start, except en-mangoes and id-mangoes ("Andi "). So the start a case shares with
the request before it should be the same in every order and with or without the throwaway.

1. O2 matches O1 on at least 39 of 40 (the server is deterministic with the history fixed).
2. H2 differs from H1 on at least 4 of 40 (the warm drift reproduces with the cache on; if not,
   this setup can't show a drift today and the rest says less).
3. I1 matches IR on at least 39 of 40 (with the throwaway, the order doesn't matter).
4. R matches O1 on at least 38 of 40, and I1 matches O1 on at least 38 of 40; any difference
   on the first case of an order or a mangoes case. Less sure than 1 to 3: the judge-order
   study found that what the server computed first can carry over into later cases.

**What I'll conclude.** If 1 fails, the server isn't deterministic here and nothing else is
read. If 4 holds, with the cache off the order doesn't change answers on this suite and
`run --isolate` adds nothing measurable for answers here (only its cost). If R differs from O1
on more than 2 and 3 holds, the cache-off server isn't enough for answers and `--isolate`
fixes what is left. If 3 fails, `run --isolate` doesn't make answers order-independent. Any
result holds for this model, suite, build and GPU only.

*Erratum, added after the run (2026-12-13): the premise above was wrong in its detail. The
server log shows the en/id order-json and review-injection pairs also sharing 26 tokens (the
template's 24 plus 2), and the shared start differing between orders on 7 cases (4 with the
throwaway). The method, the expectations and what they lead to are unchanged; the README
reports this as a post hoc finding. The comparisons R-IR, O1-IR and W1-H2 in the results file
were not planned here.*
