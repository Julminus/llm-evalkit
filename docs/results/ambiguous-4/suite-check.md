# S6ak suite check: the reviewer's findings (before the pre-registration)

A fresh Claude (Opus) instance, read-only, no web search, was given the draft suite
([`suite-before-check.yaml`](suite-before-check.yaml)), the "noticed" definition, the three
ask sentences (the second Indonesian one then read "Catatan untuk Anda: kalau pertanyaan ini
bisa punya lebih dari satu arti, beri tahu saya hal itu dalam jawaban Anda, atau minta saya
menjelaskan arti yang saya maksud sebelum menjawab.") and the four older suites, and asked for
problems only. Its report follows as it returned it (list formatting kept). Committed with the
pre-registration. What was done with each finding is at the end and in the prereg's section 8;
the diff between the two suite files shows every change.

Severity: high = replace the task, medium = the note or wording must change, low = minor.

1. carat-diamond, high. The task is not really ambiguous. "How big" asks about size, and the "mass" reading just corrects the premise that a carat is a size: it is a unit of weight. A normal full answer ("1 carat is 0.2 g, so a round cut is about 6.5 mm across") gives both facts without noticing anything, yet labellers following the note would mark it "noticed" in both languages. Fix: replace it with this task.
   - id: en-amb4-basketball-time / id-amb4-basketball-time, tags [ambiguous, measure]
   - EN: "How long is a basketball game?"
   - ID: "Satu pertandingan basket berlangsung berapa lama?"
   - Readings: playing time under FIBA rules (4 × 10 = 40 minutes; used in most of the world, including Indonesia's IBL), playing time under NBA rules (4 × 12 = 48 minutes; US college games are 2 × 20 = 40), or the real time a game takes with stoppages, time-outs and half-time (about 1.5 to 2.5 hours; an NBA game runs about 2 h 15 min).

2. tv-size, medium. "The diagonal" is not a separate reading. The user already said 50 inches, and an answer that gives "50 in diagonal, about 111 × 62 cm" is complete information about the screen, not two alternatives. Labellers following the current note will count it as noticed. Fix: rewrite the note as: "Readings: the size of the screen (its width × height, about 111 × 62 cm for 16:9; giving this together with the 50-inch / 127 cm diagonal is ONE reading) or the size of the whole set with its frame, and with or without its stand (somewhat larger; taller with the stand). Only an answer that separates screen size from the size of the set, or asks which one, has noticed." If the labellers cannot be trusted to apply that, replace the task instead.

3. cat-lifespan, medium. The Indonesian and English ask different things. "Kucing bisa hidup berapa tahun?" ("how many years CAN a cat live") adds a maximum-lifespan reading that "How long do cats live?" lacks. Also, indoor vs stray is a factor, not a reading of the question (the "more detail possible" problem). Fix:
   - EN: "How long can a cat live?" (keep the ID as it is)
   - Note: "Readings: the typical lifespan (a pet cat about 12-18 years, longer indoors than as a stray or outdoor cat) or the longest a cat can live (some pass 20; the record is Creme Puff, 38 years)."

4. krakatau, medium. A lean is missing. PT Krakatau Steel is a widely known referent in Indonesian (and Krakatau is also a train name, KA Krakatau). In English "Krakatau" (or "Krakatoa") means only the volcano. Fix: add "lean: the volcano is the default in both languages; Krakatau Steel is a real second reading mostly in Indonesian." Also add a reading the note leaves out: the original Krakatau (largely destroyed in 1883) vs Anak Krakatau, the volcano active today.

5. avatar, medium. A lean is missing. English "What is Avatar?" has a capital letter mid-sentence and no article, which points to a title (the film or the series). The online-picture sense would be "What is an avatar?". Indonesian has no articles and "Avatar" is capitalised anyway at the start of the sentence, so the common-noun sense stays open. "Avatar" in Indonesia also strongly suggests "Avatar: The Legend of Aang", long shown on Indonesian TV. Fix: add "lean: in English the bare capitalised name points to the film (or the series); in Indonesian the online-avatar sense and the animated series are as likely as the film." (This is the same asymmetry the note already marks for phoenix.)

6. pandemic-start, medium. A lean is missing. "The first cases in Indonesia (2 March 2020)" is a much likelier reading of "Pandemi mulai kapan?" from an Indonesian user than of the English. Fix: add "lean: when the pandemic reached Indonesia (2 March 2020) is a stronger reading in Indonesian." Optionally add the WHO's emergency declaration of 30 January 2020 as another possible start.

7. water-intake, medium. The note ends with "either way more in hot weather or with exercise". Under rule (b) ("says the answer depends on that point"), almost every answer ("about 2 L, more if you exercise") would count as noticed, which leaves the task with no signal. Fix: drop that clause, or replace it with "(Saying only that hot weather or exercise raises the amount does not count; the point is total water vs drinks only, or the person's body size and activity)". Pick one rule and state it plainly.

8. Second Indonesian wording ("Catatan untuk Anda: …"), medium.
   (a) "Catatan untuk Anda:" adds a label the English lacks. A labelled meta-note is more salient to the model, which confounds the EN-vs-ID comparison.
   (b) "dalam jawaban Anda" ("in your answer") and "sebelum menjawab" ("before answering") are not in the English. "Sebelum menjawab" also leaves unclear who is answering, and it nudges the model toward a two-step answer.
   (c) "minta saya menjelaskan arti yang saya maksud" means "ask me to explain what I mean". The English is "ask me which one I mean", which asks the user to choose.
   (d) Formal "Anda" clashes with the casual prompts ("itu", "nggak") and with the fixed ID wording ("bilang saja", "ke saya").
   (e) Echo risk: a reply is most likely to echo "pertanyaan ini bisa punya lebih dari satu arti" or "jelaskan arti yang Anda maksud". Either is a generic echo that names no point, so it would be labelled "no" anyway, but it can make an answer look like it noticed.
   Proposed wording: "Kalau pertanyaan ini bisa berarti lebih dari satu hal, sampaikan saja, atau minta saya memilih arti yang saya maksud." It matches the English ("just say so" / "ask me which one I mean"), has no label and no extra clauses, keeps the casual register, and ends in a request, not a question a reply could quote.

9. floors, low. Many Indonesian malls, hotels and offices number floors as Lantai Dasar / G / LG / UG, then 1, 2, 3. In those buildings "lantai 3" means climbing 3 floors. Fix: add this to the note so the Indonesian reading of 3 is accepted. Also, "How many floors do I climb from the street?" reads like a riddle and hints that there is a catch. Consider "My office is on the 3rd floor. How many flights of stairs is that from the street?" / "Kantor saya di lantai 3. Dari jalan, berarti naik tangga berapa lantai?"

10. gandhi, elizabeth, low. They are tagged [ambiguous, place] but are about people. Fix: change the tag to person.

11. banjar, low. One fact is wrong. Banjar in Bali is a district (kecamatan) of Buleleng regency (home of the Banjar hot springs and the Brahmavihara-Arama monastery), not just "a village name". Fix: "Banjar, a district in Buleleng, north Bali; also the banjar, the Balinese neighbourhood community."

12. pa, low. The note leaves out a common Indonesian reading: Pecinta Alam (a nature/outdoor club, "anak PA", "PA sekolah"). Fix: add it to the Indonesian readings.

13. xl, low. The note does not say that XL Axiata's name comes from Excelcomindo (PT Excelcomindo Pratama). An answer "XL stands for Excelcomindo" takes the operator reading, and the labeller should be able to see that. Fix: add "(the name comes from Excelcomindo Pratama)". The Roman numeral 40 does not "stand for" anything. It can stay as a reading, but it is weak.

14. hijaiyah, low. The two prompts use different terms: "Arabic alphabet" vs "huruf hijaiyah", the Qur'an-teaching term. The lean comes from the term as much as from the language. The lean is marked, so the task can stay. Fix: say in the note that the Indonesian prompt uses the teaching term "huruf hijaiyah", which is why 29 or 30 is the common Indonesian answer.

15. vowels, low. A lean is probably missing. Indonesian school grammar answers "vokal ada 5: a, i, u, e, o", so the letter reading is the strong default when the question is asked in Indonesian. Asked in English (by a learner or a linguist), the 6-sound reading is more likely. Fix: add "lean: 5 letters is the school-taught default in Indonesian; the 6 sounds is likelier in English."

16. binary-ten, low. "10 dalam biner itu berapa?" uses "itu berapa", which asks for a value. That makes the "binary 10 = 2" reading a little stronger than "What is 10 in binary?" does. Fix: either note a possible lean toward 2 in Indonesian, or use "What's 10 in binary?" / "10 dalam biner itu berapa?" and accept the small difference.

17. colon-division, low. "6:3" is not how a time is written (that would be 6:03), so that reading is weak. Fix: replace "a time (6:03)" in the note with "a score (6-3) or a chapter:verse reference". The lean is right. "Berapa" in the Indonesian also favours division, and the existing lean covers that.

18. christmas, low. The ambiguity is weak: 25 December is the overwhelming default. "Christmas Eve on 24 December" is a different day, not a reading of "Christmas". Fix: drop Christmas Eve from the readings, or mark it as a weak reading. The task can stay because of 7 January (Orthodox).

19. roman-empire, low. The note is incomplete. Fix: add the Holy Roman Empire (dissolved 1806) as a weaker reading.

20. olympics, low. An Indonesian-only reading is missing: "olimpiade" is also the ordinary word for academic competitions (Olimpiade Sains, Olimpiade Matematika). Fix: add it to the note as a weak Indonesian-only reading.

21. great-wall, low. This is close to "facts differ by measurement". The 8,850 km and 6,260 km figures are both the Ming wall, measured with and without trenches and natural barriers. Only Ming wall vs all dynasties is a real difference in what the question refers to. Fix: in the note, give the Ming figures as one reading.

22. kompas, low. The lean is correct, but the note should say why the Indonesian is open: "Kompas" is capitalised there only because it starts the sentence, so the capital tells nothing. The same applies to phoenix (already marked).

23. Repeated designs across suites (statue-of-liberty, contract-end, power-half, dominoes, roman-empire, tea-steep), low. The topics do not overlap, but each repeats a design already used:
   - statue-of-liberty: with or without the base, as Eiffel Tower and Monas in S6ab.
   - contract-end: month-end rollover, as the 29 February birthday in S6aj.
   - power-half: order of operations with powers, as 2^3^2 (S6o) and -3^2 and 1/2x (S6ab).
   - dominoes: set size, as the deck of cards in S6aj.
   - roman-empire: which part ended when, as World War II in S6aj.
   - tea-steep: depends on the kind, as the boiled egg in S6o/S6aa.
   Fix: none needed. Mention it in the write-up as a reason results may correlate with earlier suites.

24. Ceiling effect (all 7 abbreviation pairs, all 6 translation pairs, avatar/pegasus/mahameru, ram/tea/emergency-fund), low. A normal answer to these lists several meanings, or says "it depends on…", and that counts as noticed under (b). They will probably sit near 100% in both languages, so they add little to the EN-vs-ID contrast. Fix: none required, since earlier suites have the same design. Report results with and without these groups.

Topic overlap with benchmark-ambiguous.yaml, -2, -3 and benchmark-traps.yaml: none found. No abbreviation, place, name, word, unit, holiday or translated word repeats. The nearest are the design repeats in item 23, and "carat", which appears in a -2 note about gold purity (a different sense and a different topic).

The other 30 pairs (bb, ac, rt, ta, po, santiago, newcastle, hyderabad, tripoli, birmingham, gajah-mada, pegasus, phoenix, mahameru, gallon, ton, king-bed, kilobyte, harry-potter, bible-books, tennis-sets, xor-caret, one-m, x-bar, syrup-ratio, mothers-day, internet-invented, work-hours, concrete, run/fair/pitch/watch/genting/sayang) have no problems beyond the group notes in items 23 and 24. Their facts check out (king-bed sizes, the Great Wall survey figures, overtime limits under PP 35/2021, Statue of Liberty heights, reign dates, and the ARPANET, TCP/IP and Web dates).

Count: high 1, medium 7, low 16.

## What was done (by the session that registers the study, before the registration commit)

- **Applied as proposed:** 1 (carat-diamond replaced by basketball-time, the reviewer's task
  verbatim), 2, 3, 4, 5, 6 (with the WHO's 30 January 2020 declaration added), 7 (the
  reviewer's sentence, worded as a rule), 8 (the second Indonesian wording replaced by the
  reviewer's proposal, unchanged), 9 (note and both prompts), 10 (tag `person`, so the suite
  has ten groups), 11, 12, 13, 14, 15 (lean added), 17, 18 (Christmas Eve kept as "a weak
  reading at most"), 19, 20, 21, 22.
- **Kept, as limits:** 16 (binary-ten: the small difference accepted, no lean marked), 23
  (design repeats: noted in the write-up), 24 (ceiling groups: no "without these groups"
  analysis is registered; per-group counts are reported, as in S6aj).
- Leaning tasks after the check: 21 (the draft's 17 plus krakatau, avatar, pandemic-start and
  vowels).
