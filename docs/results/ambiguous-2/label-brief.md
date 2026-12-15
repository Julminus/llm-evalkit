# S6ab labelling brief (fixed before any answer exists)

Committed with the prereg ([`../../prereg-ambiguous-2.md`](../../prereg-ambiguous-2.md)),
before any model answered and so before any labelling.

**The definition and all four briefs are S6aa's, unchanged:**
[`../ambiguous/label-prompt.md`](../ambiguous/label-prompt.md) (labeller 1, translator,
labeller 2, adjudicator). Each is given verbatim to a fresh Claude (Opus) subagent (model
"opus") that has seen no other instance's work and is not told which model wrote an answer or
which arm it came from, with only the file paths filled in, as below. "Don't open any other
file in that folder" applies as written.

| Role | `<packet>` | `<output>` | Instances |
|---|---|---|---|
| Translator | `docs/results/ambiguous-2/translate.jsonl` (192 Indonesian answers) | `translations.json` | up to two, on the items in the first and second half of the packet file, merged by the script's caller without edits |
| Labeller 1 (original) | `label-original.jsonl` | `labels-1.json` | two: items `b000`-`b127` and `b128`-`b255` |
| Labeller 2 (English) | `label-english.jsonl` | `labels-2.json` | two: the same halves |
| Adjudicator | `adjudicate.jsonl` (disagreements only) | `labels-adjudication.json` | one |

When a role runs as two instances, each brief names its half ("label only the items `b000` to
`b127`" or "`b128` to `b255`"), each writes its own part file (`labels-1a.json`,
`labels-1b.json`, ...), and the two parts are joined into the output file without edits. The
packets carry the task's bare prompt only (no added sentence), so no instance sees the arm.
