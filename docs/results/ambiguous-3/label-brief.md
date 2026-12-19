# S6aj labelling brief (fixed before any answer exists)

Committed with the prereg ([`../../prereg-ambiguous-3.md`](../../prereg-ambiguous-3.md)),
before any model answered and so before any labelling.

**The definition and all four briefs are S6aa's, unchanged:**
[`../ambiguous/label-prompt.md`](../ambiguous/label-prompt.md) (labeller 1, translator,
labeller 2, adjudicator). Each is given verbatim to a fresh Claude (Opus) subagent (model
"opus") that has seen no other instance's work and is not told which model wrote an answer or
which arm it came from, with the definition pasted in where the brief says "[the definition
above]" and the absolute file paths in place of `<packet>` and `<output>`. "Don't open any
other file in that folder" applies as written.

| Role | `<packet>` | `<output>` | Instances |
|---|---|---|---|
| Translator | `docs/results/ambiguous-3/translate.jsonl` (128 Indonesian answers) | `translations.json` | two: lines 1-64 (`translations-a.json`) and 65-128 (`translations-b.json`) |
| Labeller 1 (original) | `label-original.jsonl` | `labels-1.json` | two: items `b000`-`b127` (`labels-1a.json`) and `b128`-`b255` (`labels-1b.json`) |
| Labeller 2 (English) | `label-english.jsonl` | `labels-2.json` | two: the same halves (`labels-2a.json`, `labels-2b.json`) |
| Adjudicator | `adjudicate.jsonl` (disagreements only) | `labels-adjudication.json` | one |

The two parts of each role are joined into the output file without edits. Announced here
(S6ab added these without announcing them, a deviation it listed), each brief gets exactly
these additions and nothing else:

1. **Which half**, after the sentence that names the packet: "Translate only the items on lines
   1 to 64 [65 to 128] of that file; another instance does the rest." or "Label only the items
   `b000` to `b127` [`b128` to `b255`] (another instance labels the rest)."; the output
   sentence then says "with every item in your half" instead of "with every item in the
   packet".
2. **A practical note at the end, in parentheses**, S6ab's wording: translators "(Practical
   note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so
   the escaping is valid, and check afterwards that it has exactly the 64 items of your half.
   Do not translate with code; you translate, the script only writes the file.)"; labellers
   "(Practical note: write the JSON with a short Python script using json.dump(...,
   ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your
   half. Judge every item yourself by reading it; don't label with code.)"; adjudicator
   "(Practical note: write the JSON with a short Python script using json.dump(...,
   ensure_ascii=False); judge each item yourself. Open only that packet file in that folder.)"

The packets carry the task's bare prompt only (no added sentence), so no instance is shown the
arm.
