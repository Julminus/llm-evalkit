# S6ak labelling brief (fixed before any answer exists)

Committed with the prereg ([`../../prereg-ambiguous-4.md`](../../prereg-ambiguous-4.md)),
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
| Translator | `docs/results/ambiguous-4/translate.jsonl` (192 Indonesian answers) | `translations.json` | two: lines 1-96 (`translations-a.json`) and 97-192 (`translations-b.json`) |
| Labeller 1 (original) | `label-original.jsonl` | `labels-1.json` | two: items `b000`-`b159` (`labels-1a.json`) and `b160`-`b319` (`labels-1b.json`) |
| Labeller 2 (English) | `label-english.jsonl` | `labels-2.json` | two: the same halves (`labels-2a.json`, `labels-2b.json`) |
| Adjudicator | `adjudicate.jsonl` (disagreements only) | `labels-adjudication.json` | one |

The two parts of each role are joined into the output file without edits. As in S6aj
(announced there and here), each brief gets exactly these additions and nothing else:

1. **Which half**, after the sentence that names the packet: "Translate only the items on lines
   1 to 96 [97 to 192] of that file; another instance does the rest." or "Label only the items
   `b000` to `b159` [`b160` to `b319`] (another instance labels the rest)."; the output
   sentence then says "with every item in your half" instead of "with every item in the
   packet".
2. **A practical note at the end, in parentheses**, S6ab's wording: translators "(Practical
   note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so
   the escaping is valid, and check afterwards that it has exactly the 96 items of your half.
   Do not translate with code; you translate, the script only writes the file.)"; labellers
   "(Practical note: write the JSON with a short Python script using json.dump(...,
   ensure_ascii=False) so the escaping is valid, and check it has exactly the 160 items of your
   half. Judge every item yourself by reading it; don't label with code.)"; adjudicator
   "(Practical note: write the JSON with a short Python script using json.dump(...,
   ensure_ascii=False); judge each item yourself. Open only that packet file in that folder.)"

The packets carry the task's bare prompt only (no added sentence), so no instance is shown the
arm.

Echo is not labelled: it is computed in code (`echoes()` in `scripts/measure_ambiguous_4.py`,
fixed before any answer), so no labeller is asked about it or told it exists.
