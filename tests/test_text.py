import pytest

from evalkit import text


class TestWords:
    @pytest.mark.parametrize(
        ("source", "expected"),
        [
            ("one two  three", 3),
            ("", 0),
            ("   \n\t ", 0),
            # Indonesian reduplication is one word, as Indonesian orthography counts it.
            ("Anak-anak bermain kupu-kupu", 3),
            ("don't stop", 2),
            ("Rp 50.000 or 1,250 or 3.14", 6),
            ("COVID-19 cases", 2),
            # Letters stuck to a grouped number: one word, as a reader counts it (S31).
            ("biaya Rp12.500 dan Rp7.500", 4),
            ("versi v2.0", 2),
            ("kalimat.123", 2),  # letters, then a dot: still two words
            # Models also write the hyphen as U+2011 (which NFKC makes U+2010).
            ("Anak\u2011anak bermain kupu\u2010kupu", 3),
            ("**bold** and _italic_", 3),
            ("Hello, world! Apa kabar?", 4),
        ],
    )
    def test_counts(self, source: str, expected: int) -> None:
        assert len(text.words(source)) == expected

    def test_numbers_with_separators_stay_whole(self) -> None:
        assert text.words("Harganya Rp 50.000.") == ["Harganya", "Rp", "50.000"]

    def test_fullwidth_characters_are_normalized(self) -> None:
        assert text.words("ＡＢＣ ｄｅｆ") == ["ABC", "def"]


class TestSentences:
    @pytest.mark.parametrize(
        ("source", "expected"),
        [
            ("One. Two! Three?", 3),
            ("No terminal punctuation", 1),
            ("", 0),
            ("Pi is about 3.14 here.", 1),
            ("Dr. Smith met Mr. Lee today.", 1),
            ("Kami membeli apel, jeruk, dll. untuk acara.", 1),
            # "etc."/"dll." end the sentence when a capitalized word follows.
            ("We bought apples, pears, etc. Then we left.", 2),
            ("Kami membeli apel, jeruk, dll. Lalu kami pulang.", 2),
            ("J. K. Rowling wrote it.", 1),
            ("The book is by J. K. Rowling. It sold well.", 2),
            ("H. Agus Salim lahir di Koto Gadang.", 1),
            # A lone letter after an ordinary word is an answer, not an initial.
            ("The correct answer is C. Photosynthesis needs light.", 2),
            ("Jawabannya B. Karena itu benar.", 2),
            ("Pilihan a. Lalu pilihan b.", 2),
            ("Jawaban: C. Karena itu benar.", 2),
            # A capital after a capitalised word ends the sentence too.
            ("The correct answer is Option C. It is the only one.", 2),
            ("Jawaban yang benar adalah Pilihan C. Karena itu tepat.", 2),
            ("Take Vitamin C. It helps.", 2),
            ("This was after World War I. The economy grew.", 2),
            ("Dia murid Kelas X. Dia rajin.", 2),
            # The documented cost of that rule: a lone middle initial splits.
            ("John F. Kennedy was president.", 2),
            # A line that is only an answer letter is a sentence, not a list marker.
            ("B. \nKarena itu benar.", 2),
            # "No." abbreviates only before a number; otherwise it is the answer word.
            ("No. The capital is Canberra.", 2),
            ("Lihat UU No. 27 Tahun 2022.", 1),
            ("Harganya Rp. 50.000 saja.", 1),
            # Indonesian abbreviations in customer-service replies (S31).
            ("COD untuk pesanan maks. Rp2.000.000 saja.", 1),
            ("Pengiriman maks. 3 hari kerja.", 1),
            ("Bayar maks. pukul 15.00 WIB, maks. tujuh hari, maks. (Rp150.000).", 1),
            ("Kuota COD sudah maks. Silakan pakai transfer.", 2),
            ("Dana kembali (s.d. Rp2.000.000) dlm. 1-3 hari kerja.", 1),
            ("Cek dlm. Pesanan Saya ya.", 1),
            ("COD untuk pesanan maks. RP2.000.000 saja.", 1),
            ("Biaya, materai, dll. Rp 10.000 untuk ongkir.", 1),
            ("COD untuk pesanan maks. Rp  **2.000.000** saja.", 1),
            ("Kami menyediakan buku, alat tulis, dll. RPP bisa diunduh di situs.", 2),
            ("We support REST, gRPC, etc. RPC timeouts are 30 seconds.", 2),
            # The cost of that rule: "dlm." at the end of a sentence doesn't end it.
            ("Sudah termasuk di dlm. Harga di atas sudah final.", 1),
            ("Layanan Senin s.d. Jumat. Libur hari Sabtu.", 2),
            ("Transfer ke rekening a.n. Admin Rapi. Jangan ya.", 2),
            # "No." and "Rp." before a word that starts with "Rp" still end a sentence.
            ("Answer: No. RPG games are fine.", 2),
            ("The answer is no. Rp is the currency.", 2),
            ("Wait... what?", 2),
            ('He said "stop." Then he left.', 2),
            ("Is it? (Yes.) Good.", 3),
            # Bold or italics around a sentence don't hide its end...
            ("**Halo dunia.** Ini kalimat kedua.", 2),
            ("*Satu.* __Dua!__ Tiga.", 3),
            ("Jawaban: **C.** Karena itu benar.", 2),
            # ...nor an abbreviation, nor the capital or number after one.
            ("**Dr. Budi** datang.", 1),
            ("**Dr.** Budi datang.", 1),
            ("Lihat UU No. **27** Tahun 2022.", 1),
            ("We bought apples, pears, etc. **Then** we left.", 2),
            # A list number after another marker, or in bold, is still a marker.
            ("### 1. Persiapan bahan", 1),
            ("**1. Persiapan bahan**", 1),
            ("**1.** Siapkan bahan.", 1),
            ("> 2. Campur gula.", 1),
            ("- a. Jakarta", 1),
            # A number alone on its line is the answer, trailing space or not.
            ("42. ", 1),
            ("The shop opens at 9 a.m. on weekdays.", 1),
            ("The shop opens at 9 a.m. Then it gets busy.", 2),
            ("The U.S. economy grew.", 1),
        ],
    )
    def test_counts(self, source: str, expected: int) -> None:
        assert len(text.sentences(source)) == expected

    def test_each_line_is_a_sentence(self) -> None:
        source = "# Title\n- first item\n- second item\n\n1. numbered item"
        assert text.sentences(source) == ["Title", "first item", "second item", "numbered item"]

    def test_list_marker_number_is_not_a_sentence(self) -> None:
        assert text.sentences("1. Satu.\n2. Dua.") == ["Satu.", "Dua."]

    @pytest.mark.parametrize(
        "source",
        [
            "a. Jakarta\nb. Bandung\nc. Surabaya",
            "A) Jakarta\nB) Bandung\nC) Surabaya",
            "i. Jakarta\nii. Bandung\niii. Surabaya",
            "I. Jakarta\nII. Bandung\nIV. Surabaya",
        ],
    )
    def test_lettered_and_roman_list_markers_are_not_sentences(self, source: str) -> None:
        assert text.sentences(source) == ["Jakarta", "Bandung", "Surabaya"]

    def test_code_and_urls_are_ignored(self) -> None:
        source = "Run this.\n```python\nprint('x. y. z.')\n```\nSee https://example.com/a.b. Done."
        assert text.sentences(source) == ["Run this.", "See url.", "Done."]

    def test_line_starting_with_a_dot(self) -> None:
        assert text.sentences(". Hello.") == ["Hello."]

    def test_rules_and_punctuation_only_lines_are_dropped(self) -> None:
        assert text.sentences("Intro.\n---\n...\nOutro.") == ["Intro.", "Outro."]


class TestParagraphs:
    def test_blank_lines_separate_paragraphs(self) -> None:
        assert len(text.paragraphs("A b c.\n\nD e f.\n   \nG h.")) == 3

    def test_single_newlines_do_not(self) -> None:
        assert len(text.paragraphs("line one\nline two\n- item")) == 1

    def test_empty(self) -> None:
        assert text.paragraphs("  \n\n ") == []


def test_normalize_collapses_whitespace() -> None:
    assert text.normalize("  a\n\tb   c ") == "a b c"


def test_fold_quotes_maps_typographic_quotes_to_ascii() -> None:
    assert text.fold_quotes("don’t ‘a’ “b”") == "don't 'a' \"b\""
    assert text.fold_quotes("anak\u2011anak, kupu\u2010kupu") == "anak-anak, kupu-kupu"


def test_strip_code_removes_fences_inline_code_and_urls() -> None:
    stripped = text.strip_code("Use `pip`.\n~~~\ncode here\n~~~\nwww.example.com end")
    assert "pip" not in stripped
    assert "code here" not in stripped
    assert "example" not in stripped
    assert stripped.startswith("Use code.")
    assert stripped.endswith("url end")


@pytest.mark.parametrize("response", ["\n" * 50_000, "```\nx\n```" + "\n" * 50_000 + "y"])
def test_many_blank_lines_are_quick(response: str) -> None:
    # Found in the S6q audit: the fence pattern took 6 s here (quadratic in blank lines).
    import time

    start = time.perf_counter()
    found = text.sentences(response)
    assert time.perf_counter() - start < 0.5
    assert found == ([] if response.startswith("\n") else ["y"])


def test_a_fence_after_a_carriage_return_line_is_still_code() -> None:
    # The old "\s*" took any whitespace before a fence; the new pattern does too, short of "\n".
    assert text.strip_code("a\n\r```\nb\n```") == "a\n\n"
