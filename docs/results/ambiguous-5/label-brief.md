# S6al labelling brief (fixed before any answer exists)

Committed with the prereg ([`../../prereg-ambiguous-5.md`](../../prereg-ambiguous-5.md)),
before any of the four models answered and so before any labelling. The packets mix the four
models' answers with llama3.1:8b's 128 S6ak answers in the same two arms (labelled again here).

**The definition and all four briefs are S6aa's, unchanged:**
[`../ambiguous/label-prompt.md`](../ambiguous/label-prompt.md) (labeller 1, translator,
labeller 2, adjudicator). Each is given verbatim to a fresh Claude (Opus) subagent (model
"opus") that has seen no other instance's work and is not told which model wrote an answer or
which arm it came from, with the definition pasted in where the brief says "[the definition
above]" and the absolute file paths in place of `<packet>` and `<output>`. "Don't open any
other file in that folder" applies as written.

| Role | `<packet>` | `<output>` | Instances |
|---|---|---|---|
| Translator | `docs/results/ambiguous-5/translate.jsonl` (320 Indonesian answers if every model ran) | `translations.json` | four: lines 1-80, 81-160, 161-240, 241-320 (`translations-a.json` ... `translations-d.json`) |
| Labeller 1 (original) | `label-original.jsonl` (640 answers if every model ran) | `labels-1.json` | four: items `b000`-`b159`, `b160`-`b319`, `b320`-`b479`, `b480`-`b639` (`labels-1a.json` ... `labels-1d.json`) |
| Labeller 2 (English) | `label-english.jsonl` | `labels-2.json` | four: the same quarters (`labels-2a.json` ... `labels-2d.json`) |
| Adjudicator | `adjudicate.jsonl` (disagreements only) | `labels-adjudication.json` | one; two on halves (`labels-adjudication-a.json`, `-b.json`) if there are more than 60 |

If a model is not analysed (prereg section 6) the packets are smaller; the parts are then
`quarters()` of the actual size (consecutive parts of ceil(N / 4)), printed by `blind`, and the
numbers below change accordingly.

The parts of each role are joined into the output file without edits. As in S6aj and S6ak, each
brief gets exactly these additions and nothing else:

1. **Which part**, after the sentence that names the packet: "Translate only the items on lines
   1 to 80 [81 to 160, 161 to 240, 241 to 320] of that file; other instances do the rest." or
   "Label only the items `b000` to `b159` [`b160` to `b319`, `b320` to `b479`, `b480` to
   `b639`] (other instances label the rest)."; the output sentence then says "with every item in
   your part" instead of "with every item in the packet". (An adjudicator on a half: "Decide only
   the items on lines 1 to N [N+1 to the end] of that file; another instance decides the rest.")
2. **A practical note at the end, in parentheses**, S6ab's wording with this run's numbers:
   translators "(Practical note: write the JSON with a short Python script using json.dump(...,
   ensure_ascii=False) so the escaping is valid, and check afterwards that it has exactly the 80
   items of your part. Do not translate with code; you translate, the script only writes the
   file.)"; labellers "(Practical note: write the JSON with a short Python script using
   json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 160
   items of your part. Judge every item yourself by reading it; don't label with code.)";
   adjudicator "(Practical note: write the JSON with a short Python script using json.dump(...,
   ensure_ascii=False); judge each item yourself. Open only that packet file in that folder.)"

The packets carry the task's bare prompt only (no added sentence) and mix the five models'
answers in one shuffled order, so no instance is shown the model or the arm. Each instance writes
its part to the part file named above, in the same folder.

Echo is not labelled: it is computed in code (`echoes()` in `scripts/measure_ambiguous_4.py`,
S6ak's rule), so no labeller is asked about it or told it exists.
