# S6ab: the briefs as they were given (written after the labelling)

Every instance got S6aa's brief from [`../ambiguous/label-prompt.md`](../ambiguous/label-prompt.md)
word for word, with the definition pasted in where the brief says "[the definition above]" and
the absolute path of the file in place of `<packet>` and `<output>`. Two kinds of text were
added to each brief, which [`label-brief.md`](label-brief.md) did not announce (a deviation,
listed in the README):

**1. Which half** (inserted after the sentence that names the packet):

- Translator A: "Translate only the items on lines 1 to 96 of that file (the first half);
  another instance does the rest." Output `translations-a.json`.
- Translator B: "Translate only the items on lines 97 to 192 of that file (the second half);
  another instance does the rest." Output `translations-b.json`.
- Labeller 1a and 2a: "Label only the items `b000` to `b127` (another instance labels the
  rest)." Labeller 1b and 2b: the same with `b128` to `b255`. Outputs `labels-1a.json`,
  `labels-1b.json`, `labels-2a.json`, `labels-2b.json`; the output sentence says "with every
  item in your half (b000-b127)" (or b128-b255) instead of "with every item in the packet".

**2. A practical note at the end, in parentheses:**

- Translators: "(Practical note: write the JSON with a short Python script using
  json.dump(..., ensure_ascii=False) so the escaping is valid, and check afterwards that it has
  exactly the 96 items of lines 1-96 [97-192]. Do not translate with code; you translate, the
  script only writes the file.)"
- Labellers: "(Practical note: write the JSON with a short Python script using
  json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128
  items b000-b127 [b128-b255]. Judge every item yourself by reading it; don't label with
  code.)"
- Adjudicator: "(Practical note: write the JSON with a short Python script using
  json.dump(..., ensure_ascii=False); judge each item yourself. Open only that packet file in
  that folder.)"

The halves were joined without edits (`translations.json`, `labels-1.json`, `labels-2.json`;
the merged files equal their parts). The two translators made different choices on two
points: translator A kept Indonesian number formatting ("Rp 4.000.000", "3,33") and
translated the Indonesian example sentences in two answers into English, while translator B
switched numbers to English formatting and kept the Indonesian word under discussion inside
its example sentences.
