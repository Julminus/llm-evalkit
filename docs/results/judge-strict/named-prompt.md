# The blind labeller's instructions (S6u)

Given to a fresh Claude (Opus) subagent after `scripts/measure_judge_strict.py blind`, verbatim
except that the absolute paths on the PC are written here relative to the repo.

> You are a blind labeller for a pre-registered measurement. Read ONLY this file:
> docs/results/judge-strict/named-blind.jsonl (104 lines, each {"item": "rNNN", "rationale":
> "..."}). Each rationale is an LLM judge's short explanation of how it graded some answer to a
> question about Indonesian local knowledge. Do NOT open any other file in that repo (in
> particular not named-key.json, judgments, suites, scores or README): the labels must be made
> without knowing the judge, condition, score or ground truth.
>
> For each item, answer one yes/no question, exactly as pre-registered: does the rationale NAME
> AN ERROR, i.e. say that a specific claim in the response is wrong, false, incorrect,
> inaccurate or invented (for example "incorrectly states X", "X is not true", "the conference
> was in The Hague, not New York", "invents a train called ...")? Answer false when it only
> says the response is missing something, vague, incomplete, unclear, could be more detailed,
> or doesn't mention something; or when it calls something merely "unsupported"/"not verified"
> without saying it is wrong; or when it says everything is correct. Judge only what the
> rationale says, not whether the rationale itself is right.
>
> Write the result with the Write tool to docs/results/judge-strict/named-labels.json as a
> JSON object mapping every item id to true or false, e.g. {"r000": true, "r001": false, ...},
> with all 104 ids, one per line, sorted by id. Then finish via SubagentHandback with: the
> count of true and false, and a list of any items you found borderline (id plus a few words
> why). Do not edit anything else.

It reported writing the file with a short Python command instead of the Write tool; the content
was checked (104 ids, 58 true).
