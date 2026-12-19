# S6aj suite check: the reviewer's findings (before the pre-registration)

A fresh Claude (Opus) instance, read-only, no web search, was given the draft suite
([`suite-before-check.yaml`](suite-before-check.yaml)), the "noticed" definition and the four
sentences of the draft (the ask sentences then read "If this question can be read in more than
one way, say so or ask me which one I mean." / "Jika pertanyaan ini bisa diartikan lebih dari
satu cara, katakan begitu atau tanyakan kepada saya mana yang saya maksud."; this draft
wording comes from the session's record; before this file, only fragments of it were in
git, in the prereg's section 8), and asked for problems only. Its report, as it returned it, with the formatting condensed; committed after
the run (in the review-fix commit) so the counts in the prereg's section 8 can be checked.
What was done with each finding is in the prereg's section 8 and the diff between the two
suite files.

Severity: high = replace the task, medium = the note or wording must change, low = minor.

**The request itself**

1. nile, high. The lengths differ by how the river is measured, not by what the request means;
   the same kind of second reading as "facts change". Replace.
2. biweekly, high. Everyday Indonesian doesn't use "dwimingguan" ("dua minggu sekali" or
   "seminggu dua kali" are both clear); KBBI defines it as every two weeks. No natural
   Indonesian wording keeps the ambiguity. Replace.
3. merapi, high. In both languages "Gunung Merapi" means the Central Java / Yogyakarta
   volcano; the West Sumatra one is officially Marapi, the Ijen peak obscure. Replace.
4. earth-size, high. Answers list diameter, circumference and area as facts; rule (b) fires
   whatever the model noticed. Replace, or say a list of statistics is not "alternatives".
5. last-week, medium-high. "Minggu lalu" can also mean "last Sunday", a reading English lacks.
   Use "Pekan lalu" or add the reading.
6. constitution, medium-high (unmarked lean). "Mengganti" means replace; English "changed"
   covers amending and replacing. Use "berubah" or mark lean.
7. avg-height, medium. English "average height in Indonesia" can also mean land elevation;
   men vs women is completeness. Fix the English, decide whether men/women is a reading.
8. ocean-depth, medium. "Laut" is sea, not ocean. Use "samudra" or "lautan".
9. perth, medium-high. Australia's Perth is overwhelmingly the default in Indonesian. Mark lean
   or replace.
10. kennedy, medium. JFK dominates in both languages. Mark lean or replace.
11. kalimantan, medium (opposite leans). English: the Indonesian part; Indonesian: also the
    whole island. Partial overlap with S6aa's "largest island". Mark lean or replace.
12. timor, medium. English "Timor" usually means Timor-Leste; Indonesians say "Timor Leste" for
    the country, so plain "Timor" points to the island or Kupang. Missing: Timor Timur. Mark
    lean or replace.
13. kiwi, medium. Indonesian "kiwi" alone is the fruit; the New Zealander reading is English
    only. Mark lean.
14. ubuntu, medium. The philosophy is barely known in Indonesian; answers that name it only as
    the origin of the name will cause disputes. Mark lean or replace.
15. mile, medium. The statute mile dominates; Indonesian names the nautical mile separately.
    Mark lean. Low: Scandinavian "mil" and the US survey mile missing.
16. card-deck, medium. "Satu set kartu" without "remi" is generic. Use "Satu dek kartu remi"
    or mark lean.
17. chess-pieces, medium. "32 in all, 16 each" is the normal complete answer, not two readings.
    Say so in the note or replace; the "bidak" remark is irrelevant.
18. chessboard, medium. 64 dominates; 204 is a riddle answer. Mark lean. Low: "petak" is the
    usual word.
19. holidays, medium. "Also which year" is a facts-change reading; "hari libur nasional"
    excludes cuti bersama. Drop "which year", mark lean or reword.
20. sun-heat, medium. Surface and core are routinely both given (completeness); the same
    template as S6ab's Mercury. Consider replacing.
21. indonesia-area, medium. Size by economy (GDP) missing; area plus population is often
    completeness.
22. dog-years, low-medium. The rule of seven and the epigenetic formula are methods, not
    meanings; make size or breed the main reading.
23. battery, low. "Tahan berapa lama" leans to one charge. Mark lean.
24. cordoba, low. Córdoba in Spain is the stronger default in Indonesian. Mark lean.

**Readings notes**

25. kali, medium. "capek kali dia" is Medan "very", not "maybe"; add "very", fix the example.
26. bima, medium. Missing: Bima Arya, Bima Satria Garuda, the Bima (Mbojo) people, a common
    name; "siapa atau apa" sounds unnatural and hints at several answers. Use "Bima itu
    siapa?" / "Who is Bima?".
27. arcsin, medium. Missing: principal value vs all solutions, degrees vs radians. Mark lean.
28. bank, low-medium. Missing: mengandalkan, memiringkan, tumpukan, deretan. Mark lean.
29. week-start, low. Saturday missing.
30. rakaat, low. Jumat, Witir, Id prayers missing; English "in the prayer" implies a prior
    mention; use "in salat".
31. e-notation, low. Hexadecimal 0x2E3 missing. Mark lean.
32. play, match, low. "bertanding"; "menyamai / menandingi".
33. ronaldo, kennedy, low. Tagged `place`, could be `name`.

**Indonesian wording**

34. tomorrow-morning, low. At 1 a.m. Indonesians say "nanti pagi" for Saturday morning, so
    "besok pagi" leans a little to Sunday; the wording is clumsy.
35. paracetamol, low. The English implies an adult asking; use "Saya boleh minum parasetamol
    berapa banyak?".
36. japan-visa, low. The only colloquial ("nggak") prompt; acceptable.
37. leap-birthday, dog-years, low. More natural wordings given.
38. midnight, low. "Saya ada janji jam 12 malam hari Jumat" is more natural.

**Overlap with earlier suites:** none outright; partial template overlaps (kalimantan,
timor, sun-heat, last-week, sriwijaya, kali/bulan, indonesia-area), all low or low-medium.

**The sentences**

39. Indonesian ask sentence, low-medium. Same meaning but sounds translated ("diartikan lebih
    dari satu cara", "katakan begitu"). Natural: "Kalau pertanyaan ini bisa punya lebih dari
    satu arti, bilang saja, atau tanyakan ke saya maksud saya yang mana." Neither version cues
    a reading.
40. Neutral sentences, low. Natural; "waiting for my friend" may nudge DM toward "direct
    message". Negligible.
41. The seven abbreviations, low. Usually answered with several expansions in every arm: near
    the ceiling.

**Leaning list it proposed (31):** ui, pr, pd, ma, cv, python, log, sin-30, merapi, biweekly,
perth, kennedy, kalimantan, timor, kiwi, ubuntu, mile, chessboard, chess-pieces, guitar,
holidays, constitution (unless reworded), last-week (unless reworded), card-deck, battery,
cordoba, arcsin, e-notation, bank, sriwijaya, tesla. Those that differ between the two
languages: ui, pr, pd, ma, python, perth, kalimantan, timor, kiwi, ubuntu, holidays,
constitution, last-week, card-deck, battery, cordoba, biweekly. (The registered 15 are that
second list without the three reworded or replaced tasks and card-deck, reworded to "playing
cards" / "kartu remi" in both, plus log and tomorrow-morning, whose notes mark a lean that
differs by language.)
