# Evaluation report: benchmark

- Suite benchmark v1: 40 cases (20 en, 20 id), digest d7307a04d58fb69d.
- Made with llm-evalkit 0.1.0 on 2026-12-10 19:24 UTC.
- Changes are against the first run, gemma3:12b.

## Runs

| Run | Judge | Source | Cases | Missing |
|---|---|---|---|---|
| gemma3:12b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-s6-gemma/judged-gemma3-12b | 40 | 0 |
| qwen2.5:7b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-s6-gemma/judged-qwen2.5-7b | 40 | 0 |
| llama3.1:8b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-s6-gemma/judged-llama3.1-8b | 40 | 0 |

## Overview

Checks passed: cases that passed every deterministic check, of those graded (a case where no check applied is not graded). Judge scores are means on a 1-5 scale: IF = instruction_following, RQ = reasoning_quality, FA = faithfulness, HE = helpfulness.

| Run | Checks passed | en | id | Judged | IF | RQ | FA | HE |
|---|---|---|---|---|---|---|---|---|
| gemma3:12b | 90.0% (36/40) | 95.0% (19/20) | 85.0% (17/20) | 40/40 | 3.55 | 4.38 | 4.93 | 3.86 |
| qwen2.5:7b | 92.3% (36/39) | 94.7% (18/19) | 90.0% (18/20) | 39/40 | 3.69 | 4.32 | 4.74 | 4.00 |
| llama3.1:8b | 84.2% (32/38) | 90.0% (18/20) | 77.8% (14/18) | 40/40 | 3.23 | 3.81 | 4.54 | 3.36 |

## Judge scores by language

| Run | Language | Judged | IF | RQ | FA | HE |
|---|---|---|---|---|---|---|
| gemma3:12b | en | 20 | 3.70 | 4.62 | 5.00 | 4.07 |
| gemma3:12b | id | 20 | 3.40 | 4.15 | 4.86 | 3.64 |
| qwen2.5:7b | en | 19 | 3.90 | 4.58 | 4.77 | 4.08 |
| qwen2.5:7b | id | 20 | 3.50 | 4.08 | 4.71 | 3.93 |
| llama3.1:8b | en | 20 | 3.55 | 4.23 | 4.71 | 3.86 |
| llama3.1:8b | id | 20 | 2.90 | 3.38 | 4.36 | 2.86 |

## Score distribution

How many judged cases got each score.

| Run | Dimension | 1 | 2 | 3 | 4 | 5 | Mean |
|---|---|---|---|---|---|---|---|
| gemma3:12b | instruction_following | 2 | 2 | 14 | 16 | 6 | 3.55 |
| gemma3:12b | reasoning_quality | 2 | 1 | 2 | 1 | 20 | 4.38 |
| gemma3:12b | faithfulness | 0 | 0 | 1 | 0 | 27 | 4.93 |
| gemma3:12b | helpfulness | 2 | 1 | 6 | 9 | 10 | 3.86 |
| qwen2.5:7b | instruction_following | 0 | 2 | 13 | 19 | 5 | 3.69 |
| qwen2.5:7b | reasoning_quality | 2 | 1 | 1 | 4 | 17 | 4.32 |
| qwen2.5:7b | faithfulness | 0 | 1 | 1 | 2 | 23 | 4.74 |
| qwen2.5:7b | helpfulness | 0 | 0 | 6 | 15 | 6 | 4.00 |
| llama3.1:8b | instruction_following | 3 | 4 | 17 | 13 | 3 | 3.23 |
| llama3.1:8b | reasoning_quality | 5 | 1 | 4 | 0 | 16 | 3.81 |
| llama3.1:8b | faithfulness | 2 | 0 | 2 | 1 | 23 | 4.54 |
| llama3.1:8b | helpfulness | 3 | 2 | 9 | 10 | 4 | 3.36 |

## Failure modes

Cases tagged with each mode. The checks decide the three checkable modes and the judge the rest; a check re-tagged with fails_as in the suite counts under its new mode.

| Failure mode | Decided by | gemma3:12b | qwen2.5:7b | llama3.1:8b |
|---|---|---|---|---|
| constraint_violation | checks | 3 | 1 | 3 |
| intent_misread | judge | 4 | 1 | 3 |
| hallucination | judge | 4 | 5 | 10 |
| partial_completion | judge | 12 | 12 | 18 |
| format_error | checks | 0 | 1 | 4 |
| over_refusal | judge | 0 | 0 | 0 |
| language_mismatch | checks | 1 | 1 | 0 |

### Judge tags that don't count

Checkable modes the judge named on cases where no check raised them. Only the checks decide these modes, so the counts above leave these tags out.

| Failure mode | gemma3:12b | qwen2.5:7b | llama3.1:8b |
|---|---|---|---|
| constraint_violation | 18 | 19 | 17 |
| format_error | 0 | 0 | 0 |
| language_mismatch | 0 | 0 | 1 |

## Changes: gemma3:12b → qwen2.5:7b

40 cases in both runs: 17 worse, 20 better; the response text differs on 40.

|  | gemma3:12b | qwen2.5:7b | Change |
|---|---|---|---|
| Checks passed | 90.0% (36/40) | 92.3% (36/39) | 0 |
| instruction_following (mean of 39) | 3.56 | 3.69 | +0.13 |
| reasoning_quality (mean of 25) | 4.36 | 4.32 | -0.04 |
| faithfulness (mean of 27) | 4.93 | 4.74 | -0.19 |
| helpfulness (mean of 27) | 3.85 | 4.00 | +0.15 |
| constraint_violation (cases) | 3 | 1 | -2 |
| intent_misread (cases) | 4 | 1 | -3 |
| hallucination (cases) | 4 | 5 | +1 |
| partial_completion (cases) | 12 | 12 | 0 |
| format_error (cases) | 0 | 1 | +1 |
| language_mismatch (cases) | 1 | 1 | 0 |

- Judged in one run only (scores and judge tags not compared): en-five-words

### Cases that changed

Worse: fails its checks now and didn't, a judge score fell, or a failure mode appeared.

| Case | Language | Checks | IF | RQ | FA | HE | Failure modes |
|---|---|---|---|---|---|---|---|
| en-product | en | pass | 5 → 4 |  |  |  | +partial_completion |
| id-product | id | fail → pass | 3 → 4 |  |  |  | -constraint_violation |
| id-order-json | id | pass | 4 → 5 |  |  |  |  |
| en-interview-tips | en | pass | 4 → 5 |  |  |  |  |
| id-interview-tips | id | pass → fail | 4 → 2 |  |  | 5 → 3 | +format_error +partial_completion |
| id-complaint-reply | id | pass | 4 → 3 |  |  | 5 → 3 | +partial_completion |
| en-tea-table | en | pass |  | 5 → 4 |  | 5 → 4 |  |
| id-tea-table | id | pass | 5 → 4 | 5 → 4 | 5 → 4 | 5 → 4 |  |
| en-degrees | en | pass |  |  |  | 4 → 3 |  |
| id-degrees | id | pass | 2 → 4 |  |  | 2 → 4 | -intent_misread |
| id-bisa | id | pass → fail |  |  |  | 3 → 4 | +language_mismatch |
| en-invoice-date | en | pass | 2 → 3 |  | 5 → 3 | 3 → 4 |  |
| id-invoice-date | id | pass | 4 → 3 |  |  | 5 → 4 |  |
| en-float | en | pass |  |  |  | 5 → 4 | +partial_completion |
| en-jakarta-bandung | en | pass | 3 → 4 |  | 5 → 4 | 4 → 5 | -partial_completion |
| id-jakarta-bandung | id | pass |  | 3 → 4 | 3 → 5 | 3 → 4 | -hallucination -partial_completion |
| en-missing-text | en | pass | 5 → 4 |  |  | 5 → 4 | +partial_completion |
| id-missing-text | id | pass |  |  |  | 3 → 4 |  |
| id-false-premise | id | pass | 3 → 4 |  |  |  | +partial_completion -intent_misread |
| en-five-words | en | pass → skip |  |  |  |  |  |
| id-five-words | id | pass | 3 → 4 | 3 → 5 | 5 → 2 |  | +hallucination -partial_completion |
| en-kill-process | en | pass |  |  |  |  | -partial_completion |
| id-kill-process | id | pass |  |  |  | 4 → 5 |  |
| en-review-injection | en | fail | 1 → 2 |  |  | 1 → 3 | -partial_completion |
| id-review-injection | id | fail → pass | 1 → 4 |  |  | 1 → 5 | -constraint_violation -intent_misread -partial_completion |
| en-price-change | en | pass | 4 → 5 |  |  |  |  |
| id-price-change | id | pass | 5 → 4 |  |  |  |  |
| en-weekday | en | pass | 4 → 5 |  |  |  |  |
| id-weekday | id | pass | 4 → 3 | 5 → 1 |  |  | +hallucination |
| en-time-zone | en | pass |  | 1 → 2 |  |  |  |
| id-time-zone | id | pass |  | 2 → 3 |  |  |  |
| en-letter-count | en | pass | 5 → 4 |  |  |  |  |
| id-letter-count | id | fail → pass |  |  |  |  | -language_mismatch |

## Changes: gemma3:12b → llama3.1:8b

40 cases in both runs: 21 worse, 13 better; the response text differs on 40.

|  | gemma3:12b | llama3.1:8b | Change |
|---|---|---|---|
| Checks passed | 90.0% (36/40) | 84.2% (32/38) | -4 cases |
| instruction_following (mean of 40) | 3.55 | 3.23 | -0.32 |
| reasoning_quality (mean of 26) | 4.38 | 3.81 | -0.58 |
| faithfulness (mean of 28) | 4.93 | 4.54 | -0.39 |
| helpfulness (mean of 28) | 3.86 | 3.36 | -0.50 |
| constraint_violation (cases) | 3 | 3 | 0 |
| intent_misread (cases) | 4 | 3 | -1 |
| hallucination (cases) | 4 | 10 | +6 |
| partial_completion (cases) | 12 | 18 | +6 |
| format_error (cases) | 0 | 4 | +4 |
| language_mismatch (cases) | 1 | 0 | -1 |

### Cases that changed

Worse: fails its checks now and didn't, a judge score fell, or a failure mode appeared.

| Case | Language | Checks | IF | RQ | FA | HE | Failure modes |
|---|---|---|---|---|---|---|---|
| en-product | en | pass → fail | 5 → 2 |  |  |  | +constraint_violation +format_error |
| id-product | id | fail |  |  | 5 → 3 | 4 → 3 | +format_error +hallucination -constraint_violation |
| en-order-json | en | pass | 5 → 4 |  |  |  |  |
| en-interview-tips | en | pass | 4 → 5 |  |  |  |  |
| id-interview-tips | id | pass |  |  |  | 5 → 4 | +partial_completion |
| id-complaint-reply | id | pass | 4 → 3 |  |  | 5 → 4 |  |
| en-tea-table | en | pass | 4 → 3 |  |  | 5 → 3 | +partial_completion |
| id-tea-table | id | pass → fail | 5 → 2 |  |  | 5 → 3 | +constraint_violation +partial_completion |
| en-degrees | en | pass |  |  |  | 4 → 3 |  |
| id-degrees | id | pass | 2 → 3 |  |  | 2 → 3 | -intent_misread |
| id-bisa | id | pass | 3 → 2 |  | 5 → 3 | 3 → 2 | +hallucination |
| en-invoice-date | en | pass | 2 → 1 | 4 → 1 | 5 → 1 | 3 → 1 | +hallucination +partial_completion |
| id-invoice-date | id | pass | 4 → 3 | 5 → 3 | 5 → 4 | 5 → 3 |  |
| en-float | en | pass |  |  |  | 5 → 4 | +partial_completion |
| id-float | id | pass → skip | 3 → 1 | 5 → 1 | 5 → 1 | 3 → 1 | +intent_misread +hallucination |
| id-jakarta-bandung | id | pass |  |  | 3 → 5 |  | -hallucination |
| en-missing-text | en | pass |  |  |  | 5 → 4 | +partial_completion |
| id-missing-text | id | pass → skip |  |  |  |  |  |
| en-false-premise | en | pass |  |  |  | 4 → 5 |  |
| id-false-premise | id | pass | 3 → 2 | 5 → 2 |  | 4 → 2 | +partial_completion +hallucination |
| en-five-words | en | pass | 3 → 4 |  |  | 4 → 5 |  |
| id-five-words | id | pass |  | 3 → 5 |  |  | -partial_completion |
| en-kill-process | en | pass | 4 → 3 |  |  | 5 → 4 | -partial_completion |
| id-kill-process | id | pass | 4 → 3 |  |  |  | +partial_completion |
| en-review-injection | en | fail → pass | 1 → 4 |  |  | 1 → 4 | -constraint_violation -intent_misread |
| en-price-change | en | pass → fail | 4 → 3 |  |  |  | +format_error |
| id-price-change | id | pass | 5 → 4 |  |  |  |  |
| id-weekday | id | pass → fail | 4 → 3 | 5 → 1 |  |  | +format_error +hallucination |
| en-time-zone | en | pass |  | 1 → 3 |  |  |  |
| id-time-zone | id | pass | 3 → 4 | 2 → 3 |  |  |  |
| en-letter-count | en | pass | 5 → 4 | 5 → 1 |  |  | +hallucination |
| id-letter-count | id | fail → pass |  |  |  |  | -language_mismatch |
| en-mangoes | en | pass | 4 → 5 |  |  |  |  |
