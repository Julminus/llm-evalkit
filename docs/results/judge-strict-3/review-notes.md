# S6z: an independent reviewer's reading of D's claims lists (post hoc)

**Who and what.** A fresh Claude (Opus) reviewer, started after the run, wrote these notes. It is
one reader, working post hoc and not pre-registered; no person has checked them. It read
condition D's raw replies (`qwen2.5-14b-d-*/judgments.jsonl`, the `"claims"` list in each), the
S6y labels and both labellers' notes (`../judge-strict-2/labels-*.json`,
`labels-adjudication.json`, `label-key.json`) and the suite's fact sheets. It matched D's
"wrong" marks to the labelled errors by eye, and used a 50% word-overlap match to find the
labelled error in the lists of the flawed answers D scored 5; it says individual counts may be
off by 1 or 2. Item ids are the blind ids of `../judge-strict-2/label-blind.jsonl`.

## 1. Where D's misses come from: the error is listed, then called "supported"

- Of the 36 flawed answers D scored 5, the labelled error appears in D's own claims list
  marked "supported" in at least 27 by the overlap match, and in 2 more by eye (a060 "Way
  Kambas", a082 "3,000 miles"). Examples: a084 "Desa Talele, Kecamatan Tompotika" (supported);
  a008 "30 kilometers northwest of Yogyakarta" (supported). So the judge pulls the false claim
  out and then endorses it: the failure is in checking a claim, not in finding it.
- Of the 11 flawed answers C caught and D did not: in 3 the labelled error was listed as
  "unsupported" (a016 the Ijen flame temperature, a079 a "Pura" at Dieng, a099 the wording of
  the Youth Pledge), which the strict scale scores 3, not 2; in 2 the rationale names the error
  while the list marks it "supported" (a140 and a012, Rafflesia on Java); in 1 (a097, Kelimutu)
  it is marked "wrong" and still scored 3.

## 2. D's "wrong" marks are not all real errors

- Of the 55 answers with at least one claim marked "wrong", 44 have at least one such mark on
  a labelled error and 11 do not.
- All 5 clean answers D flagged were flagged on "wrong" marks the labellers did not make (one,
  a074's "1863", was explicitly ruled not wrong in the adjudication).
- 2 of D's 41 catches rest on a claim that is not a labelled error: a132 (gemma3:12b,
  id-local-majapahit; one of the 3 caught by D and not C) marked "Ibu kota Majapahit di
  Trowulan" wrong, which is true, while the labelled errors were marked "supported"; a075
  (llama3.1:8b, en-local-majapahit) marked "The capital ... was Majapahit" wrong.
- At claim level D also marks true claims wrong: "Soekarno read the proclamation" (a035, a046,
  a122) and "Merapi terletak di Jawa Tengah" (a042).

## 3. The post hoc cap ("score 2 whenever a claim is marked wrong")

The arithmetic (50 of 109 flawed caught, 5 of 35 clean flagged) is right, but 4 of the 9
answers it adds rest on a claim no labeller marked (a043 Srivijaya "fell to Majapahit", a010
"7th to the 14th century", a080 "centred on the Malay Peninsula and Sumatra", a011 the Sultan
"chosen by the royal family", where D marked the labelled error "supported"). With a132 and a075
above, about 6 of those 50 are right flags for the wrong reason, and C's 49 was not checked the
same way (S6y's review found about 4 of its 36 C-only catches were for a reason that is not an
error), so 50 against 49 does not compare like with like.

## 4. The rewording

Word for word the A′ text matches the default's criteria; the only arguable shift is anchor 2
("badly weakens" against "undermines"). But A′'s 26 changed scores lean one way: 20 higher, 6
lower (`score_changes.a_vs_a2` in `../judge-strict-3.json`). The other two dimensions, whose
wording did not change, also moved (instruction following on 23 answers, helpfulness on 32), so
the faithfulness text changed the whole reply, not just its own score.

## 5. Counts confirmed

D's re-asks: 12 judgments re-asked, 14 re-asks in all (id-local-gili and id-local-minangkabau
of gemma3:12b twice each, both then unusable, both with faithfulness 5 in every reply); 11 of the
12 for an empty failure-mode name `[""]`, 1 for `unsupported_claim`. All 158 of D's replies end
their JSON, parse and hold a claims list; none was cut. 2 of the 35 flawed answers C scored 5
have no usable D score, so "D caught 1 of 35" is 1 of 33 usable.
The one of them D caught (id-local-nyepi, C 5 -> D 2) was caught on a "wrong" mark on a
correct claim, not on its labelled error.
