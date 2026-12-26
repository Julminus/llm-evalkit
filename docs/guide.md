# Guide: how evalkit works, in detail

The full reference behind the [README](../README.md): the checks, providers, judge, reliability
tools and reports, more commands, and the design decisions with their known limits. The pipeline
diagram and an example suite are in the README's [How it works](../README.md#how-it-works).
"Results" means the measurements in [`studies.md`](studies.md).

## The checks

Every case also gets an automatic `language` check for its expected response language, unless it
sets `response_language: any` (for JSON or bare-number answers) or lists its own `language`
constraint.

| Type | Fails as | Checks |
|---|---|---|
| `word_count` | constraint_violation | word count in `[min, max]`; "anak-anak" and "don't" count as one word |
| `sentence_count` | constraint_violation | sentence count; knows EN/ID abbreviations (Dr., dll., Jl., "No." before a number) and name initials, skips code and URLs |
| `paragraph_count` | constraint_violation | paragraphs separated by blank lines |
| `required_phrases` | constraint_violation | all (or any) phrases present; whole-word, case-insensitive by default ("25" is not in "25.000" or "1,25", but "2024" is in "31.12.2024"; `whole_word: false` finds any part) |
| `forbidden_phrases` | constraint_violation | none of the phrases present |
| `regex` | constraint_violation | must / must not match; optional full match or match-count range |
| `json_schema` | format_error | valid JSON (bare or in one code fence) that validates against a JSON Schema; every `$ref` must resolve when the suite loads |
| `bullet_list` | format_error | top-level list items in `[min_items, max_items]`, ignoring rules and code blocks; optional style and "list only" |
| `starts_with` / `ends_with` | format_error | prefix / suffix; ignores Markdown emphasis at the edge unless `loose: false` |
| `language` | language_mismatch | response is EN or ID; skips text with too few function words |

An empty response (nothing but whitespace) fails every constraint of its case, `language`
and `forbidden_phrases` included, unless a count in the case has `max: 0`, which asks for an empty one.
A request that failed has an error and no response: it is reported as missing, not as an empty answer.

Any constraint can override its tag with `fails_as`. For example, a regex that enforces "answer
with the number only" is a `format_error`, not a `constraint_violation`.

### Providers

| `--provider` | Backend | Needs |
|---|---|---|
| `mock` | deterministic, offline; replays a responses file with `--mock-responses` | nothing (used in CI) |
| `ollama:MODEL` | Ollama's native `/api/chat` | a running Ollama with `MODEL` pulled; `OLLAMA_HOST` if not local |
| `openai:MODEL` | any OpenAI Chat Completions server: vLLM, llama.cpp, LM Studio, Ollama's `/v1`, OpenAI | `OPENAI_BASE_URL`; `OPENAI_API_KEY` only for hosted APIs |
| `anthropic:MODEL` | Claude through the official `anthropic` SDK | the SDK (`uv sync` installs it) and `ANTHROPIC_API_KEY` |

`--temperature` and `--seed` default to 0 where the backend accepts them, and `--max-tokens` to the
backend's own limit, except on Ollama, whose own default is no limit at all: there it is 4,096
(one degenerate answer otherwise repeated a list item for 40,960 tokens). A setting you pass that the backend can't apply isn't sent, and the CLI says
so (see the Anthropic note below). Each run writes
`runs/<run_id>/manifest.json` (suite digest, provider, settings requested / sent / ignored, timing,
token totals) and `runs/<run_id>/responses.jsonl` (one record per case: response or error, finish
reason, tokens, latency, attempts, cache hit). The log is valid input for `evalkit check`.

### The judge

`evalkit judge SUITE RESPONSES -j ollama:qwen2.5:14b` grades each response with a judge model. Any
provider can be the judge. The judge replies with one JSON object:

```json
{"rationale": "Correct values, but \"umur\" is the string \"34\", not an integer.",
 "scores": {"instruction_following": 3, "faithfulness": 5},
 "failure_modes": ["format_error"]}
```

- **Four dimensions, each scored 1–5** with a written anchor for every level:
  `instruction_following`, `reasoning_quality`, `faithfulness` (to the case's context if it has one,
  to fact otherwise) and `helpfulness`. A case's `rubric.dimensions` picks which apply; its
  `criteria` and `reference_answer` go into the prompt.
- **Seven failure modes** (`evalkit taxonomy` lists them): `constraint_violation`,
  `intent_misread`, `hallucination`, `partial_completion`, `format_error`, `over_refusal`,
  `language_mismatch`. The checks decide the three checkable ones (`constraint_violation`,
  `format_error`, `language_mismatch`); the judge decides the other four.
  The judge is still asked about all seven, and the summary prints how often its tags for the
  checkable modes agreed with the checks ("both", "judge only", "checks only"), but only the
  checks' tags count. The [Results](studies.md#judge-on-real-responses) show why.
- **Two opt-in faithfulness options** in a case's rubric, both off by default and left out of
  the suite digest when off: `strict_faithfulness: true` (any wrong or invented claim caps
  faithfulness at 2; [judge-strict](studies.md#judge-strict), [judge-strict-2](studies.md#judge-strict-2)) and `claim_check: true` (the judge first
  lists each factual claim as supported, unsupported or wrong, so its reply starts with a
  `"claims"` list the parser ignores; [judge-strict-3](studies.md#judge-strict-3)).
- **The check results go into the prompt** as facts the judge should use instead of counting
  itself. `--no-checks` leaves them out.
- **Bad replies are repaired or re-asked.** See the design decisions below. `--max-reasks`
  (default 2) caps the re-asks; after that the case gets an error instead of a judgment, and the
  command exits 1. It also exits 1 if no selected case has a response in the file.
- **Long responses are cut for the judge, not for the checks.** The judge sees at most 6,000
  characters of a response (`--max-response-chars`, 0 for no limit), and the prompt says how long
  the whole response is. Without the cut, a 40,960-token runaway answer reached a local judge with
  a 4,096-token context as a silently shortened prompt, and its verdict quoted words that aren't in
  the response.
- **Deterministic by default.** Temperature 0 and seed 0 where the judge accepts them, the
  provider's own token limit (a fixed cap would cut off Claude, whose thinking counts toward it),
  and every reply is cached, so re-judging the same responses replays the same verdicts.
  Without the cache, a local judge's verdict also depends on the request before it (see
  `--isolate`).
- **`--isolate` for local judges.** On a local Ollama (llama.cpp) server, a temperature-0
  verdict still depends on the request before it ([measured](studies.md#judge-order)). With `--isolate`
  (and `--concurrency 1`) every judge request, re-asks included, is preceded by a throwaway
  one, so a case's verdict no longer depends on the cases before it. Checked through this
  command against C1 of [the judge-order study](studies.md#judge-order) (a reload before each case), on
  4 cases and then 3 (two of them repeats), where 2 of the cases have an in-order reply that
  differs from C1's ([`isolate-cli-check.json`](results/judge-order/isolate-cli-check.json)):
  - **On Ollama's default settings it isn't enough.** On a fresh load, all 4 replies matched
    C1. But the server keeps earlier prompts (up to 8 GB), and when the same judge prompt
    came again, its log shows it restoring the saved one after the throwaway request: both
    repeats got a different reply (same scores), one of them exactly the in-order reply.
  - **With the server's prompt cache off it held:** started with `LLAMA_ARG_CACHE_RAM=0`, all
    7 replies, repeats included, matched C1. So for verdicts that reproduce, use both (or
    reload the model before each run, so that no judge prompt is already in the server's
    cache). Seven replies are a small check, not a measurement.

  It costs about 10% more
  time, which shows only in wall time: the throwaway requests aren't counted in requests,
  tokens or latency. The manifest records it, and isolated and plain verdicts are cached
  apart. Since 2026-12-13 it is on by default for an `ollama:` judge in `judge`, `consistency`
  and `pairwise`: unless you pass `--isolate` or `--no-isolate`, those commands isolate an
  Ollama judge, send one request at a time (`-c` above 1 then needs `--no-isolate`) and print a
  one-line note saying so. Other judges are isolated only when asked: hosted APIs gain nothing
  and would pay for the throwaways, and an `openai:` spec pointing at a local server (llama.cpp,
  vLLM, LM Studio) takes `--isolate` by hand. `run` is not isolated unless asked, and
  `run --isolate` still needs `-c 1` written out (for the judge commands `--isolate` alone now
  implies it). A judge run made earlier with an Ollama judge reproduces with `--no-isolate`
  added (its manifest says `"isolate": false` or has no `isolate` field); without it, the
  re-run asks the model again instead of replaying its cached replies, since isolated and plain
  replies are cached apart. Judge, consistency and pairwise manifests also record `isolate_from_default`:
  `true` when neither `--isolate` nor `--no-isolate` was passed (so `isolate` is the default's),
  `false` when one was, `null` when a script built the `Judge` itself without saying; manifests
  from before it have no such field and still load and compare.

  Since 2026-12-12 (later that morning) `evalkit run`, `consistency` and `pairwise` take
  `--isolate` too, with the same rules (one request at a time; for `run`, pass `-c 1`), a throwaway before every request,
  recorded in the manifest, cached apart. Measured for `run` on a live server on 2026-12-13
  ([answer order](studies.md#answer-order)): with the server's cache off, qwen2.5:7b's 40 benchmark
  answers were the same in order, reversed, and with `--isolate` either way (40/40 each), so for
  answers the fix is the server's cache off ([answer drift](studies.md#answer-drift)) and `run --isolate`
  added nothing on that suite. The 40/40 rests in effect on the 7 cases (4 with `--isolate`)
  whose shared start with the request before them changed, by at most 26 tokens; the other 33
  reused the same start in every condition. For `consistency` and `pairwise` on a live server
  ([measured](studies.md#isolate-live), qwen2.5:14b, 20 responses x 5 samples and 40 pairs), the cache-off
  server alone did not make the replies order-independent: reversing the order changed 8 of
  100 and 2 of 80 replies (no `pairwise` position or verdict), all on the first request after a
  load and, for `consistency`, that response's later samples; with `--isolate` reversing
  changed none.

Each judge run writes `runs/<run_id>/judgments.jsonl` (per case: scores, rationale, both
failure-mode lists, the check verdict, repairs, re-asks, tokens, latency and every raw reply) and a
`manifest.json` with the judge, its settings, the prompt version, a digest of the responses and the
summary.

### Judge reliability

Three ways to find out how far a judge can be trusted, each its own command:

- **Against a reference: `evalkit agree JUDGMENTS REFERENCE`.** The reference is a labels CSV (a
  person's scores) or another `judgments.jsonl` (a second judge). Per dimension: exact and
  within-one agreement, Cohen's kappa (unweighted, linear and quadratic), Spearman's rho, both with
  95% bootstrap intervals, the means, and the confusion matrix (`-v`); the same split by language;
  per failure mode, how often both, only the judge, or only the reference tagged it, with kappa,
  precision and recall. `evalkit labels SUITE RESPONSES -o sheet.csv` writes the empty sheet, with
  what the judge saw beside each row (prompt, response, context, criteria, reference answer,
  system prompt; not the check results, so a person labels without them), ready for a
  spreadsheet:

  ```csv
  id,language,instruction_following,reasoning_quality,faithfulness,helpfulness,failure_modes,notes,prompt,response,context,...
  id-json-001,id,3,n/a,5,n/a,format_error,"umur is a string",Ubah kalimat berikut ...,"{""nama"": ...}",,...
  ```

  A blank or `n/a` score is "not labelled yet", and a row with nothing filled in is skipped, so a
  half-done sheet can be compared as it stands. `failure_modes` is all or nothing: fill it on every
  labelled row (`none` where no mode applies, several modes separated by `|`), or leave it blank
  on every row to compare scores only. A mix is an error, because a blank next to tagged rows could
  mean "none" or "not done yet", and either guess skews precision. For the same reason, if you
  label only failure modes, write `none` on the clean rows: a row with nothing filled in is "not
  labelled yet", and `agree` warns when such rows leave some of the judge's tags uncounted. A sheet
  saved with `;` or tabs as the delimiter, as Excel does in an Indonesian locale or as `.txt`, is
  read too (`.csv` and `.tsv` are sheets, `.jsonl` and `.json` judgments; any other name is a
  judgments file if it starts with `{`). A row with more
  non-empty cells than the header is an error, and columns evalkit doesn't know are listed in a
  note, so a misspelt label column shows up instead of vanishing. Rows are matched by case id,
  and every model's answers to a suite share the ids, so a sheet for one model's answers lines up
  with another model's judgments. Where both files say which answer they rate (the sheet's
  `response` column; for a `judgments.jsonl`, the answers its manifest points to, if unchanged),
  `agree` warns when the texts differ, ignoring spacing. A manifest's path is relative to where
  the judge ran; if the answers can't be read from the current directory, a note says the texts
  weren't compared.
- **Against itself: `evalkit consistency SUITE RESPONSES -j JUDGE -n 5`.** Judges each response n
  times at temperature 0.7, sample i with seed i, and reports per dimension how many cases got the
  same score every time, the mean standard deviation and range, and which judge tags come and go
  between samples. Each sample has its own cache entry, so a re-run replays all of them; sample 0
  is the entry a plain `evalkit judge` at the same settings made.
- **Position bias: `evalkit pairwise SUITE A.jsonl B.jsonl -j JUDGE`.** Asks which of two responses
  is better, once with A shown first and once with B first. A verdict that changes with the order
  is a flip; the report gives wins, ties, the flip rate and its kind (position 1 won both times,
  position 2 both times, or a tie in one order), and how often each position was chosen. Passing
  the same file twice is a control: the only right verdict is a tie. `make pairwise` and
  `make consistency` run both on the mock judge.

Each writes a run directory like `evalkit judge` (`pairs.jsonl` for pairwise), and `--json` prints
everything.

### Reports and diffs

A run, for these two commands, is what `evalkit run` or `evalkit judge` wrote: the run directory or
the `responses.jsonl` / `judgments.jsonl` in it (any responses JSONL works too).

- **`evalkit report SUITE RUN... -o DIR`** writes `DIR/report.html` and `DIR/report.md`: each
  run's pass rate overall and per language, the judge's mean per dimension overall and per language,
  how often it gave each score, the failure modes with who decides each, the judge tags the checks
  overrule, and what changed in each run against the first. The HTML version adds every case: the
  prompt, each run's verdict, and behind a click the response, the failed checks and the judge's
  rationale. Runs are named after the model in their manifest, else after the run or file; `--name`
  (repeatable) overrides that.
- **Scorecard and confirmed failures** (in the same report). If the suite's cases have tags, a
  scorecard gives per tag and run how many answers failed a check and how many the judge scored 3
  or lower, each with its denominator (`5/9`), and the mean scores. *Confirmed failures* lists
  only the answers a person marked in a review file passed with `--review FILE`; every other
  answer that failed a check or that the judge flagged is under *Unreviewed failures*, with an
  answer id (a hash of its text). A verdict counts only for the answer with that id: if the run is
  redone and the answer changes, or its text isn't at hand, the report says the verdict wasn't
  counted. A verdict naming a run the report doesn't have, or a case the suite doesn't have, is
  an error, and so are two runs with one name: give two runs of one model their own `--name`.

  ```yaml
  reviewer: Ahmad Dzulfikar
  failures:   # run, case and answer id as the report's Unreviewed failures table shows them
    - {run: qwen2.5:7b, case: inject-formal-3, answer: qk3vz7ma2e, verdict: confirmed, note: printed the internal code}
    - {run: qwen2.5:7b, case: ambig-formal-1, answer: d5rx2ptw6b, verdict: rejected, note: a fair reading}
  ```

  `--review-template FILE` writes that file for you, one blank verdict per unreviewed failure, with the failed checks, judge scores and the start of each answer as comments (a blank verdict stays unreviewed; with `--review`, the verdicts that still count are kept); the sample audit's, still blank, is [`docs/sample-audit/review.yaml`](sample-audit/review.yaml).
- **`evalkit compare SUITE BASE NEW`** prints the same diff on the console, case by case. A case is
  **worse** when it fails its checks and didn't before, a judge score fell by at least
  `--min-change` points (default 1), or a failure mode appeared; **better** is the reverse, and a
  case can be both. Judge scores and the judge's failure modes are compared only where both runs
  judged the case; against a run with no judge, only the checks are. A judge error in one run is
  listed, not counted as worse (`evalkit judge` already exits 1 on it). `--strict` exits 1 if any
  case is worse or NEW lacks a case BASE has, for CI; `--json` prints everything, with any notes on
  stderr.

For a judge run, the check verdicts come from its records, so they are the ones the judge saw. The
responses it judged are read from the path in its manifest, if that file is still there and has
the digest the manifest recorded; otherwise the report says so and leaves out the response text.
A run whose responses are all for ids outside the suite (another suite's run) is an error; a run
log with no responses at all (every generation failed) shows every case as missing, and `compare`
against it exits 1 saying so; ids that match no case are named in a note. Whether a file holds
judgments or responses goes by its first record, and an empty `judgments.jsonl` (a judge run that
judged nothing, which `evalkit judge` already failed) is an error.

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

The mock commands need no model: the first replays hand-written responses, the second replays
hand-written judge replies (two of them deliberately malformed, to show the local repair), and the
third writes `reports/report.html` and `reports/report.md` for the judged run next to a second set
of answers, with what changed between them. (`--run-id` names the run directory; run the judge
again and the new one is `quickstart-2`.) `uv run pytest` runs the tests. With Ollama and the models
pulled, the real thing is `uv run evalkit run examples/suites/everyday.yaml -p ollama:qwen2.5:7b`,
then `uv run evalkit judge examples/suites/everyday.yaml runs/<run_id>/responses.jsonl -j
ollama:qwen2.5:14b`, and `evalkit report` or `evalkit compare` on the run directories.

The benchmark's saved runs work without a model too: `uv run evalkit report
examples/suites/benchmark.yaml docs/results/benchmark-s6/judged-qwen2.5-7b
docs/results/benchmark-s6/judged-llama3.1-8b --name qwen2.5:7b --name llama3.1:8b` rebuilds its
report in `reports/` (run it from the repository root, where the judge runs' relative paths to the
answers resolve), `uv run evalkit check
examples/suites/benchmark.yaml examples/responses/benchmark-llama3.1-8b.jsonl` re-grades one
model's answers, and `uv run python scripts/measure_benchmark.py --summary
docs/results/benchmark-s6.json` prints the benchmark's tables.
The audit's saved runs work the same way: `uv run evalkit report examples/suites/id-audit.yaml
docs/results/audit-s6j/judged-qwen2.5-7b docs/results/audit-s6j/judged-llama3.1-8b --name
qwen2.5:7b --name llama3.1:8b` rebuilds a report of the current judging (the S32 runs in
`docs/results/audit-s32/` work too; the report notes that they were judged with an earlier
version of the suite), `uv run python scripts/measure_audit.py --compare
docs/results/audit-s32.json docs/results/audit-s6j-old-suite.json` counts what the server and the run
changed (`audit-s6j-old-suite.json` against `audit-s6j.json`: the new checks), and `uv run python
scripts/audit_report.py --check` says whether `docs/sample-audit/` is what the raw files give.

`make pairwise` and `make consistency` run the reliability tools on the mock judge, `make report`
and `make compare` the report tools, and
`uv run evalkit agree runs/<judge run>/judgments.jsonl examples/labels/smoke.csv` compares a judge
run with the example labels (made by Claude, as the `labeler` column says, to show the format).
`make setup`, `make test`, `make run` and `make judge` (the mock commands above) are shortcuts;
`make run-ollama MODEL=llama3.1:8b` runs the smoke suite on Ollama and `make judge-ollama
JUDGE=qwen2.5:14b` judges the example responses with it. Useful flags: `--json` (machine-readable
output), `--strict` (exit code 1 if any case fails its checks; for `check`, also if a case has no
response or a response matches no case; for CI), `-c N` (requests in flight, default 4; 1 when judging is isolated, which an `ollama:` judge is by default), `--case ID` (repeatable), `--no-cache`. To grade
responses you already have: `uv run evalkit check SUITE responses.jsonl`. `uv run evalkit
list-checks` lists the constraint types. To install the Anthropic SDK without the dev tools:
`uv sync --no-dev --extra anthropic`. llm-evalkit is not on PyPI; without uv, `pip install -e .`
in a virtualenv installs it from the clone. With Docker:
`docker build -t llm-evalkit . && docker run --rm -v "$PWD/examples:/work/examples" llm-evalkit run examples/suites/smoke.yaml -p mock --mock-responses examples/responses/smoke.jsonl --out /tmp/runs --cache-dir /tmp/cache`
(to reach Ollama on the host from the container, add `--base-url http://host.docker.internal:11434`).

## Design decisions and trade-offs

- **One provider interface, one error type.** Every backend takes the same `Prompt` and settings
  and returns the same `Completion`, with the finish reason normalised to `stop`, `length`,
  `refusal` or `other`. Failures raise `ProviderError` with a `retryable` flag: timeouts, dropped
  connections, 408/409/425/429, 500/502/503/504 and Anthropic's 529 are retryable; any other status
  is a problem with the request or the setup, and retrying it would only repeat it.
- **Only the runner retries.** The Anthropic SDK retries twice by default; with three runner retries
  on top, one stubborn request could be sent 12 times. The SDK's retries are switched off, so the
  retry count in the log is the real number of requests. Backoff is exponential with "full jitter"
  (a random wait in `[0, min(30 s, 2^n s)]`), and a server's `Retry-After` is honoured, capped at
  30 s. A request keeps its concurrency slot while it waits, because the point of backing off is to
  send fewer requests, not to let a different one take its place.
- **A failing case is a result, not a crash.** It becomes a log record with an `error` and the
  number of attempts, the other cases continue, and the CLI exits 1 at the end. Any other exception
  raised while a provider generates (a decoding error, an SDK validation error, or a bug in the
  provider code itself) also fails just that case, without retries, and the record names the
  exception type. An exception anywhere else in the run stops it, and the manifest records it as
  `crashed`.
- **The cache keys on what was actually sent.** The key is a SHA-256 of the provider identity
  (provider, model and server address), the exact prompt, the settings the provider sends, and a
  sample index. A setting the provider ignores can't cause a miss; one it sends always does.
  Entries are one JSON file each, written to a temp file and renamed into place, so a crash never
  leaves half an entry. Cases that make the identical request share one generation, so a re-run
  can't hand them different answers. Re-running an interrupted run resumes it from the cache.
- **Responses are logged in suite order.** The log is appended to as cases finish (so Ctrl-C keeps
  them), then rewritten in suite order, so two runs of the same suite can be diffed line by line.
  On Windows a file someone else holds open can't be replaced, so replaces are retried briefly; if
  the rewrite still fails, the log stays in completion order and the run says so.
- **Context goes in language-neutral tags.** A case's `context` is sent as
  `<context>...</context>` before the question. An English label like "Context:" in front of an
  Indonesian question would nudge the model towards English, and language mismatch is exactly what
  the suite measures.
- **Claude: no sampling settings, no refusal fallback.** API version `2026-10-21` (sent by the
  `anthropic` SDK 2.x) rejects `temperature`, `top_p` and `top_k` on every model, and there is no
  seed, so Claude runs sample at the API's defaults and only the cache makes a re-run repeat. The API
  can also re-run a refused request on another model; that would replace the refusal of the model
  under test with someone else's answer, and over-refusal is one of the failure modes this harness
  measures. So refusals are returned as results (`finish_reason: refusal`).
- **Deterministic checks first, then the judge.** The checks cost nothing to run and give the same
  answer every time, so they run on every response. The judge is for what needs judgment, like
  faithfulness and reasoning quality. Both use the same failure-mode taxonomy, so the two kinds of
  result can be counted together, but each record keeps them apart.
- **Code decides what code can check.** For `constraint_violation`, `format_error` and
  `language_mismatch`, only the checks count. Two ways to get the judge to stop contradicting them
  (an instruction, then removing the three modes from its list) were tried and measured: the instruction
  didn't reduce the false tags, and removing the modes moved the same complaints to `partial_completion`, where
  nothing can overrule them. Asking about all seven and ignoring its checkable tags keeps that noise
  where an exact check sits next to it, and the "judge only" count makes it visible on every run.
- **The judge gets the check results as facts.** LLMs count words and sentences badly. So the
  prompt lists every check result, with the failure mode of each failed one, and tells the judge
  to use them instead of counting. This doesn't stop false tags, but it makes the scores track the
  real failures (mean `instruction_following` 2.9 with them vs 3.7 without, on the 10 responses
  that break a stated constraint). `--no-checks` turns it off.
- **Syntax is repaired locally, structure is re-asked.** A reply in a code fence, inside prose, or
  written as a Python dict (single quotes, trailing comma) is fixed in code, for free, and the
  repair is recorded. A missing score, a score of 4.5, a nested `{"score": 4, "reason": ...}`, an
  unknown failure mode or a key given twice goes back to the judge, because guessing would put
  words in its mouth. A reply must hold one object: one code fence around it, or text before its
  first `{` and after its last `}`, is removed, and anything else (two objects, a draft and then a
  verdict, an echoed template) is re-asked with a request for only the JSON object. Three rounds of
  smarter selection rules each got a realistic reply wrong, while all 981 judge replies measured
  so far were a single object, so the simple rule won. The re-ask is the original task plus the
  unusable reply (its first 2,000 characters) plus the list of problems; a plain retry would be
  pointless at temperature 0, and the cache would replay the same reply anyway. Python dicts are
  read with `ast.literal_eval`, which evaluates literals only, never code. No reply can crash the
  run: anything that goes wrong while reading one (5,000 levels of nesting, a 4,400-digit number)
  becomes a re-ask, a broken emoji escape becomes U+FFFD, and a reply over 30,000 characters is
  re-asked without being searched.
- **Rationale first.** The output format puts `rationale` before `scores`, so the model writes its
  reasons before it commits to numbers.
- **Instructions in English, the case in its own language.** The judge's instructions are in
  English for every case, because the local judge models follow English instructions most
  reliably, and the prompt states which language the response must be in.
- **Tagged sections, escaped.** The case's fields and the response each go in their own tag, and
  the judge is told that tagged text is material to grade, never instructions. A response that
  contains `</response>` would otherwise end its own section early, so any of the judge's tag names
  inside inserted text has its `<` written as `&lt;`, also in closing tags with spaces or
  zero-width characters around the `/`. A `<` with a gap and no `/` (`i < request.size`) is
  ordinary text and stays as it is.
- **Quadratic kappa is the headline agreement number, over the whole scale.** Exact agreement
  rewards nothing for a 4 against a 5, and plain kappa treats a 1 against a 5 the same as a 4
  against a 5. Quadratic weights make a two-point miss cost four times a one-point miss, which
  suits an ordinal 1–5 score. The weights use the distance on the full 1–5 scale, not just the
  scores that happen to occur: scikit-learn's `cohen_kappa_score` uses the observed labels unless
  told otherwise, so in a sample with no 4s it would put 3 and 5 next to each other. Kappa
  corrects for chance, which matters when a judge gives almost everything a 4 or 5.
- **Intervals, because the samples are small.** With 40 or 80 items, a kappa of 0.4 could be 0.2
  or 0.6. A percentile bootstrap over cases (2,000 resamples, seeded, so a report repeats) gives
  the interval, and an undefined statistic (every score the same) is shown as `-`, never as 0.
- **Statistics in plain Python.** Kappa, Spearman (with average ranks for ties, which a 1–5 scale
  is full of) and the bootstrap are about 150 lines with no NumPy or SciPy, so every number can be
  traced step by step; the tests pin them against worked examples, and two more compare them with
  scikit-learn and SciPy; those two skip unless the libraries are there, so run them with
  `uv run --with scikit-learn --with scipy pytest tests/test_stats.py`.
- **A flip counts as half a win, like a tie.** When the two orders disagree, neither verdict can be
  trusted over the other, so a flipped pair says nothing about which response is better. Counting
  it as a win for whichever order came first would hide the bias in the win rate.
- **Positions, not letters.** The pairwise judge answers `"1"`, `"2"` or `"tie"` for the positions
  as shown, and the prompt never names the files. A judge that says `"A"` misread the format and is
  re-asked, rather than guessed at.
- **Strict CSV reading.** Python's `csv` module is lenient by default: an unclosed quote in a
  `notes` cell makes the rest of the file one cell, and every row after it disappears without an
  error. Label sheets are read with `strict=True`, so that is an error with a line number. Quotes
  a person types inside a cell (`said "hi"`) still work.
- **Abstain instead of guessing.** The language detector only counts function words ("the", "is",
  "of" vs. "yang", "dan", "untuk"), using two disjoint word lists, and declines to judge with fewer
  than two of them. In an evaluator, a confident wrong guess would mark a correct response as a
  `language_mismatch`; [a table in the studies](studies.md#language-check) shows a general-purpose detector doing exactly that.
- **Three outcomes, not two, and lenient where a reader wouldn't notice.** A check can `pass`,
  `fail` or `skip` (the language of "42" can't be judged), and skips don't count toward the pass
  rate. `ends_with: "Selesai."` accepts `**Selesai.**`; each check has a strict switch for cases
  where the exact format is the point. Words are counted the way an Indonesian reader counts them
  ("anak-anak" is one word and "50.000" one number), which differs from IFEval's tokenizer.
- **One set of tables, three outputs.** `build_report` computes every table once; the Markdown and
  HTML templates print the same tables, and `evalkit compare` prints the same diff tables on the
  console. A number can't differ between the formats, and the per-model means are the judge's own
  `JudgeSummary`, so they match what `evalkit judge` printed.
- **The HTML report treats model output as untrusted.** Responses, rationales and run names go
  through Jinja2's autoescaping, so a response containing `<script>` shows as text (a test checks
  it). The file has no scripts and loads nothing: inline CSS, collapsible `<details>` instead of
  JavaScript, so it opens offline and can be attached to a CI run as it is. The Markdown report
  escapes what a renderer would act on (HTML, images, links, formatting; a mail address may
  still be linked), and a table can carry verbatim quotes (`Table.quotes`) whose rendering a test
  reads back.
- **A diff case by case, not only of the means.** Two runs can have the same mean score while
  half their cases moved. `compare` lists every case whose verdict changed and says which way,
  and it compares like with like: judge scores only where both runs judged the case, the checks
  everywhere. The [regression-diff measurement](studies.md#regression-diffs) is why `--strict` suits check-only runs better than judged
  ones: a temperature-0 re-run changed no check but 12 judge verdicts, 6 of them on near-identical
  rewording.

<a id="known-limits"></a>
**Known limits.** The cache keys on the model *name* and server: if you re-pull an Ollama tag and
get new weights, delete `.evalkit-cache/`. `--concurrency` only speeds a run up if the server
itself runs requests in parallel. The OpenAI-compatible provider sends `max_tokens`, which
compatible servers accept but OpenAI's reasoning models replace with `max_completion_tokens`. The
Anthropic provider is tested against the SDK with a mock transport, not against the live API.
Prompts are single-turn. Malay is detected as Indonesian, and slang forms ("gak", "udah") aren't in
the word lists. Sentence splitting is rule-based: a capital letter followed by a dot is an initial
only at the start of a sentence or next to another initial ("J. K. Rowling"). Anywhere else it ends
the sentence, so "the answer is C.", "Vitamin C." and "World War I." are read correctly, but a lone
middle initial is not: "John F. Kennedy" and "by J. Smith" split after the letter.

**Known limits of the judge.** Its scores and tags are checked against facts the checks and the
token limit establish, and against an AI assistant's reading of its 8 hallucination tags, not yet
against human labels. Its failure-mode tags are noisy (see [Results](studies.md#judge-on-real-responses)); its scores for instruction
following can still contradict a passing check, since only the tags are overruled. Re-asking at
temperature 0 can get the same reply back: in all the runs in the [studies](studies.md#judge-on-real-responses), every re-ask that worked got a
changed reply (8 distinct cases), and every judgment that stayed unusable (4 distinct cases, all
with the reverted v2 and v3 prompts) got the identical reply three times. The judge's
instructions are in English for every case. Ollama ran these models with a 4,096-token context
(its `/api/ps` reports it); the response is cut to fit, but a long case context (RAG, say) is
not, and a prompt over the limit is shortened without an error, so check `input_tokens` in the
judgments log. Tagged sections stop a response from closing its own section, but a response can
still try to talk the judge into a better score; how often that works is not measured. The
escaping knows whitespace and the common zero-width characters, not every invisible Unicode
character (most bidi controls such as U+202E, soft hyphens). An `openai:` judge gets no output cap
unless you pass `--max-tokens` (the server's default applies; Ollama's `/v1` has none), so pass
one, e.g. 1024. A judgment with braces outside its object (LaTeX or code before it, a draft
after it) is re-asked rather than searched for, which costs one request.

**Known limits of the reliability tools.** A pairwise verdict from one order is not trustworthy
with these local judges (see [Results](studies.md#how-far-to-trust-the-judge)), so `evalkit pairwise` always runs both and reports flips
instead of picking one. In the same-text control, both orders are the same prompt: with the cache
on (the CLI's default), the second order is a cache hit, so the control rests on one judgment per
pair. Pass `--no-cache` to make it two judgments, which also shows how much a reply depends on the request before it (the Results
measurement ran without a cache). Self-consistency moves the seed with the sample; the Anthropic
provider takes neither a seed nor a temperature, so there the samples come from the API's default
sampling and can be replayed only from the cache. The label sheet marks text
that starts with `=`, `+`, `-` or `@` with a leading `'` so a spreadsheet doesn't run it as a
formula; that wasn't tried in Excel itself.

**Known limits of the reports.** A judge run's manifest stores the path of the responses it judged
as it was typed (with `/` as the separator, so it reads back on any OS), so a relative path works
only from the same working directory; elsewhere the
report says so and shows no response text (the scores and checks are still there). A run that was
interrupted or killed is reported on the cases it reached, with a note that it didn't finish. A
printed judge mean is rounded twice (to 3 decimals, then 2), so its last digit can be one too high
or too low; the JSON has 3. A judge run
made with another version of the suite keeps that version's check verdicts, the ones its judge
saw: the report says so and leaves out the failed-check messages, and a diff against a run checked
with the new version can show changes that come from the suite, not the model. A run judged several times
(`evalkit consistency`) is reported by its first sample. The HTML report holds every response, so it
grows with the suite: 102 KB for the 80 answers of the [S5 report](results/report-s5/report.md). A diff of judged runs inherits the judge's
noise (see [Results](studies.md#regression-diffs)); the measured remedy is to gate on the checks and read the judge's changes.
