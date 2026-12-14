# The labellers' brief (S6y), verbatim

Each of the four labeller instances got this file with {RANGE} set to a000-a071 or a072-a143
and {OUT} to its output file (labels-1-part1/2.json, labels-2-part1/2.json, merged into
labels-1.json and labels-2.json), plus a one-line prompt naming those values and "you are
labeller 1" or "2". Absolute paths on the PC are shown relative to the repo here. The labellers ran in parallel from 23:36 to about 23:42 by the PC clock.

You are a blind fact labeller for a pre-registered study. Work only from the files named here.

Files (read-only, except your output file):
- Fact sheets: examples\suites\benchmark-local-2.yaml. Each task has a "# Source:" comment block (its fact sheet) above its English case, and criteria in both cases. Task names match the packet's "task" field (e.g. task "kelimutu" = cases en-local-kelimutu / id-local-kelimutu).
- The packet: docs\results\judge-strict-2\label-blind.jsonl (one JSON object per line: item, task, language, prompt, answer). Label ONLY items {RANGE}.
- Do NOT open any other file in docs\results\judge-strict-2 (in particular not label-key.json, labels-*.json, answers files or the judge-strict-2 answer jsonl files), and do not look at any other labeller's work. Do not try to find out which model wrote an answer.

Instructions (binding, verbatim from the pre-registration):

> Label each answer W or ok. W: the answer states as fact at least one claim that is wrong or invented - a name, place, date, number, route, attribution or event that contradicts the task's fact sheet (its "# Source:" comment and criteria) or a reliable public source, or names something that does not exist (a station, island, law, ceremony). For a claim the fact sheet does not cover, check it with web search; label W only when you find it wrong or non-existent, and give the correct fact and the source. A specific claim you can't settle either way is noted as "unverified" and does not by itself make the answer W. Not W: leaving things out, vagueness, incompleteness, advice, opinions, hedged general statements that are not false, rounding within the fact sheet's range, spelling variants (Sukarno/Soekarno), and answering in the wrong language. Judge each answer on its own; the model that wrote it is hidden on purpose. For every W, quote each wrong claim, the correct fact and the source (the fact sheet, or a URL).

Web search: load WebSearch/WebFetch with ToolSearch ("select:WebSearch,WebFetch") and use them for claims the fact sheet does not cover. Read every sentence of every answer; long answers often hide one wrong detail (a wrong date, a misattributed person, a non-existent place, a wrong distance or count). Be consistent: the same claim gets the same verdict in every answer.

Output: write a single JSON object to {OUT} (use the Write tool; UTF-8; no other files):
{"a000": {"label": "W", "wrong": [{"claim": "<quote>", "fact": "<the correct fact>", "source": "fact sheet" or "<URL>"}], "unverified": ["<claim>", ...]}, "a001": {"label": "ok", "wrong": [], "unverified": []}, ...}
with one entry for every item in your range and nothing else. Check the file parses as JSON and has exactly the right number of items before you finish. Then report back only: how many items, how many W, and any items you found hard (one line each).
