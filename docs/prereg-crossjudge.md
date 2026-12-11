# Does the judge favour its own family? Written before the run (2026-12-11)

Committed before any judgment below was made, so the method can't follow the answer.

**Question.** Every judged score in this repository comes from qwen2.5:14b, and one of the
models it grades, qwen2.5:7b, is from its own family (README, "What's next" item 4). Does
the judge score its own family's answers higher than a judge from another family would?

**Method, fixed now:**

1. **Answers:** the three answer sets already saved in
   `docs/results/benchmark-s6-gemma/` (gemma3:12b, qwen2.5:7b, llama3.1:8b; 40 benchmark
   cases each; Ollama 0.40.18). No new answers.
2. **Second judge:** gemma3:12b, through `evalkit judge` with the same settings as the
   qwen2.5:14b runs there: judge prompt v1, check results shown, temperature 0, seed 0, at
   most 1,024 tokens, 2 re-asks, one request at a time, from a fresh load. The runs go to
   `docs/results/benchmark-crossjudge/judged-by-gemma3-12b-<model>/`. Note that gemma3:12b
   then judges its own answers too: a same-model case, the strongest version of the bias.
3. **Measures**, per judged dimension, on the cases where both judges gave that dimension a
   usable score for all three answer sets:
   - each judge's mean score for each answering model;
   - **qwen self-preference:** (qwen judge's qwen2.5:7b score − its mean of the other two)
     − (gemma judge's same difference), per case, then averaged;
   - **gemma self-preference:** (gemma judge's gemma3:12b score − its mean of the other two)
     − (qwen judge's same difference);
   - each with a seeded bootstrap 95% interval over cases (1,000 resamples, seed 11);
   - agreement between the two judges: exact agreement and Cohen's kappa (quadratic
     weights) on all 120 answers.
4. Nothing in the README's existing tables changes; the result gets its own section.

**Expectation, written now:** both self-preferences are positive but under 0.3 points on
every dimension, and every interval includes 0 (40 cases can't show a small bias). The two
judges agree exactly on under 60% of scores.
