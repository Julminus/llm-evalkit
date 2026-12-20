# S6an labelling brief (fixed before any answer exists)

Committed with the prereg ([`../../prereg-ambiguous-6.md`](../../prereg-ambiguous-6.md)), before
gemma3:12b answered in this run and so before any labelling. The packets mix gemma3:12b's 128
answers with llama3.1:8b's 128 S6ak answers in the same two arms (labelled for the third time:
S6ak, S6al, here).

**The definition and all four briefs are S6aa's, unchanged:**
[`../ambiguous/label-prompt.md`](../ambiguous/label-prompt.md) (labeller 1, translator,
labeller 2, adjudicator), given as S6al gave them
([`../ambiguous-5/label-brief.md`](../ambiguous-5/label-brief.md)): verbatim to a fresh Claude
(Opus) subagent (model "opus") that has seen no other instance's work and is not told which
model wrote an answer or which arm it came from, with the definition pasted in where the brief
says "[the definition above]" and the absolute file paths in place of `<packet>` and `<output>`.
"Don't open any other file in that folder" applies as written (the folder also holds the answer
files, whose names show the model and the arm).

| Role | `<packet>` | `<output>` | Instances |
|---|---|---|---|
| Translator | `docs/results/ambiguous-6/translate.jsonl` (128 Indonesian answers) | `translations.json` | two: lines 1-64, 65-128 (`translations-a.json`, `translations-b.json`) |
| Labeller 1 (original) | `label-original.jsonl` (256 answers) | `labels-1.json` | two: items `b000`-`b127`, `b128`-`b255` (`labels-1a.json`, `labels-1b.json`) |
| Labeller 2 (English) | `label-english.jsonl` | `labels-2.json` | two: the same halves (`labels-2a.json`, `labels-2b.json`) |
| Adjudicator | `adjudicate.jsonl` (disagreements only) | `labels-adjudication.json` | one; two on halves (`labels-adjudication-a.json`, `-b.json`) if there are more than 60 |

The split is `halves()` in the script, printed by `blind`. The parts of each role are joined into
the output file without edits. Each brief gets exactly S6al's two additions and nothing else,
with this run's numbers: (1) which part ("Translate only the items on lines 1 to 64 [65 to 128]
of that file; other instances do the rest." / "Label only the items `b000` to `b127` [`b128` to
`b255`] (other instances label the rest)."; the output sentence then says "with every item in
your part"); (2) S6al's practical note at the end, in parentheses, with 64 (translators) or 128
(labellers) items (fewer if a request failed: the parts are then the halves printed by
`blind`). The prompts as given will be committed as `prompts-as-given.md`.

Echo is not labelled: it is computed in code (S6ak's `echoes()`), so no labeller is asked about
it or told it exists.
