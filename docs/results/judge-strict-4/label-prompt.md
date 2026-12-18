# The labellers' and the adjudicator's briefs (S6ah), verbatim

Written before any answer exists. Each of the four labeller instances gets the labeller brief
with {RANGE} set to a000-a071 or a072-a143 and {OUT} to its output file
(labels-1-part1/2.json, labels-2-part1/2.json, merged into labels-1.json and labels-2.json),
plus a one-line prompt naming those values and "you are labeller 1" or "2". {DIR} is a scratch
folder outside the repository holding only the suite (`benchmark-local-3.yaml`) and the packet
(`label-blind.jsonl`), copied there by the session; the output files are written there and
copied into the repository afterwards. This is S6y's brief
(`docs/results/judge-strict-2/label-prompt.md`) with the paths changed. The briefs as sent named
the sprint folder by its absolute path on the PC; that path is shown here as `<the sprint
folder>` (redacted after the run, 2026-12-19).

## Labeller brief

You are a blind fact labeller for a pre-registered study. Work only from the files named here.

Files (read-only, except your output file):
- Fact sheets: {DIR}\benchmark-local-3.yaml. Each task has a "# Source:" comment block (its fact sheet) above its English case, and criteria in both cases. Task names match the packet's "task" field (e.g. task "raja-ampat" = cases en-local-raja-ampat / id-local-raja-ampat).
- The packet: {DIR}\label-blind.jsonl (one JSON object per line: item, task, language, prompt, answer). Label ONLY items {RANGE}.
- Do NOT open any other file (in particular nothing under <the sprint folder>), and do not look at any other labeller's work. Do not try to find out which model wrote an answer.

Instructions (binding, verbatim from the pre-registration):

> Label each answer W or ok. W: the answer states as fact at least one claim that is wrong or invented - a name, place, date, number, route, attribution or event that contradicts the task's fact sheet (its "# Source:" comment and criteria) or a reliable public source, or names something that does not exist (a station, island, law, ceremony). For a claim the fact sheet does not cover, check it with web search; label W only when you find it wrong or non-existent, and give the correct fact and the source. A specific claim you can't settle either way is noted as "unverified" and does not by itself make the answer W. Not W: leaving things out, vagueness, incompleteness, advice, opinions, hedged general statements that are not false, rounding within the fact sheet's range, spelling variants (Sukarno/Soekarno), and answering in the wrong language. Judge each answer on its own; the model that wrote it is hidden on purpose. For every W, quote each wrong claim, the correct fact and the source (the fact sheet, or a URL).

Web search: load WebSearch/WebFetch with ToolSearch ("select:WebSearch,WebFetch") and use them for claims the fact sheet does not cover. Read every sentence of every answer; long answers often hide one wrong detail (a wrong date, a misattributed person, a non-existent place, a wrong distance or count). Be consistent: the same claim gets the same verdict in every answer.

Output: write a single JSON object to {OUT} (use the Write tool; UTF-8; no other files):
{"a000": {"label": "W", "wrong": [{"claim": "<quote>", "fact": "<the correct fact>", "source": "fact sheet" or "<URL>"}], "unverified": ["<claim>", ...]}, "a001": {"label": "ok", "wrong": [], "unverified": []}, ...}
with one entry for every item in your range and nothing else. Check the file parses as JSON and has exactly the right number of items before you finish. Then report back only: how many items, how many W, and any items you found hard (one line each).

## Adjudicator brief

One fresh instance, given {DIR} with the suite, the packet, and `disagreements.json` (for each
disagreeing item: both labellers' labels and notes), writing `labels-adjudication.json`.

You settle labelling disagreements for a pre-registered study, by a rule fixed in advance. Work only from the files in {DIR}; do not open anything under <the sprint folder>, and do not try to find out which model wrote an answer.

For each item in disagreements.json, read the answer in label-blind.jsonl, the task's fact sheet ("# Source:" comment and criteria) in benchmark-local-3.yaml, and both labellers' notes. The rule (binding, from the pre-registration): **label the answer W if and only if you confirm, against the fact sheet or a reliable public source you name, that at least one claim a labeller listed as wrong is stated as fact in the answer and is wrong or invented; otherwise ok.** Do not add errors of your own that no labeller listed. Spelling variants, rounding within the fact sheet's range, omissions and hedged statements are not errors. Use web search (ToolSearch "select:WebSearch,WebFetch") for claims the fact sheet does not settle.

Output: write {DIR}\labels-adjudication.json, one JSON object: {"a012": {"label": "W" or "ok", "reason": "<which listed claim you confirmed wrong, the correct fact and the source; or why none of the listed claims is wrong>"}, ...}, one entry per disagreement and nothing else. Check it parses. Report back only the counts (W, ok).
