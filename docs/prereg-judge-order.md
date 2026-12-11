# Why does the judge change its mind on identical answers? Written before the run (2026-12-12)

Committed before any judgment below was made, so the method can't follow the result.

**Question.** In the Sailor2 run ([README](../README.md#sailor2)), qwen2.5:14b judged answers that
were byte-identical to the gemma run's, with the same prompt, temperature 0 and seed 0, on the
same Ollama build (0.40.18), and its reply still changed on 8 to 12 of 40 cases per model. That
moved a gap by up to 0.50, as much as the effects being measured. S6b saw the same with
answers: two fresh loads agreed, a second run on a warm server didn't. The README's guess is
that a reply depends on what the server processed since the model was loaded. This tests that
guess, and whether a cheap reset makes judging reproducible.

**Method, fixed now.** The 160 answers in `docs/results/benchmark-sea/` (four models × 40
cases), judged by qwen2.5:14b with the same `Judge` settings as the benchmark (prompt v1,
temperature 0, seed 0, at most 1,024 tokens, one request at a time, no cache), one case per
request, in five conditions (`scripts/measure_judge_order.py`):

- **A1 and A2, in order:** a fresh load (every model unloaded, the judge loaded with one "Hi"
  request, as the benchmark does), then the 160 cases in the benchmark's order (sailor2:8b,
  qwen2.5:7b, gemma3:12b, llama3.1:8b; suite order within each). A1 and A2 are separate fresh
  loads.
- **B, reversed:** a fresh load, then the same 160 in reverse order.
- **C1 and C2, cold:** a fresh load before every case.
- **D, reset:** one fresh load, then before every case one "Hi" request, without unloading.

Measured for each pair compared: replies identical (the judge's raw reply text, every re-ask
included), cases where any score changed, and the Sailor2 result (sailor2:8b's Indonesian gap
minus qwen2.5:7b's, per dimension, with `scripts/measure_gap.py`) under each condition. Also
A1 against the Sailor2 run's own judgments (`docs/results/benchmark-sea.json`), made the same
way as A1.

**Expectation, written now:**

1. A1 reproduces the Sailor2 run's judge replies on at least 155 of 160 cases, and A2 matches
   A1 on at least 155: from the same start, the same sequence gives the same replies.
2. B differs from A1 on at least 16 of 160 replies: order matters.
3. C1 and C2 agree on at least 155, and D agrees with C1 on at least 155: a reset before each
   case makes each reply independent of what came before, and a "Hi" request is as good as a
   reload.

If 2 fails, the history guess is wrong and the earlier differences need another explanation
(what ran on the GPU before the judge loaded, say). If 1 fails, the server isn't even
reproducible from the same start, and no reset will fix that.
