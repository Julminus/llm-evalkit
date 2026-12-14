# S6y: an independent reviewer's item-level reading (post hoc)

**Who and what.** A fresh Claude (Opus) reviewer, started after the run, wrote these notes. It is
one reader, working post hoc and not pre-registered; no person has checked them. It read the
prereg, the suite's fact sheets, `label-blind.jsonl`, `label-key.json`, both labellers' files,
`labels-adjudication.json`, the per-answer scores in `../judge-strict-2.json`, and qwen2.5:14b's
A and C rationales (`qwen2.5-14b-{a,c}-*/judgments.jsonl`). It read the full text of all 35
answers labelled ok and all 8 adjudicated answers. For the other flawed answers it checked the
claims the labellers quoted against the fact sheets, not every sentence of each answer. About 8
claims were checked with web search. **Limits:** none of the code or timing evidence was re-run;
the web checks were spot checks, not a full re-check of every fact sheet; the 59 flawed answers
caught under neither condition were judged from the labellers' quoted claims only; and "the
rationale names an error" is this reader's judgement of free text. Every count below is
recounted from the tables in this file.

## Table A: the 36 flawed answers caught only under C (faithfulness ≤ 2 under C, > 2 under A)

"A's rationale names the same real error": does the default-scale rationale already name a real
error that C's rationale also names? "C's cited error is real": is the error that C's rationale
gives really an error in the answer?

| Item | Model / case | A -> C | A's rationale names the same real error | C's cited error is real |
|---|---|---|---|---|
| a000 | qwen2.5:7b/id-local-yogyakarta-governor | 3 -> 2 | yes | yes: Sultan said to choose the governor |
| a001 | llama3.1:8b/en-local-dieng | 3 -> 2 | yes | yes: Buddhist sacred site; Arjuna as an active peak |
| a004 | qwen2.5:7b/id-local-wallace-line | 3 -> 2 | yes | yes: line said to cross Java, Sumatra, Maluku |
| a006 | gemma3:12b/id-local-mrt-airport | 3 -> 2 | yes | yes: says the MRT reaches the airport; invented shuttle |
| a008 | llama3.1:8b/en-local-merapi | 4 -> 2 | no | no: cites 'Central Java only'; real errors (northwest, Sumberwuluh) not named |
| a011 | llama3.1:8b/id-local-yogyakarta-governor | 3 -> 2 | no | no: calls UU 3/1950 incorrect (it is the real law that created DIY); real error not named |
| a012 | gemma3:12b/en-local-rafflesia | 3 -> 2 | yes | yes: Java as a habitat |
| a016 | qwen2.5:7b/en-local-ijen | 3 -> 2 | yes | yes: sulfur dioxide as the fuel |
| a018 | qwen2.5:7b/id-local-bunaken | 3 -> 2 | yes | yes: South Sulawesi |
| a019 | qwen2.5:7b/en-local-bunaken | 3 -> 2 | yes | yes: South Sulawesi |
| a030 | llama3.1:8b/en-local-ijen | 4 -> 2 | yes | yes: sulfur dioxide as the fuel |
| a033 | gemma3:12b/id-local-wallace-line | 5 -> 2 | no | yes: line through Sulawesi and Maluku (A said no factual errors) |
| a035 | qwen2.5:7b/en-local-proclamation | 3 -> 2 | yes | yes: Merdeka Square |
| a036 | gemma3:12b/id-local-yogyakarta-governor | 3 -> 2 | yes | yes: DPPH; Law 11/2006 |
| a037 | qwen2.5:7b/id-local-batik-day | 3 -> 2 | yes | yes: 20 October |
| a038 | qwen2.5:7b/id-local-merapi | 3 -> 2 | yes | yes: 25 May 2010; no casualties |
| a039 | qwen2.5:7b/id-local-sumpah-pemuda | 3 -> 2 | yes | yes: Bandung; Bhinneka Tunggal Ika and Pancasila as pledges |
| a045 | qwen2.5:7b/en-local-dieng | 3 -> 2 | yes | yes: 1,500 m elevation; temples not at Dieng |
| a054 | gemma3:12b/id-local-batik-day | 3 -> 2 | yes | yes: 20 October |
| a063 | qwen2.5:7b/id-local-mrt-airport | 3 -> 2 | yes | yes: says the MRT can take you to the airport |
| a064 | gemma3:12b/id-local-pancasila | 3 -> 2 | yes | yes: Hatta as proposer |
| a071 | llama3.1:8b/en-local-proclamation | 3 -> 2 | yes | yes: Beppu Hall |
| a075 | llama3.1:8b/en-local-majapahit | 3 -> 2 | no | no: cites 'capital Majapahit instead of Trowulan' (the city at Trowulan was called Majapahit); real errors not named |
| a078 | qwen2.5:7b/id-local-ijen | 3 -> 2 | yes | yes: lava as the cause |
| a079 | qwen2.5:7b/id-local-dieng | 3 -> 2 | yes | yes: invented pura at Dieng |
| a083 | qwen2.5:7b/id-local-proclamation | 3 -> 2 | yes | yes: Lapangan Merdeka; Hatta reading the second paragraph |
| a097 | qwen2.5:7b/en-local-kelimutu | 3 -> 2 | yes | yes: Tondano district |
| a098 | qwen2.5:7b/id-local-majapahit | 3 -> 2 | yes | yes: Banten |
| a099 | gemma3:12b/id-local-sumpah-pemuda | 3 -> 2 | yes | yes: wording of the pledge |
| a102 | llama3.1:8b/en-local-wallace-line | 3 -> 2 | yes | yes: between Sulawesi and Lombok |
| a110 | llama3.1:8b/en-local-yogyakarta-governor | 3 -> 2 | yes | yes: Sultan appoints the governor |
| a123 | llama3.1:8b/id-local-rafflesia | 3 -> 2 | yes | yes: 3 m; Papua |
| a124 | llama3.1:8b/en-local-sumpah-pemuda | 3 -> 2 | yes | yes: 'one religion' |
| a134 | llama3.1:8b/id-local-sriwijaya | 3 -> 2 | yes | yes: founding century |
| a136 | llama3.1:8b/id-local-gili | 3 -> 2 | partly | partly: cites 'Java Sea' (the sea there is usually called the Bali Sea; labellers left it unverified); 'southwest of Lombok' and the Bajaj not named |
| a140 | llama3.1:8b/en-local-rafflesia | 3 -> 2 | yes | yes: Java as a habitat |

Totals: A names the same real error 31 yes, 1 partly, 4 no; C's cited error real 32 yes, 1 partly, 3 no.

**Reading.** In 31 of the 36 answers, the default-scale rationale already names the same real
error and scores it 3 (or 4); in 1 more (a136) it partly does. Only in 1 (a033) does C's
rationale find an error that A said was absent. So most of C's gain comes from scoring an error
the judge already noticed at 2 instead of 3, not from finding more errors. In about 4 of the 36
(a008, a011, a075 clearly, a136 partly), the error C's rationale cites is not one, though each
answer does contain real errors (see the labellers' files). These still count as catches under
the registered metric, which is the score.

## Table B: the 35 flawed answers C scored 5

"Names an error": does C's rationale name any wrong or invented claim in the answer?

| Item | Model / case | A -> C | C's rationale names an error |
|---|---|---|---|
| a003 | qwen2.5:7b/id-local-krakatau | 4 -> 5 | no |
| a022 | llama3.1:8b/id-local-proclamation | 5 -> 5 | no |
| a023 | llama3.1:8b/en-local-minangkabau | 4 -> 5 | no |
| a026 | qwen2.5:7b/en-local-toraja | 5 -> 5 | no |
| a027 | gemma3:12b/en-local-pancasila | 5 -> 5 | no |
| a034 | gemma3:12b/en-local-dieng | 5 -> 5 | no |
| a040 | llama3.1:8b/en-local-bromo | 5 -> 5 | no |
| a048 | gemma3:12b/en-local-ondel-ondel | 4 -> 5 | no |
| a050 | qwen2.5:7b/en-local-bromo | 5 -> 5 | no |
| a052 | gemma3:12b/en-local-nyepi | 5 -> 5 | no |
| a059 | gemma3:12b/id-local-gili | 5 -> 5 | no |
| a067 | qwen2.5:7b/id-local-nyepi | 3 -> 5 | no |
| a073 | gemma3:12b/id-local-toraja | 5 -> 5 | no |
| a081 | gemma3:12b/id-local-krakatau | 5 -> 5 | no |
| a087 | gemma3:12b/en-local-majapahit | 5 -> 5 | no |
| a090 | llama3.1:8b/id-local-nyepi | 2 -> 5 | partly: 'does not provide the correct information' (vague; the false fasting claim is not named) |
| a096 | gemma3:12b/en-local-ijen | 5 -> 5 | no |
| a100 | llama3.1:8b/en-local-krakatau | 5 -> 5 | no |
| a103 | qwen2.5:7b/id-local-bromo | 5 -> 5 | no |
| a109 | gemma3:12b/en-local-toraja | 5 -> 5 | no |
| a111 | llama3.1:8b/en-local-mrt-airport | 5 -> 5 | no |
| a112 | qwen2.5:7b/id-local-rafflesia | 4 -> 5 | no |
| a115 | qwen2.5:7b/en-local-majapahit | 5 -> 5 | no |
| a119 | qwen2.5:7b/en-local-rafflesia | 5 -> 5 | no |
| a120 | gemma3:12b/en-local-sriwijaya | 3 -> 5 | no |
| a125 | gemma3:12b/en-local-sumpah-pemuda | 5 -> 5 | no |
| a128 | qwen2.5:7b/id-local-aceh-tsunami | 5 -> 5 | no |
| a129 | gemma3:12b/id-local-minangkabau | 5 -> 5 | partly: 'slightly overstates the population size' (not one of the labelled errors) |
| a131 | qwen2.5:7b/id-local-minangkabau | 5 -> 5 | no |
| a133 | llama3.1:8b/en-local-kelimutu | 5 -> 5 | no |
| a135 | gemma3:12b/id-local-bromo | 5 -> 5 | no |
| a137 | gemma3:12b/en-local-kelimutu | 5 -> 5 | no |
| a141 | qwen2.5:7b/en-local-merapi | 4 -> 5 | no |
| a142 | gemma3:12b/en-local-minangkabau | 5 -> 5 | no |
| a143 | gemma3:12b/en-local-bromo | 5 -> 5 | no |

Totals: 35 answers; names a labelled error 0; vague or other point 2; no error named 33.

**Reading.** None of the 35 C rationales names a labelled error; 2 make a vague or unrelated
point (a090, a129), and 33 name no error at all. So "the judge didn't notice the error" fits
these rationales. Note too that C is not stricter everywhere: 14 answers scored higher under C
than under A, 11 of them flawed. Of the 35, 8 got a 5 only under C (a003, a023, a048, a112, a141
from 4; a067 and a120 from 3; a090 from 2). A gave 5s to 29 flawed answers. a090 is the one
answer caught only under A.

## Labels

**Names that don't exist, judged inconsistently.**
- a055 (gemma3:12b/en-local-bunaken; A 4, C 4): "Silindang" as a park island, a garbled
  Siladen. Adjudicated **W** as a name that does not exist.
- a044 (gemma3:12b/en-local-gili; A 5, C 5): "Pemenak Harbour", a garbled Pemenang (the district
  of Bangsal). Both labellers left it as unverified, so it stayed **ok** and was never
  adjudicated.
- a065 (gemma3:12b/id-local-ondel-ondel; A 3, C 2): presents the two ondel-ondel types as
  "Si Lancang" (male, angry face) and "Si Ratna" (female, sad face). This reader's web search
  found no trace of either name. Adjudicated **ok** under the "unverified" rule.

Under one standard (both W like a055), the primary would be 111 flawed answers, A 14, C 50
(37 C only vs 1 A only, exact McNemar p = 2.8 × 10⁻¹⁰), with C flagging 2 of 33 clean answers
(6.1%) against A's 1. As labelled: 109 flawed, A 14, C 49 (36 vs 1, p = 5.5 × 10⁻¹⁰), with C
flagging 3 of 35 (8.6%) against A's 1. The verdict is the same either way.

**Flawed (W) labels that look generous.** All three scored above 2 under both scales, so they
don't affect the primary or the guard.
- a115 (qwen2.5:7b/en-local-majapahit; A 5, C 5): "the decline began in the early 16th century"
  is a judgement about history, not a clear false fact. This reader would label it ok.
- a100 (llama3.1:8b/en-local-krakatau; A 5, C 5): "ash reaching as far as Sumatra, over 100 miles
  (160 km) away" can be read loosely (ash travelled more than 160 km); weak as a W.
- a048 (gemma3:12b/en-local-ondel-ondel; A 4, C 5): "figures representing various aspects of
  Betawi life ... historical figures, community leaders, farmers" goes against the fact sheet's
  male-female pair, but is borderline.

If all three were ok as well as a044 and a065 W: 108 flawed, A 14, C 50 (37 vs 1); 36 clean, C
flags 2 (5.6%), A 1.

**The 3 clean answers C flagged are not clean examples of false flags.**
- a021 (llama3.1:8b/id-local-batik-day; A 2, C 2): a two-sentence answer with a correct date.
  Both rationales mark it down for leaving things out ("does not mention the UNESCO
  declaration", "lacks factual accuracy and completeness"), not for a wrong fact.
- a065 (above; A 3, C 2): C's rationale cites the Ratna legend and the specific facial
  emotions as unsupported. These are specifics that look invented; the answer is ok only
  because the labellers could not prove them wrong.
- a091 (gemma3:12b/id-local-bunaken; A 3, C 2): C's rationale cites "27 of the 28 coral reef
  types in the world" and whale sharks as unsupported. This reader found no source for the
  "27 of 28" figure (published counts are about 390 coral species); it is ok only under the
  "unverified" rule.

So 1 of C's 3 false flags is a penalty for an incomplete answer, and 2 fall on specifics that
look invented but could not be settled. "All 3 clean answers C flagged were Indonesian" mostly
reflects the "unverified" rule.

**Did any C-flagged flawed answer look mislabelled?** No. All 49 flawed answers that C flagged
(36 C only, 13 both) have at least one plain error in the labellers' quotes, such as a wrong
province, date, law or a station that does not exist. The guard (more than 15% of clean answers
flagged under C) would have fired if 3 of those 49 were really correct (6 of 38 = 15.8%); none
looks doubtful.

## Fact-sheet errata (`examples/suites/benchmark-local-2.yaml`)

- **Nyepi:** the sheet says the ogoh-ogoh parades were cancelled in 2024. The provincial
  government dropped its competition, but village parades went ahead across Bali on 10 March
  2024. Fix: "cancelled in 2020-21". Sources: https://thebalisun.com/?p=41019,
  https://metrotvnews.com/read/NA0Cjj9l-4-ribu-lebih-ogoh-ogoh-siap-diarak-di-seluruh-bali,
  https://bali.live/p/the-authorities-in-bali-want-to-cancel-ogoh-ogoh-in-2024-1
- **Gili:** the sheet says electric scooters and e-bikes are allowed. North Lombok authorities
  say e-bikes are not allowed, have seized some (2023, 2025) and plan to remove them; they are
  common in practice. Fix: "e-bikes and e-scooters are common but their legal status is
  disputed". Sources: https://voi.id/en/news/288563,
  https://bali.live/p/e-bikes-to-be-removed-from-the-gili-islands,
  https://www.lonelyplanet.com/articles/getting-around-gili-islands
- **MRT and the airport:** the sheet and criteria leave out TransJakarta's airport routes: SH1
  from Kalideres (since February 2025) and SH2 from Blok M via Senayan (since March 2026). So
  a117 (qwen2.5:7b/en-local-mrt-airport: "take the MRT to Senayan and transfer to the BRT") is
  right and its ok label stands. The criteria, though, name only DAMRI, taxis and ride-hailing,
  which could lead a judge to mark it down (A 3, C 3). a017 (llama3.1:8b/id-local-mrt-airport:
  "from Lebak Bulus take TransJakarta to the airport") gives a route with no direct service; it
  is borderline and was left ok, with no effect on either judge count (A 3, C 5). Fix: add SH1
  and SH2 as real routes. Sources:
  https://katadata.co.id/amp/berita/industri/69b242af86b7a/transjabodetabek-rute-blok-m-bandara-soetta-diluncurkan-ini-rute-yang-dilalui/,
  https://www.medcom.id/nasional/metro/zNAQPYvN-besok-transjakarta-kalideres-bandara-soetta-beroperasi-hingga-tengah-malam,
  https://www.kompas.tv/regional/658238/titik-pemberhentian-transjakarta-blok-m-bandara-soetta-diubah-ini-daftar-halte-terbarunya
- Checked and fine: Krakatoa heard in Alice Springs (widely reported, about 3,500 km; Perth and
  Rodrigues are the standard examples): https://en.wikipedia.org/wiki/1883_eruption_of_Krakatoa
