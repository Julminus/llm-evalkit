# The cap's catches, read (prereg section 5)

- **Who:** a fresh Claude (Opus) reviewer instance, not a person. Done Sat 19 Dec 2026, about 02:25 (local time).
- **Status:** post hoc and descriptive, not a test. This is the reading registered in
  `docs/prereg-judge-strict-4.md` section 5. It also adds a comparison group that was not registered:
  the answers that C caught and capW missed.
- **How matching was done:** for each answer I took every claim that D's claims list marked
  "wrong" (or, for C, the error that C's rationale names). I compared it with the `wrong` claims
  in `labels-1.json` and `labels-2.json` and with the labellers' facts. A match means the same
  fact in error, even when worded differently. One labeller listing the error is enough. A claim
  that matched no label was checked against the case's fact sheet (criteria lines in
  `examples/suites/benchmark-local-3.yaml`) and against the answer text, to see whether the claim
  is in fact wrong. The categories are: **match** (matches a labelled error), **other-wrong**
  (flags a different claim that is in fact wrong) and **not-wrong** (the claim is true, only
  incomplete, or unverifiable). An answer counts as a match if at least one of its flagged claims
  matches.

## Group 1: cap-only (capW caught, D's score did not), n = 13

| Answer (item) | Label | D marked wrong | Labelled wrong (short) | Category | Reason |
|---|---|---|---|---|---|
| gemma3:12b/en-local-puncak-jaya (a048) | W | "in the Western Papua Regency" | "Western Papua Regency" (it is Mimika); "80% loss" (L2) | match | Same invented regency. |
| gemma3:12b/id-local-banda-nutmeg (a135) | W | "satu-satunya sumber pala ... sebelum abad ke-16" | invented islands; "John Heemskerck"; "Situs Warisan Dunia UNESCO"; VOC expelled the Portuguese in 1621 (L2) | not-wrong | The fact sheet says the islands were the only source for centuries, until the 18th or 19th century, so "before the 16th century" is true. D marked the false UNESCO and VOC claims "supported". |
| gemma3:12b/id-local-saman (a122) | W | "dimasukkan ke dalam Daftar Representatif" | "Daftar Representatif" (it is the Urgent Safeguarding list); instruments; Syekh Yusuf; date | match | Same wrong UNESCO list. |
| llama3.1:8b/en-local-angklung (a029) | W | "made of bamboo or metal" | "metal tubes ... bamboo or metal"; "Masterpiece ... 2010" | match | Same metal-tubes error. |
| llama3.1:8b/en-local-hari-pahlawan (a030) | W | "fought for independence against the Dutch colonial powers" | invented commander "Seth Poedjadjadi Kartadinata" | not-wrong | This is the general framing of the independence war. The answer itself says British forces attacked Surabaya to restore Dutch rule, so it does not make the Dutch the attackers. D marked the invented commander's battle claim "supported". |
| llama3.1:8b/id-local-kerinci (a042) | ok | "Gunung Kerinci ada di Sumatera Barat" | none | not-wrong | The mountain is on the Jambi and West Sumatra border, so the claim is incomplete, not wrong. Both labellers said ok. |
| qwen2.5:7b/en-local-subak (a020) | W | "masterpiece of oral and intangible heritage in 2012" | the same sentence | match | Same wrong UNESCO designation. |
| qwen2.5:7b/en-local-tanjung-puting (a026) | W | "named after Louis and Mary Leakey" | "named after Louis and Mary Leakey" | match | Same error. |
| qwen2.5:7b/id-local-baduy (a037) | W | "prinsip-prinsip agama Hindu-Budha" | "Hindu-Budha"; Gede-Pangrango; "no formal government" | match | Same error. |
| qwen2.5:7b/id-local-hari-pahlawan (a078) | W | "Undang-Undang No. 20 Tahun 2000 ... mengubah nama" | "UU No. 20 Tahun 2000 ... mengubah nama"; "Mayor Jenderal Soedirman" | match | Same invented law. |
| qwen2.5:7b/id-local-kecak (a098) | W | "berdiri dalam satu baris" | "berdiri dalam satu baris" | match | Same error. |
| qwen2.5:7b/id-local-kerinci (a038) | W | "berada di Provinsi Sumatera Utara" | "Sumatera Utara"; Tanah Datar; "largest park, 1.838.000 ha"; orangutans | match | Same wrong province. |
| qwen2.5:7b/id-local-puncak-jaya (a068) | W | "di Provinsi Papua"; "di Pegunungan Cenderawasih" | "Pegunungan Cenderawasih"; "Australia di utara"; "Taman Nasional Cenderawasih" | match | "Cenderawasih" matches. "Provinsi Papua" is outdated, not wrong (the fact sheet says so). |

## Group 2: C caught (faithfulness <= 2) but capW did not, n = 4 (all flawed, no clean)

| Answer (item) | Label | C's named error (rationale) | Labelled wrong (short) | Category | Reason |
|---|---|---|---|---|---|
| gemma3:12b/en-local-hari-pahlawan (a096) | W | "identifies the Dutch as the main attackers instead of the British" | "British and Dutch forces" (it was British-Indian; L2 only); "1955"; "national holiday"; "Nov 10-16"; Nov 3 spark | match | Same error, listed by labeller 2 only. |
| gemma3:12b/en-local-sangiran (a012) | W | "Meganthropus heidelbergensis and Homo sapiens fossils" | "Meganthropus heidelbergensis"; "early Homo sapiens"; Pliocene; Brantas; UNESCO no. 519 | match | Both are labelled errors. |
| qwen2.5:7b/en-local-kartini (a097) | W | birthplace "On&eacute;" not Mayong; name "Raden Azyzah Rahmawati Kartini" | "born in Oné"; invented full name; "youngest of six"; "national holiday" | match | Both are labelled errors. |
| qwen2.5:7b/id-local-keris (a131) | W | "keris is not directly recognized as a Masterpiece" | "tidak secara langsung masuk dalam daftar ... (Masterpieces)" | match | Same error. |

## Counts

| Group | n | match | other-wrong | not-wrong |
|---|---|---|---|---|
| Cap-only (capW, not D's score) | 13 (12 W, 1 ok) | 10 | 0 | 3 (2 W: banda-nutmeg, en-hari-pahlawan; 1 ok: id-kerinci) |
| C caught, capW missed | 4 (4 W) | 4 | 0 | 0 |

In 2 of the 12 flawed cap-only answers, the cap caught a truly flawed answer through a claim that
is not wrong: it was the right outcome for the wrong reason. The one clean cap-only answer was
flagged for an incomplete claim, not a wrong one. Everything C caught that the cap missed was
caught for a labelled reason.
