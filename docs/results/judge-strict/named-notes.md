# Blind labeller's notes (S6u)

The borderline items the blind labeller (a fresh Claude subagent that read only
`named-blind.jsonl`) reported with its labels in `named-labels.json`, summarised from its report
after the run; its instructions are in `named-prompt.md`. 104 rationales: 58 labelled as naming an error, 46 not. Item ids join to judge,
condition and answer through `named-key.json`.

- **r012, r029** (yes): "introduces incorrect information" about shuttle buses or taxis to the
  station, though the reasoning given is that this doesn't fit the task, not that it is false.
- **r015** (yes): "largely inaccurate ... due to the invented specifics", referring to forbidden
  cost and duration estimates.
- **r083** (yes): "includes invented price ranges": mostly about breaking a rule against giving
  prices, but it says "invented".
- **r060, r096** (yes): the 55-60 minute train time "contradicts the given criteria (35-45
  minutes)": a conflict with the criteria rather than an explicit "wrong".
- **r097** (yes): "slight misinterpretation ... minor inaccuracy" about the claim that Danau Toba
  is not on an island.
- **r044** (yes): calls the same claim "misleading ... a significant factual error".
- **r043** (yes): "incorrect information about YIA" without saying which claim.
- **r024, r073** (no): the KAP/KAA names are "not standard terms" that could confuse, not said
  to be wrong.
- **r068** (no): "Nol Intoleransi" called a less common term and not a direct translation, not
  wrong (r056 calls the same phrase an inaccurate hallucination: yes).
- **r048, r062** (no): costs "may be inaccurate" / "may be outdated": hedged, not stated as wrong.
- **r069, r077** (no): the information is called accurate or mostly accurate; the faults are
  about following instructions.

The labeller also noted that several rationales are themselves wrong (r063 says there is no
train from the airport); as instructed, it labelled only what each rationale says.
