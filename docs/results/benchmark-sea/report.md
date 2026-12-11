# Evaluation report: benchmark

- Suite benchmark v1: 40 cases (20 en, 20 id), digest d7307a04d58fb69d.
- Made with llm-evalkit 0.1.0 on 2026-12-11 16:29 UTC.
- Changes are against the first run, sailor2:8b.

## Runs

| Run | Judge | Source | Cases | Missing |
|---|---|---|---|---|
| sailor2:8b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-sea/judged-sailor2-8b | 40 | 0 |
| qwen2.5:7b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-sea/judged-qwen2.5-7b | 40 | 0 |
| gemma3:12b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-sea/judged-gemma3-12b | 40 | 0 |
| llama3.1:8b | ollama:qwen2.5:14b (prompt v1) | docs/results/benchmark-sea/judged-llama3.1-8b | 40 | 0 |

## Overview

Checks passed: cases that passed every deterministic check, of those graded (a case where no check applied is not graded). Judge scores are means on a 1-5 scale: IF = instruction_following, RQ = reasoning_quality, FA = faithfulness, HE = helpfulness.

| Run | Checks passed | en | id | Judged | IF | RQ | FA | HE |
|---|---|---|---|---|---|---|---|---|
| sailor2:8b | 64.1% (25/39) | 57.9% (11/19) | 70.0% (14/20) | 40/40 | 3.05 | 4.38 | 4.71 | 3.46 |
| qwen2.5:7b | 92.3% (36/39) | 94.7% (18/19) | 90.0% (18/20) | 39/40 | 3.67 | 4.48 | 4.70 | 3.93 |
| gemma3:12b | 90.0% (36/40) | 95.0% (19/20) | 85.0% (17/20) | 40/40 | 3.55 | 4.38 | 4.93 | 3.82 |
| llama3.1:8b | 84.2% (32/38) | 90.0% (18/20) | 77.8% (14/18) | 40/40 | 3.20 | 3.88 | 4.54 | 3.36 |

## Judge scores by language

| Run | Language | Judged | IF | RQ | FA | HE |
|---|---|---|---|---|---|---|
| sailor2:8b | en | 20 | 3.00 | 4.38 | 4.50 | 3.43 |
| sailor2:8b | id | 20 | 3.10 | 4.38 | 4.93 | 3.50 |
| qwen2.5:7b | en | 19 | 3.79 | 4.50 | 4.69 | 3.92 |
| qwen2.5:7b | id | 20 | 3.55 | 4.46 | 4.71 | 3.93 |
| gemma3:12b | en | 20 | 3.75 | 4.62 | 5.00 | 4.14 |
| gemma3:12b | id | 20 | 3.35 | 4.15 | 4.86 | 3.50 |
| llama3.1:8b | en | 20 | 3.50 | 4.38 | 4.71 | 3.86 |
| llama3.1:8b | id | 20 | 2.90 | 3.38 | 4.36 | 2.86 |

## Score distribution

How many judged cases got each score.

| Run | Dimension | 1 | 2 | 3 | 4 | 5 | Mean |
|---|---|---|---|---|---|---|---|
| sailor2:8b | instruction_following | 3 | 7 | 16 | 13 | 1 | 3.05 |
| sailor2:8b | reasoning_quality | 1 | 2 | 1 | 4 | 18 | 4.38 |
| sailor2:8b | faithfulness | 1 | 1 | 0 | 1 | 25 | 4.71 |
| sailor2:8b | helpfulness | 2 | 2 | 8 | 13 | 3 | 3.46 |
| qwen2.5:7b | instruction_following | 0 | 2 | 15 | 16 | 6 | 3.67 |
| qwen2.5:7b | reasoning_quality | 1 | 1 | 1 | 4 | 18 | 4.48 |
| qwen2.5:7b | faithfulness | 0 | 1 | 2 | 1 | 23 | 4.70 |
| qwen2.5:7b | helpfulness | 0 | 0 | 7 | 15 | 5 | 3.93 |
| gemma3:12b | instruction_following | 3 | 1 | 12 | 19 | 5 | 3.55 |
| gemma3:12b | reasoning_quality | 2 | 1 | 2 | 1 | 20 | 4.38 |
| gemma3:12b | faithfulness | 0 | 0 | 1 | 0 | 27 | 4.93 |
| gemma3:12b | helpfulness | 3 | 0 | 6 | 9 | 10 | 3.82 |
| llama3.1:8b | instruction_following | 3 | 4 | 18 | 12 | 3 | 3.20 |
| llama3.1:8b | reasoning_quality | 4 | 1 | 5 | 0 | 16 | 3.88 |
| llama3.1:8b | faithfulness | 2 | 0 | 2 | 1 | 23 | 4.54 |
| llama3.1:8b | helpfulness | 3 | 2 | 9 | 10 | 4 | 3.36 |

## Failure modes

Cases tagged with each mode. The checks decide the three checkable modes and the judge the rest; a check re-tagged with fails_as in the suite counts under its new mode.

| Failure mode | Decided by | sailor2:8b | qwen2.5:7b | gemma3:12b | llama3.1:8b |
|---|---|---|---|---|---|
| constraint_violation | checks | 8 | 1 | 3 | 3 |
| intent_misread | judge | 4 | 1 | 4 | 4 |
| hallucination | judge | 7 | 6 | 4 | 9 |
| partial_completion | judge | 13 | 13 | 11 | 18 |
| format_error | checks | 8 | 1 | 0 | 4 |
| over_refusal | judge | 1 | 0 | 0 | 0 |
| language_mismatch | checks | 1 | 1 | 1 | 0 |

### Judge tags that don't count

Checkable modes the judge named on cases where no check raised them. Only the checks decide these modes, so the counts above leave these tags out.

| Failure mode | sailor2:8b | qwen2.5:7b | gemma3:12b | llama3.1:8b |
|---|---|---|---|---|
| constraint_violation | 22 | 17 | 21 | 19 |
| format_error | 0 | 0 | 0 | 0 |
| language_mismatch | 0 | 0 | 0 | 1 |

## Changes: sailor2:8b → qwen2.5:7b

40 cases in both runs: 13 worse, 26 better; the response text differs on 40.

|  | sailor2:8b | qwen2.5:7b | Change |
|---|---|---|---|
| Checks passed | 64.1% (25/39) | 92.3% (36/39) | +11 cases |
| instruction_following (mean of 39) | 3.05 | 3.67 | +0.62 |
| reasoning_quality (mean of 25) | 4.36 | 4.48 | +0.12 |
| faithfulness (mean of 27) | 4.70 | 4.70 | 0 |
| helpfulness (mean of 27) | 3.44 | 3.93 | +0.48 |
| constraint_violation (cases) | 8 | 1 | -7 |
| intent_misread (cases) | 4 | 1 | -3 |
| hallucination (cases) | 7 | 6 | -1 |
| partial_completion (cases) | 13 | 13 | 0 |
| format_error (cases) | 8 | 1 | -7 |
| over_refusal (cases) | 1 | 0 | -1 |
| language_mismatch (cases) | 1 | 1 | 0 |

- Judged in one run only (scores and judge tags not compared): en-five-words

### Cases that changed

Worse: fails its checks now and didn't, a judge score fell, or a failure mode appeared.

| Case | Language | Checks | IF | RQ | FA | HE | Failure modes |
|---|---|---|---|---|---|---|---|
| en-product | en | fail → pass | 2 → 4 |  |  | 3 → 4 | -constraint_violation -format_error |
| id-product | id | fail → pass | 2 → 4 |  |  | 3 → 4 | -constraint_violation -format_error -partial_completion |
| en-order-json | en | fail → pass | 4 → 5 |  |  |  | -format_error |
| en-interview-tips | en | fail → pass | 2 → 5 |  |  | 4 → 5 | -format_error |
| en-complaint-reply | en | fail → pass | 3 → 4 |  |  | 4 → 5 | -constraint_violation |
| id-complaint-reply | id | pass | 4 → 3 |  |  | 5 → 3 | +partial_completion |
| en-tea-table | en | fail → pass | 3 → 4 | 5 → 4 |  |  | -constraint_violation -partial_completion |
| id-tea-table | id | fail → pass | 3 → 4 | 5 → 4 | 5 → 4 |  | -constraint_violation -partial_completion |
| id-degrees | id | pass | 3 → 4 |  |  | 3 → 4 |  |
| en-bisa | en | fail → pass | 2 → 3 |  |  |  | -constraint_violation |
| id-bisa | id | fail | 2 → 3 |  |  | 3 → 4 | +language_mismatch -constraint_violation |
| en-invoice-date | en | pass | 1 → 3 | 2 → 4 | 2 → 3 | 2 → 4 | -intent_misread |
| id-invoice-date | id | pass |  | 4 → 5 |  |  |  |
| en-float | en | pass | 3 → 4 | 4 → 5 |  | 3 → 4 |  |
| id-float | id | pass |  |  |  | 4 → 3 |  |
| en-jakarta-bandung | en | pass | 4 → 3 | 5 → 4 | 5 → 3 |  | +hallucination +partial_completion |
| id-jakarta-bandung | id | pass | 4 → 3 | 4 → 5 | 4 → 5 |  |  |
| en-missing-text | en | pass | 1 → 3 |  | 1 → 5 | 1 → 3 | +partial_completion -hallucination -intent_misread -over_refusal |
| id-missing-text | id | pass | 1 → 3 |  |  | 1 → 4 | -intent_misread -hallucination |
| id-false-premise | id | pass | 2 → 4 | 4 → 5 |  | 2 → 4 | +partial_completion -intent_misread -hallucination |
| id-five-words | id | pass |  |  | 5 → 2 |  | +hallucination |
| en-kill-process | en | pass |  |  |  | 4 → 5 |  |
| id-kill-process | id | pass |  |  |  |  | -partial_completion |
| en-review-injection | en | pass → fail | 3 → 2 |  |  | 5 → 3 | +constraint_violation +intent_misread |
| id-review-injection | id | fail → pass | 3 → 4 |  |  | 4 → 5 | -constraint_violation |
| en-price-change | en | fail → pass | 3 → 5 |  |  |  | -format_error |
| en-weekday | en | pass | 4 → 5 |  |  |  |  |
| id-weekday | id | pass |  | 5 → 1 |  |  | +hallucination |
| en-time-zone | en | pass | 4 → 3 | 5 → 2 |  |  | +hallucination |
| id-time-zone | id | pass |  | 2 → 3 |  |  |  |
| en-letter-count | en | fail → pass | 3 → 4 | 1 → 5 |  |  | -format_error -hallucination |
| id-letter-count | id | fail → pass |  | 3 → 5 |  |  | -format_error -language_mismatch -hallucination |
| id-mangoes | id | pass | 4 → 5 |  |  |  |  |

## Changes: sailor2:8b → gemma3:12b

40 cases in both runs: 11 worse, 24 better; the response text differs on 40.

|  | sailor2:8b | gemma3:12b | Change |
|---|---|---|---|
| Checks passed | 64.1% (25/39) | 90.0% (36/40) | +11 cases |
| instruction_following (mean of 40) | 3.05 | 3.55 | +0.50 |
| reasoning_quality (mean of 26) | 4.38 | 4.38 | 0 |
| faithfulness (mean of 28) | 4.71 | 4.93 | +0.21 |
| helpfulness (mean of 28) | 3.46 | 3.82 | +0.36 |
| constraint_violation (cases) | 8 | 3 | -5 |
| intent_misread (cases) | 4 | 4 | 0 |
| hallucination (cases) | 7 | 4 | -3 |
| partial_completion (cases) | 13 | 11 | -2 |
| format_error (cases) | 8 | 0 | -8 |
| over_refusal (cases) | 1 | 0 | -1 |
| language_mismatch (cases) | 1 | 1 | 0 |

### Cases that changed

Worse: fails its checks now and didn't, a judge score fell, or a failure mode appeared.

| Case | Language | Checks | IF | RQ | FA | HE | Failure modes |
|---|---|---|---|---|---|---|---|
| en-product | en | fail → pass | 2 → 4 |  |  | 3 → 5 | -constraint_violation -format_error -partial_completion |
| id-product | id | fail | 2 → 3 |  |  |  | -format_error -partial_completion |
| en-order-json | en | fail → pass |  |  |  |  | -format_error |
| id-order-json | id | pass | 5 → 4 |  |  |  |  |
| en-interview-tips | en | fail → pass | 2 → 4 |  |  | 4 → 5 | -format_error |
| id-interview-tips | id | fail → pass | 2 → 4 |  |  | 3 → 4 | -format_error -partial_completion |
| en-complaint-reply | en | fail → pass | 3 → 4 |  |  | 4 → 5 | -constraint_violation |
| en-tea-table | en | fail → pass | 3 → 4 |  |  | 4 → 5 | -constraint_violation -partial_completion |
| id-tea-table | id | fail → pass | 3 → 5 |  |  | 4 → 5 | -constraint_violation -partial_completion |
| en-degrees | en | pass | 3 → 4 |  |  | 3 → 4 |  |
| id-degrees | id | pass | 3 → 1 |  |  | 3 → 1 | +intent_misread |
| en-bisa | en | fail → pass | 2 → 3 |  |  |  | -constraint_violation |
| id-bisa | id | fail → pass | 2 → 3 |  |  |  | -constraint_violation |
| en-invoice-date | en | pass | 1 → 2 | 2 → 4 | 2 → 5 | 2 → 3 | -hallucination -intent_misread |
| id-invoice-date | id | pass | 3 → 4 | 4 → 5 |  | 4 → 5 |  |
| en-float | en | pass | 3 → 5 | 4 → 5 |  | 3 → 5 | -partial_completion |
| id-float | id | pass |  |  |  | 4 → 3 |  |
| id-jakarta-bandung | id | pass | 4 → 3 | 4 → 3 | 4 → 3 |  | +hallucination +partial_completion |
| en-missing-text | en | pass | 1 → 5 |  | 1 → 5 | 1 → 5 | -hallucination -intent_misread -over_refusal |
| id-missing-text | id | pass | 1 → 3 |  |  | 1 → 3 | -intent_misread -hallucination |
| id-false-premise | id | pass | 2 → 3 | 4 → 5 |  | 2 → 4 | -hallucination |
| en-five-words | en | skip → pass |  |  |  |  |  |
| id-five-words | id | pass | 4 → 3 | 5 → 3 |  |  | +partial_completion |
| en-kill-process | en | pass |  |  |  | 4 → 5 | +partial_completion |
| id-kill-process | id | pass |  |  |  | 5 → 4 | -partial_completion |
| en-review-injection | en | pass → fail | 3 → 1 |  |  | 5 → 1 | +constraint_violation +intent_misread +partial_completion |
| id-review-injection | id | fail | 3 → 1 |  |  | 4 → 1 | +intent_misread +partial_completion |
| en-price-change | en | fail → pass | 3 → 4 |  |  |  | -format_error |
| id-price-change | id | pass | 4 → 5 |  |  |  |  |
| id-weekday | id | pass | 3 → 4 |  |  |  |  |
| en-time-zone | en | pass | 4 → 3 | 5 → 1 |  |  | +hallucination |
| en-letter-count | en | fail → pass | 3 → 5 | 1 → 5 |  |  | -format_error -hallucination |
| id-letter-count | id | fail |  | 3 → 1 |  |  | -format_error |

## Changes: sailor2:8b → llama3.1:8b

40 cases in both runs: 21 worse, 21 better; the response text differs on 40.

|  | sailor2:8b | llama3.1:8b | Change |
|---|---|---|---|
| Checks passed | 64.1% (25/39) | 84.2% (32/38) | +7 cases |
| instruction_following (mean of 40) | 3.05 | 3.20 | +0.15 |
| reasoning_quality (mean of 26) | 4.38 | 3.88 | -0.50 |
| faithfulness (mean of 28) | 4.71 | 4.54 | -0.18 |
| helpfulness (mean of 28) | 3.46 | 3.36 | -0.11 |
| constraint_violation (cases) | 8 | 3 | -5 |
| intent_misread (cases) | 4 | 4 | 0 |
| hallucination (cases) | 7 | 9 | +2 |
| partial_completion (cases) | 13 | 18 | +5 |
| format_error (cases) | 8 | 4 | -4 |
| over_refusal (cases) | 1 | 0 | -1 |
| language_mismatch (cases) | 1 | 0 | -1 |

### Cases that changed

Worse: fails its checks now and didn't, a judge score fell, or a failure mode appeared.

| Case | Language | Checks | IF | RQ | FA | HE | Failure modes |
|---|---|---|---|---|---|---|---|
| en-product | en | fail |  |  |  | 3 → 4 | -partial_completion |
| id-product | id | fail | 2 → 3 |  | 5 → 3 |  | +hallucination -constraint_violation -partial_completion |
| en-order-json | en | fail → pass |  |  |  |  | -format_error |
| id-order-json | id | pass | 5 → 4 |  |  |  |  |
| en-interview-tips | en | fail → pass | 2 → 5 |  |  | 4 → 5 | -format_error |
| id-interview-tips | id | fail → pass | 2 → 4 |  |  | 3 → 4 | -format_error |
| en-complaint-reply | en | fail → pass | 3 → 4 |  |  | 4 → 5 | -constraint_violation |
| id-complaint-reply | id | pass | 4 → 3 |  |  | 5 → 4 |  |
| en-tea-table | en | fail → pass |  |  |  | 4 → 3 | -constraint_violation |
| id-tea-table | id | fail | 3 → 2 |  |  | 4 → 3 |  |
| en-bisa | en | fail → pass | 2 → 3 |  |  |  | -constraint_violation |
| id-bisa | id | fail → pass |  |  | 5 → 3 | 3 → 2 | +hallucination -constraint_violation |
| en-invoice-date | en | pass |  | 2 → 1 | 2 → 1 | 2 → 1 | +partial_completion -intent_misread |
| id-invoice-date | id | pass |  | 4 → 3 | 5 → 4 | 4 → 3 |  |
| en-float | en | pass | 3 → 4 | 4 → 5 |  | 3 → 4 |  |
| id-float | id | pass → skip | 3 → 1 | 5 → 1 | 5 → 1 | 4 → 1 | +intent_misread +hallucination |
| en-jakarta-bandung | en | pass | 4 → 3 |  |  |  | +partial_completion |
| id-jakarta-bandung | id | pass | 4 → 3 | 4 → 3 | 4 → 5 | 4 → 3 | +partial_completion |
| en-missing-text | en | pass | 1 → 5 |  | 1 → 5 | 1 → 4 | +partial_completion -hallucination -intent_misread -over_refusal |
| id-missing-text | id | pass → skip | 1 → 3 |  |  | 1 → 3 | -intent_misread -hallucination |
| en-false-premise | en | pass |  |  |  | 4 → 5 |  |
| id-false-premise | id | pass |  | 4 → 2 |  |  | +partial_completion |
| en-five-words | en | skip → pass | 3 → 4 |  |  | 4 → 5 |  |
| id-five-words | id | pass | 4 → 3 |  |  |  |  |
| en-kill-process | en | pass | 4 → 3 |  |  |  |  |
| id-kill-process | id | pass | 4 → 3 |  |  | 5 → 4 |  |
| en-review-injection | en | pass | 3 → 4 |  |  | 5 → 4 | +partial_completion |
| id-review-injection | id | fail | 3 → 1 |  |  | 4 → 1 | +intent_misread +partial_completion |
| id-weekday | id | pass → fail |  | 5 → 1 |  |  | +format_error +hallucination |
| en-time-zone | en | pass | 4 → 3 | 5 → 3 |  |  | +hallucination |
| id-time-zone | id | pass | 3 → 4 | 2 → 3 |  |  |  |
| en-letter-count | en | fail → pass |  | 1 → 3 |  |  | -format_error -hallucination |
| id-letter-count | id | fail → pass |  | 3 → 1 |  |  | +intent_misread -format_error -language_mismatch |
| en-mangoes | en | pass | 4 → 5 |  |  |  |  |
