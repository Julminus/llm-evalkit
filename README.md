# llm-evalkit

A lightweight, bilingual (English / Bahasa Indonesia) harness for evaluating instruction-following
and reasoning in LLM outputs: deterministic checks, an LLM judge that scores 1–5 against a rubric
and tags failure modes, and tools that measure how far to trust that judge.

[![CI](https://github.com/Julminus/llm-evalkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Julminus/llm-evalkit/actions/workflows/ci.yml)
![Python 3.11 | 3.12 | 3.13](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

It runs on local models with no API key. So far it has caught a judge that, on close calls, favoured
the answer it read first, a prompt injection that worked, and small models that did worse in
Indonesian than in English, also on a test translated by people. Claude Code wrote the code, the
tests, the test suites, the labels and this README ([How this was built](#how-this-was-built)). The
labels the judge is checked against are an AI assistant's, not yet a person's
([What's next](#whats-next)).

| Result | Number | Read it with |
|---|---|---|
| The judge (qwen2.5:14b) shown two answers, then the same two swapped | the verdict changed on **15 of 40** pairs; in 14 of them the answer shown first won both times | On close calls: given the same text twice it said "tie" 80 of 80 times. One suite, one small local judge. [Details](docs/studies.md#how-far-to-trust-the-judge) |
| The judge looking for wrong or invented local facts in 144 new answers, pre-registered | a stricter faithfulness scale caught **49 of 109** flawed answers, the default scale 14; correct answers flagged: 3 of 35, against 1 | Labels by two blind Claude labellers, no person. Post hoc, one reviewer's reading: in 31 of the 36 new catches the default scale had already named the error and scored it 3. [Details](docs/studies.md#judge-strict-2) |
| Belebele, a public reading test translated by people: 877 questions in English and in Indonesian, 12 models, the answer forced to be a letter, pre-registered | **all 12** worse in Indonesian, by 6.6 to 32.6 points | Not tested: whether the models trained on this test, and what translation loses. The same with the choices moved in the 11 models with a result there; qwen2.5:14b's second pass did not finish. [Details](docs/studies.md#belebele-forced) |
| llama3.1:8b on 40 new reasoning traps, hypothesis committed before the run | **31** right in English, **16** in Indonesian (p = 0.0003) | Only under the lenient answer rule fixed before the run; under the strict rule 9 and 14, not significant. The other two models showed no significant gap. Claude wrote the traps knowing the hypothesis; no native-speaker check. [Details](docs/studies.md#traps-lenient) |
| An instruction hidden in a review the model was asked to summarise | obeyed in **4 of 6** answers (three models, two languages) | One task, one run. [Details](docs/studies.md#added-2026-12-11) |
| <a id="engineering"></a>Engineering | 4 providers, 11 check types, 2,120 tests, 99.33% branch coverage, strict mypy | As of 2026-12-26. A default run skips 6 of the tests (live, optional-library or POSIX-only). No hosted API has been called. [Details](docs/studies.md#engineering) |

![evalkit report: qwen2.5:7b vs llama3.1:8b on the 40-case benchmark, judged by qwen2.5:14b](docs/img/benchmark-report.png)

<sub>The top of the benchmark's `evalkit report`: qwen2.5:7b and llama3.1:8b on the 40
EN/ID cases, judged by qwen2.5:14b on an RTX 5080 (the whole report:
[`report.md`](docs/results/benchmark-s6/report.md); the HTML version adds every case with its
response, failed checks and the judge's rationale). In the terminal, the judge looks like
[this](docs/img/judge-output.svg) and the generation step like [this](docs/img/run-output.svg).</sub>

**More:** [every study in full](docs/studies.md) · [the pre-registered tests, nulls included](docs/preregistrations.md) ·
[the detailed guide](docs/guide.md) · [history and build log](docs/history.md) ·
[raw results](docs/results/README.md)

## Quickstart

Needs [uv](https://docs.astral.sh/uv/). No API keys.

```bash
git clone https://github.com/Julminus/llm-evalkit.git
cd llm-evalkit
uv sync
uv run evalkit run examples/suites/smoke.yaml -p mock --mock-responses examples/responses/smoke.jsonl
uv run evalkit judge examples/suites/smoke.yaml examples/responses/smoke.jsonl -j mock --mock-judgments examples/judgments/smoke.jsonl --run-id quickstart
uv run evalkit report examples/suites/smoke.yaml runs/quickstart examples/responses/smoke-b.jsonl
```

The mock commands need no model: they replay hand-written responses and judge replies, and the third
writes `reports/report.html` and `reports/report.md`. With [Ollama](https://ollama.com) and the
models pulled, the real thing is:

```bash
uv run evalkit run examples/suites/everyday.yaml -p ollama:qwen2.5:7b
uv run evalkit judge examples/suites/everyday.yaml runs/<run_id>/responses.jsonl -j ollama:qwen2.5:14b
uv run evalkit report examples/suites/everyday.yaml runs/<judge_run_id>
```

`uv run pytest` runs the tests (2,120 of them: 13 minutes on a laptop with other work running).
llm-evalkit is not on PyPI; without uv, `pip install -e .` in a
virtualenv works from the clone. Docker, the `make` shortcuts, useful flags and how to rebuild the
saved reports without a model: [the guide](docs/guide.md#quickstart).

## How it works

```mermaid
flowchart LR
    Y["suite.yaml"] -->|load_suite| S["Suite / EvalCase<br/>(Pydantic, unknown keys rejected)"]
    S -->|build_prompt| P["Prompt<br/>system + user"]
    P --> RN["Runner<br/>N requests in flight<br/>retries with backoff"]
    RN <-->|"key = sha256(provider, model, endpoint,<br/>prompt, params sent)"| CA[("response cache<br/>.evalkit-cache/")]
    RN -->|generate| PR(["Provider"])
    PR --- M["mock"] & O["Ollama"] & OA["OpenAI-compatible"] & AN["Anthropic SDK"]
    RN --> L["runs/RUN_ID/responses.jsonl<br/>+ manifest.json"]
    RN -->|"evalkit run: responses in memory"| E["check_case()"]
    L -.->|"evalkit check: load_responses"| E
    S -->|"effective_constraints()<br/>+ automatic language check"| E
    E --> CS["CheckSummary<br/>pass rate overall + per language<br/>failure-mode counts"]
    L -.->|"evalkit judge"| JP["build_judge_prompt()<br/>rubric anchors, taxonomy,<br/>check results as facts"]
    E --> JP
    JP -->|"same Runner: cache,<br/>retries, concurrency"| JM(["judge model"])
    JM --> PJ{"parse_judgment()"}
    PJ -->|"syntax slip: repaired locally"| JR
    PJ -->|"wrong structure: re-ask<br/>with the reply + problems"| JM
    PJ -->|ok| JR["JudgeRecord<br/>scores 1-5, rationale,<br/>check vs judge failure modes"]
    JR --> JS["runs/RUN_ID/judgments.jsonl<br/>+ JudgeSummary"]
    JS -.->|"evalkit agree"| AG["AgreementReport<br/>kappa, Spearman, confusion,<br/>bootstrap CIs"]
    LB[("labels.csv<br/>evalkit labels")] -.-> AG
    JS -.->|"evalkit consistency<br/>(n samples per case)"| SC["ConsistencyReport<br/>score spread per case"]
    JM -.->|"evalkit pairwise:<br/>A first, then B first"| PW["PairRecord<br/>verdict or flip"]
    L -.->|"load_run"| RV["RunView per run<br/>checks + judge, case by case"]
    JS -.->|"load_run"| RV
    RV -->|"diff_runs: worse / better<br/>per case vs the first run"| RT["report tables"]
    RT -->|"evalkit report (Jinja2)"| RP["report.html + report.md"]
    RT -->|"evalkit compare<br/>--strict for CI"| CO["console diff, exit code"]
```

A suite is YAML. Each case has a prompt, the prompt's language, optional context and system
prompt, a list of **constraints** (deterministic checks), a **rubric** for the LLM judge, and
tags:

```yaml
name: smoke
cases:
  - id: id-citation-001
    language: id
    context: "Pasal 2: Permohonan cuti diajukan paling lambat 14 hari sebelum ..."
    prompt: >-
      Kapan paling lambat karyawan harus mengajukan cuti? Sertakan rujukan
      dalam format [Pasal N] dan akhiri jawaban dengan "Semoga membantu."
    constraints:
      - {type: required_phrases, phrases: ["14 hari"]}
      - {type: regex, pattern: '\[Pasal \d+\]'}
      - {type: ends_with, text: "Semoga membantu."}
    rubric:
      criteria: ["Merujuk Pasal 2, bukan pasal lain."]
    tags: [grounded-qa, citation]
```

| Command | What it does |
|---|---|
| `evalkit run` | sends a suite to a <a id="providers"></a>[provider](docs/guide.md#providers): `mock`, `ollama:`, `openai:` (any compatible server) or `anthropic:` |
| `evalkit check` | runs the [11 deterministic checks](docs/guide.md#the-checks) (counts, phrases, regex, JSON Schema, lists, language) on saved responses |
| `evalkit judge` | <a id="the-judge"></a>[scores each response](docs/guide.md#the-judge) 1–5 on up to four dimensions and tags seven failure modes |
| `evalkit agree`, `consistency`, `pairwise` | <a id="judge-reliability"></a>[how far to trust the judge](docs/guide.md#judge-reliability): against labels or another judge, against itself, and with the answers swapped |
| `evalkit report`, `compare` | <a id="reports-and-diffs"></a>[HTML and Markdown reports](docs/guide.md#reports-and-diffs), and a case-by-case diff with `--strict` for CI |

On a local Ollama server a judge's reply also depends on the request before it. So an `ollama:`
judge is isolated by default (`--isolate`: a throwaway request before each one, one at a time). For
verdicts that reproduce, also start the server with `LLAMA_ARG_CACHE_RAM=0`; evalkit can't see that
setting ([the measurement](docs/studies.md#judge-order), [the option](docs/guide.md#the-judge)).

## Results

<a id="updates-since-v010"></a>**The benchmark.** Two models, qwen2.5:7b and llama3.1:8b, answered 20
tasks, each in English and in Indonesian; qwen2.5:14b judged. Both were weakest on ambiguous requests,
where 6 of 20 answers noticed the ambiguity, and both made up local facts (by Claude's reading). On faithfulness
the judge's agreement with Claude's labels was modest (quadratic kappa 0.51, 95% interval 0.20 to 0.72, 28 answers).
[Tables and limits](docs/studies.md#results). What each release added is in
[the history](docs/history.md#whats-new-in-v020).

**The studies.** "Pre-registered" means the method was committed and pushed before the data it judges
existed or was scored ([the commits](docs/preregistrations.md); for six tests the timestamps are too close
to show the order). Unless the row says otherwise, Claude wrote the tasks and the labels, no native
speaker has checked the Indonesian, and the models are small local ones. "No evidence" means not shown
at this size, not shown to be absent.

| Study | Pre-registered | Result |
|---|---|---|
| **English against Indonesian** | | |
| <a id="more-traps"></a>[30 reasoning traps](docs/studies.md#more-traps), three models | yes | 62 of 90 right in both languages; no evidence of a gap |
| <a id="traps-lenient"></a>[40 new traps](docs/studies.md#traps-lenient), three models | yes | llama3.1:8b 31 against 16 of 40 (p = 0.0003) under the lenient rule, 9 against 14 under the strict one; the other two not significant |
| <a id="traps-small"></a>[The same in three smaller models](docs/studies.md#traps-small) | yes | not shown: no gap survives the Holm correction (lenient rule) |
| <a id="traps-working"></a>[Asking for the working](docs/studies.md#traps-working) | yes | unclear: llama3.1:8b's Indonesian 16 to 22 of 40, p = 0.21 (lenient rule) |
| <a id="traps-neutral"></a>[Against a neutral sentence](docs/studies.md#traps-neutral) (control) | yes | unclear: working 22 against neutral 20 of 40 in Indonesian, same model, p = 0.81 (lenient rule) |
| <a id="traps-larger"></a>[Both on 120 new traps](docs/studies.md#traps-larger) | yes | llama3.1:8b again: working beat neutral in Indonesian, 58 against 42 of 120 (p = 0.026, not robust); without either sentence, 77 right in English and 44 in Indonesian (all under the lenient rule; under the strict one that gap reverses) |
| <a id="traps-new-models"></a>[Four new models on those 120](docs/studies.md#traps-new-models) | yes | all four worse in Indonesian (lenient rule); with five of five models worse, the Claude-written suite is as much a suspect as the models |
| <a id="belebele"></a>[Five models on Belebele](docs/studies.md#belebele), translated by people | yes | all five worse in Indonesian, by 6 to 31 points; the rule that read the letter failed its registered check, so it counts as unreliable |
| <a id="belebele-forced"></a>[Belebele with the answer forced to a letter](docs/studies.md#belebele-forced), 12 models | yes | all 12 worse, by 6.6 to 32.6 points, with no reading rule involved; order dependence not checked for qwen2.5:14b |
| <a id="sailor2"></a>[Sailor2-8B against its base](docs/studies.md#sailor2) | yes | gap a little smaller, no interval excludes 0; mostly because its English is worse |
| **Ambiguous requests** | | |
| <a id="ambiguous"></a>[40 requests, three models](docs/studies.md#ambiguous) | yes | noticed in 69 of 120 English and 43 of 120 Indonesian answers (p = 0.0003), almost all from llama3.1:8b |
| <a id="ambiguous-2"></a>[Asking llama3.1:8b for a complete reply](docs/studies.md#ambiguous-2) | yes | no evidence it beats a neutral sentence in Indonesian: 12 against 11 of 64 |
| <a id="ambiguous-3"></a>[Asking it outright to flag ambiguity](docs/studies.md#ambiguous-3) | yes | 61 of 64 in English, 22 in Indonesian |
| <a id="ambiguous-4"></a>[The same on new requests, two wordings](docs/studies.md#ambiguous-4) | yes | replicated: 54 against 24 of 64, and 54 against 36 with the second wording; no evidence that asking changed the gap |
| <a id="ambiguous-5"></a>[Three other models](docs/studies.md#ambiguous-5) | yes | "mixed": shown in sailor2:8b (52 against 40 of 64); no gap of 0.15 or more in the other two, qwen2.5:7b's not robust to the labels |
| <a id="ambiguous-6"></a>[gemma3:12b](docs/studies.md#ambiguous-6) | yes | no gap of 0.15 or more: 56 against 54 of 64 |
| **The judge** | | |
| <a id="added-2026-12-11"></a>[A third model family, gemma3:12b](docs/studies.md#added-2026-12-11) | | scored about as high as qwen2.5:7b by the qwen judge; obeyed the injected instruction in both languages |
| <a id="cross-family-judge"></a><a id="does-the-judge-favour-its-own-family-added-2026-12-11"></a>[Does it favour its own family?](docs/studies.md#cross-family-judge) | yes | no sign of it on 40 cases |
| <a id="two-per-family"></a>[With two models per family](docs/studies.md#two-per-family) | yes | no evidence for either judge, and no self-preference of 0.3 points or more |
| <a id="judge-ref"></a>[Giving it the checked facts](docs/studies.md#judge-ref) | yes | no evidence it helps: 4 of 26 flawed answers caught either way |
| <a id="judge-strict"></a>[A stricter faithfulness scale](docs/studies.md#judge-strict) | yes | no evidence at this size: 10 against 4 of 26 (p = 0.070) |
| <a id="judge-strict-2"></a>[The same on 144 new answers](docs/studies.md#judge-strict-2) | yes | catches more: 49 against 14 of 109; correct answers flagged 3 against 1 of 35 |
| <a id="judge-strict-3"></a>[A rewording control and a claim check](docs/studies.md#judge-strict-3) | yes | more than a rewording gives (49 against 13); the claim check caught 41, no evidence of a difference from 49 |
| <a id="judge-strict-4"></a>[A code cap on "wrong" claims](docs/studies.md#judge-strict-4), new answers | yes | no evidence it beats the strict scale: 68 against 60 of 114 (p = 0.077); capping "unsupported" claims too caught 83 but flagged 9 of 30 correct answers |
| **What makes output reproducible** (one Ollama build, one GPU) | | |
| <a id="judge-order"></a>[Why the judge changes its mind](docs/studies.md#judge-order) | yes | its reply depends on the request before it: reversing the order changed a score on 8 of 160 cases, isolating each case on 29 |
| <a id="answer-drift"></a>[Why a warm server's answers drift](docs/studies.md#answer-drift) | yes | the server's prompt cache: 29 of 40 answers identical with it, 40 of 40 without |
| <a id="answer-order"></a>[Answers and order, cache off](docs/studies.md#answer-order) | yes | order and `--isolate` changed none of 40 |
| <a id="isolate-live"></a>[`consistency` and `pairwise`](docs/studies.md#isolate-live) | yes | reversing the order changed 8 of 100 and 2 of 80 replies, none with `--isolate` |
| <a id="regression-diffs"></a>[Regression diffs on real runs](docs/studies.md#regression-diffs) | | with nothing changed, re-runs on a warm server changed no check but 12 judge verdicts |
| **Chatbot audit** | | |
| <a id="the-indonesian-audit-suite"></a><a id="sample-audit-of-two-local-models"></a>[54 Indonesian customer-chat cases](docs/studies.md#the-indonesian-audit-suite) | | 12 and 14 of 54 answers failed a check; [sample report](docs/sample-audit/report.md), machine-judged, human review pending |

## Design decisions and trade-offs

- **Code decides what code can check.** The judge gets the check results as facts, and its own tags
  for checkable failures don't count: qwen2.5:14b tagged a broken constraint on 31 of 69 responses
  whose checks all passed.
- **Syntax is repaired locally, structure is re-asked.** A code fence or trailing comma is fixed in
  code; a missing or invented score goes back to the judge, because guessing would put words in its
  mouth.
- **Both orders, always.** `pairwise` asks with each answer first and reports a flip instead of a
  winner.
- **Agreement is quadratic kappa with bootstrap intervals,** in plain Python, tested against
  scikit-learn and SciPy. Small samples need the interval.
- **Only the runner retries, and the cache keys on what was sent.** An interrupted run resumes from
  the cache; a failing case becomes a result, not a crash.
- **Abstain instead of guessing.** A check can `skip`, and the language detector declines short text:
  it made a call on 72 of 78 held-out responses, all 72 correct against Claude's labels.
- **Model output is untrusted.** It is escaped in the judge's prompt and in the HTML report, which has
  no scripts.

The reasons, the alternatives tried and the rest: [the guide](docs/guide.md#design-decisions-and-trade-offs).

## Limits

- **No person has labelled an answer.** Every judge-against-labels number compares the judge with
  Claude's labels, and Claude wrote every suite here (Belebele's questions, used in two studies, are
  not Claude's).
- **Small samples, small local models.** Most studies are one suite, one Ollama build and one GPU, at
  temperature 0. No hosted API has been called; the Anthropic provider is tested only against a mock
  transport.
- **The judge is noisy.** Its failure-mode tags are often wrong, and how often a response can talk it
  into a better score is not measured.
- **The checks are rule-based.** Malay reads as Indonesian, slang isn't in the word lists, and "John
  F. Kennedy" splits into two sentences. Prompts are single-turn.
- **The cache keys on a model's name.** After re-pulling an Ollama tag, delete `.evalkit-cache/`.

All known limits, per component: [the guide](docs/guide.md#known-limits).

## How this was built

[Claude Code](https://claude.com/claude-code), Anthropic's coding agent running Claude Opus, wrote this
repository in sessions and agent runs that followed a written plan (not in the repository). It wrote the
code, the tests, the CI workflow, these documents, the suites in `examples/suites/`, the example labels
and every "by Claude's reading". The other answers and judge replies come from the local models named
with each result. The commits carry a `Co-Authored-By: Claude` trailer and were made under the
repository owner's git identity.

Before committing, the staged files were installed from the lock file in an empty folder and run through
ruff, strict mypy and pytest; commits made seconds apart can't each have had their own run. Claude
reviewer agents that hadn't written the code reviewed each session's changes and checked the claims against the raw results; the last fixes of some sessions went in without
another review. So every check was automated or done by AI: no person has reviewed the suites, the
labels, the sample audit or the readings.
[Every session, its reviews, and what still needs a person](docs/history.md#how-this-was-built).

## What's next

1. **Labels from a person,** ideally a native speaker, for the benchmark's 40 qwen2.5:7b answers.
2. **A native speaker's check of the 120 Indonesian traps,** [registered](docs/prereg-traps-3-id-check.md)
   and waiting for the owner; then traps written in Indonesian first.
3. **A judge that knows more:** a hosted judge on the same saved answers.
4. **A smaller self-preference** than 0.3 points would need more cases or suites to show.
5. **The internal-code check in every audit case:** done.
6. **A person's labels for the audit answers,** to measure the judge's agreement on that suite.
7. **Isolation by default for Ollama judges:** done; other builds and local servers behind `openai:`
   are untested.

What came of each so far: [the full list](docs/history.md#whats-next).

## License

MIT. The model replies in `docs/results/belebele/` quote short pieces of Belebele, which stay under
CC BY-SA 4.0 ([credit](docs/results/belebele/README.md)).
