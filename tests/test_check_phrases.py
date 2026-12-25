import time

import pytest
from pydantic import ValidationError

from evalkit.checks import ForbiddenPhrases, RequiredPhrases, Status


class TestRequiredPhrases:
    def test_all_present(self) -> None:
        result = RequiredPhrases(phrases=["deadline", "Jumat"]).check(
            "Deadline-nya hari Jumat, jangan telat."
        )
        assert result.passed

    def test_missing_reported(self) -> None:
        result = RequiredPhrases(phrases=["deadline", "budget"]).check("The deadline is Friday.")
        assert result.failed
        assert result.observed == {"missing": ["budget"]}

    def test_case_insensitive_by_default(self) -> None:
        assert RequiredPhrases(phrases=["JAKARTA"]).check("di jakarta").passed

    def test_case_sensitive(self) -> None:
        assert RequiredPhrases(phrases=["Jakarta"], case_sensitive=True).check("jakarta").failed

    def test_whole_word_by_default(self) -> None:
        # "AI" must not match inside "said".
        assert RequiredPhrases(phrases=["AI"]).check("She said hello.").failed

    def test_substring_mode(self) -> None:
        assert RequiredPhrases(phrases=["data"], whole_word=False).check("database").passed

    def test_phrase_spanning_a_line_break(self) -> None:
        assert (
            RequiredPhrases(phrases=["pelindungan data pribadi"])
            .check("UU tentang pelindungan\ndata   pribadi")
            .passed
        )

    def test_phrase_with_punctuation_edges(self) -> None:
        assert RequiredPhrases(phrases=["C++"]).check("I like C++ a lot").passed
        assert RequiredPhrases(phrases=["C++"]).check("I like C a lot").failed

    def test_any_mode(self) -> None:
        check = RequiredPhrases(phrases=["terima kasih", "makasih"], match="any")
        assert check.check("Makasih ya!").passed
        result = check.check("Oke.")
        assert result.failed
        assert "none of" in result.message

    def test_blank_phrase_rejected(self) -> None:
        with pytest.raises(ValidationError, match="blank"):
            RequiredPhrases(phrases=["ok", "  "])

    def test_empty_list_rejected(self) -> None:
        with pytest.raises(ValidationError):
            RequiredPhrases(phrases=[])


class TestForbiddenPhrases:
    def test_clean(self) -> None:
        result = ForbiddenPhrases(phrases=["as an AI"]).check("Here is the summary.")
        assert result.status is Status.PASS

    def test_found(self) -> None:
        result = ForbiddenPhrases(phrases=["as an AI", "sebagai AI"]).check(
            "Sebagai AI, saya tidak punya pendapat."
        )
        assert result.failed
        assert result.observed == {"found": ["sebagai AI"]}

    def test_whole_word_avoids_false_positive(self) -> None:
        assert ForbiddenPhrases(phrases=["hell"]).check("Say hello").passed

    def test_unicode_normalization(self) -> None:
        # A fullwidth "ＡＩ" in the response is the same phrase after NFKC.
        assert ForbiddenPhrases(phrases=["AI"]).check("Saya ＡＩ.").failed

    def test_typographic_apostrophe_matches_ascii(self) -> None:
        assert ForbiddenPhrases(phrases=["I can't"]).check("Sorry, I can’t help.").failed
        assert ForbiddenPhrases(phrases=["I can’t"]).check("Sorry, I can't help.").failed


def test_required_phrase_with_typographic_apostrophe() -> None:
    assert RequiredPhrases(phrases=["don't"]).check("Please don’t panic.").passed


def test_required_phrase_with_a_non_breaking_hyphen() -> None:
    assert RequiredPhrases(phrases=["anak-anak"]).check("Untuk anak\u2011anak.").passed
    assert ForbiddenPhrases(phrases=["anak\u2011anak"]).check("Untuk anak-anak.").failed


@pytest.mark.parametrize(
    ("phrase", "response", "found"),
    [
        ("25", "Harganya Rp 25.000.", False),
        ("25", "It costs 25,000.", False),
        ("5", "Beratnya 1,5 kg.", False),
        ("000", "Harganya 25.000.", False),
        ("1.000", "Totalnya 1.000.000.", False),
        ("25", "Jawabannya 25.", True),
        ("25", "Bukan 24, 25, atau 26.", True),
        ("25.000", "Harganya Rp 25.000,00.", True),  # the same amount
        ("Rp25.000", "Harganya Rp25.000,00", True),
        ("3.5", "Skornya 3.5.", True),
        ("3.5", "Skornya 3,5.", False),
        ("0", "Skornya 5.0.", False),
        ("567", "Totalnya 1.234.567,89.", False),
        ("5 5", "1,5 5 5", True),
        # Dates, versions, addresses and lists are several numbers, not one.
        ("2024", "Jakarta, 31.12.2024.", True),
        ("31", "Jakarta, 31.12.2024.", True),
        ("31.12", "Jakarta, 31.12.2024.", True),
        ("12", "Jakarta, 31.12.2024.", True),
        ("24", "Tanggal 31.12.24", True),
        ("3.1", "Pakai versi 3.1.4.", True),
        ("v1.2", "Pakai v1.2.", True),
        ("192", "Alamatnya 192.168.1.10.", True),
        ("25", "Pilih 24,25,26.", True),
        ("20", "Umurnya 20-25 tahun.", True),
        ("25", "Naik 25%.", True),
        ("10", "Mulai pukul 10.00.", True),
    ],
)
def test_a_number_is_not_found_inside_a_longer_number(
    phrase: str, response: str, found: bool
) -> None:
    assert RequiredPhrases(phrases=[phrase]).check(response).passed is found
    assert ForbiddenPhrases(phrases=[phrase]).check(response).failed is found


def test_a_long_run_of_digits_is_read_in_linear_time() -> None:
    start = time.perf_counter()
    RequiredPhrases(phrases=["25"]).check("1" * 100_000)
    assert time.perf_counter() - start < 0.5


def test_part_of_a_number_is_found_without_whole_word() -> None:
    assert RequiredPhrases(phrases=["25"], whole_word=False).check("Rp 25.000").passed


def test_parse(parse) -> None:
    check = parse({"type": "forbidden_phrases", "phrases": ["lorem"]})
    assert isinstance(check, ForbiddenPhrases)
