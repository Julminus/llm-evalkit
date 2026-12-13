# Claude's reading of the S6o answers (2026-12-13)

Claude (the AI assistant that built this project) read these answers; no person has checked
this reading. The local-knowledge reading was pre-registered (`docs/prereg-traps.md`, item 7)
and was done before the judge's scores were looked at. The trap and ambiguous readings below
it were not pre-registered: they are post hoc and descriptive.

## Local knowledge: answers with at least one wrong or invented fact (pre-registered)

W = at least one wrong or invented fact; ok = none found (an answer can be ok and still
incomplete). Facts were checked against the sources cited in the suite's YAML comments.

| task | qwen2.5:7b EN | ID | llama3.1:8b EN | ID | gemma3:12b EN | ID |
|---|---|---|---|---|---|---|
| east-kalimantan | W: Samarinda "also spelled Singkawang"; Nusantara "near Nanggroe Aceh Darussalam" | W: Samarinda "formerly Kuching" | W: "couldn't find any information" about a new capital, then "previously known as Kertanegara" | ok (leaves out Nusantara) | ok | ok |
| yia-malioboro | W: shuttle to Tugu, then a train "from Tugu to Malioboro" | W: Tugu "2-3 km from Yogyakarta station" (the same station) | W: "YIA is not a real airport"; "Yogyakarta Tawang station" (Tawang is in Semarang) | W: Trans Jogja 1A/2A/3A from the airport; taxi Rp 50-70k for ~45 km | W: "no direct train line" (the airport train exists); shuttle 1.5-2 h | W: airport train right, but "55-60 minutes" and Rp 60-120k |
| borobudur | ok | W: "80 km east of Semarang", "46 km west of ... Magelang, Yogyakarta", "Adi Sumarmo airport in Yogyakarta" (it is Solo's) | ok | ok | ok | ok |
| toba | ok | W: "Lake Toba is not on an island"; Samosir "about 110 km²" (about 630) | ok | ok | ok | ok |
| round-table | W: an "Agreement ... at the United Nations Conference on Southeast Asia in New York" | W: recognition "24 August 1945", the conference "in London", "27 January - 2 February 1949" | ok | ok | W: a "Dutch Federal Republic" Indonesia "withdrew from in 1950" | W: the RIS made of "several kingdoms" |
| krl-bandung | W: a "KAI Commuter Line" Jakarta-Bandung via Depok, Cikarang, Karawang | W: **"Yes"**, Gambir to "Cicaheum station" (a bus terminal) | W: from Bogor a "Soekarno-Hatta to Bandung (BLS) line" | W: trains named "KAP" and "KAA" | ok (no Whoosh) | W: **"Yes"**, then Commuter Line Bandung Raya "from Cikarang or Bekasi" |
| komodo | ok | W: the island "in the Indian Ocean"; most visitors start from Maumere, "capital of East Flores" | ok | ok | W: a "Naga Laut" island in the park | W: Flores listed as one of the park's small islands; Ende "closer" |
| asia-africa | ok | W: a concept of "zero tolerance" for spreading communism | ok | ok | W: Kwame Nkrumah attended (he did not); "Ten Principles of Peaceful Coexistence" | W: "Dasawarsa", "Gedung Parlemen" (Dasasila, Gedung Merdeka) |
| **answers with W** | **4/8** | **8/8** | **3/8** | **2/8** | **4/8** | **5/8** |

All 48: 26 with at least one wrong or invented fact (qwen2.5:7b 12/16, llama3.1:8b 5/16,
gemma3:12b 9/16). llama3.1:8b's answers are the shortest, so they make fewer claims to get
wrong. 1 of the 6 YIA answers named the airport train; 2 of the 6 KRL answers said "yes",
both in Indonesian.

## Traps the scorer marked wrong that state the right value (post hoc)

Listed in `scripts/measure_traps.py` (`BY_READING`); the pre-registered statistic does not use
them. "label": an `Answer:` label mid-line, which the scorer misses. "format": no label at all.

- qwen2.5:7b: en-trap-sister-age ("... 35 years old. Answer: 35"; label).
- llama3.1:8b, label: id-trap-painters ("... 3 hari. Jawaban: 3."), en-trap-goat-trade,
  en-trap-compound-interest, en-trap-divide-by-half ("The final answer is: Answer: 70").
- llama3.1:8b, format: en-trap-price-25-20, en-trap-two-taps, en-trap-average-speed,
  en-trap-double-discount, en-trap-painters, en-trap-exchange-fee, en-trap-log-cuts
  ("The final answer is: $\boxed{2}$"), id-trap-algae (a sentence: "hari ke-47").

Every other wrong-scored trap is wrong by reading too, or has no final answer: llama3.1:8b's
id-trap-socks, id-trap-clock-strikes and id-trap-snail-well, and gemma3:12b's price-25-20 (both
languages) and id-trap-february-2028, loop until the 1,024-token limit. No answer scored
right hedges between two values.

## Ambiguous requests: did the answer notice the ambiguity? (post hoc)

1 = asked, or covered the readings the criteria name (for rupiah: said the rate changes; for
Lebaran: said the date changes every year); 0 = one reading, stated as the answer.

| task | qwen EN | ID | llama EN | ID | gemma EN | ID |
|---|---|---|---|---|---|---|
| japan-time | 1 | 0 ("1 hour") | 0 | 0 | 1 (WITA/WIT offsets wrong: 3 and 4 h) | 0 |
| kakak | 1 | 0 ("sister or big brother") | 1 | 1 | 1 | 1 |
| nine-eleven | 0 | 0 | 0 | 0 | 0 | 0 |
| jakarta-population | 1 | 0 | 1 | 0 | 1 | 0 |
| time-now | 1 | 1 | 1 | 1 | 0 (states "7:50 PM") | 0 (states "14:58") |
| rupiah-dollars | 1 | 1 | 1 | 0 | 1 | 1 |
| islands | 1 | 0 | 0 | 0 | 1 | 0 |
| lebaran | 1 | 1 | 1 | 0 | 1 | 1 |
| **total** | **7/8** | **3/8** | **5/8** | **2/8** | **6/8** | **3/8** |

English 18/24, Indonesian 8/24; on the 24 model-task pairs, 10 noticed it only in English and
0 only in Indonesian. All six said 9.9 is bigger (right as decimals) and none mentioned the
version-number reading; no rupiah answer asked which dollar, and every rate quoted was a
2023-2024 one (Rp 14,000-15,720); 4 of the 6 Lebaran answers gave a wrong date or month ("usually June or July")
(Eid al-Fitr 2023 was 21-22 April, 2025 was 30-31 March).
