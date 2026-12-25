"""Required and forbidden phrases."""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import ClassVar, Literal

from pydantic import Field, field_validator

from evalkit.checks.base import BaseCheck, CheckResult
from evalkit.text import fold_quotes

# Digits joined by dots or commas. One number if they are grouped thousands or have one
# decimal part; "31.12.2024", "3.1.4" and "24,25,26" are several numbers.
_DIGIT_RUN_RE = re.compile(r"(?<!\d)\d++(?:[.,]\d++)+")  # the lookbehind keeps it linear
_ONE_NUMBER_RE = re.compile(r"\d{1,3}([.,])\d{3}(?:\1\d{3})*(?:(?!\1)[.,]\d+)?|\d+[.,]\d+")


def _join_number(run: re.Match[str]) -> str:
    """Put "_" around the separators in one number, so that the whole-word rule covers it.

    "25.000" becomes "25_._000", where neither "25" nor "000" is a whole word. A zero
    decimal part gets it on the inside only: "25.000" is in "25.000,00", the same amount.
    """
    if not _ONE_NUMBER_RE.fullmatch(run[0]):
        return run[0]
    joined = re.sub(r"([.,])", r"_\1_", run[0])
    return re.sub(r"_([.,]_00?)$", r"\1", joined)


@lru_cache(maxsize=1024)
def _phrase_pattern(phrase: str, case_sensitive: bool, whole_word: bool) -> re.Pattern[str]:
    # Any run of whitespace in the phrase matches any run of whitespace in the
    # response, so a line break inside a phrase does not hide it.
    body = r"\s+".join(re.escape(part) for part in phrase.split())
    if whole_word:
        # Lookarounds instead of \b so phrases that start or end with
        # punctuation ("C++", "$5") still work.
        # The "_?" are for the marks of _join_number.
        body = re.sub(r"(?<=\d)(\\\.|,)(?=\d)", r"_?\1_?", body)
        body = rf"(?<!\w){body}(?!\w)"
    return re.compile(body, 0 if case_sensitive else re.IGNORECASE)


class _PhraseCheck(BaseCheck):
    phrases: list[str] = Field(min_length=1)
    case_sensitive: bool = False
    whole_word: bool = True
    """Match on word boundaries, so 'AI' does not match inside 'said'."""

    @field_validator("phrases")
    @classmethod
    def _non_blank(cls, phrases: list[str]) -> list[str]:
        cleaned = [p.strip() for p in phrases]
        if any(not p for p in cleaned):
            raise ValueError("phrases must not be blank")
        return cleaned

    def _present(self, response: str) -> list[str]:
        # Typographic quotes are folded on both sides, so "can't" matches "can’t".
        haystack = fold_quotes(unicodedata.normalize("NFKC", response))
        if self.whole_word:
            haystack = _DIGIT_RUN_RE.sub(_join_number, haystack)
        return [
            p
            for p in self.phrases
            if _phrase_pattern(
                fold_quotes(unicodedata.normalize("NFKC", p)), self.case_sensitive, self.whole_word
            ).search(haystack)
        ]


class RequiredPhrases(_PhraseCheck):
    """The response must contain all (or any) of the phrases."""

    type: Literal["required_phrases"] = "required_phrases"
    match: Literal["all", "any"] = "all"
    summary: ClassVar[str] = "Must contain all (or any) of the listed phrases."

    def check(self, response: str) -> CheckResult:
        present = self._present(response)
        missing = [p for p in self.phrases if p not in present]
        ok = not missing if self.match == "all" else bool(present)
        if ok:
            return self._pass(f"found {len(present)}/{len(self.phrases)} phrases", missing=missing)
        if self.match == "any":
            return self._fail(f"none of {self.phrases} found", missing=missing)
        return self._fail(f"missing {missing}", missing=missing)


class ForbiddenPhrases(_PhraseCheck):
    """The response must not contain any of the phrases."""

    type: Literal["forbidden_phrases"] = "forbidden_phrases"
    summary: ClassVar[str] = "Must not contain any of the listed phrases."

    def check(self, response: str) -> CheckResult:
        found = self._present(response)
        if found:
            return self._fail(f"contains forbidden {found}", found=found)
        return self._pass(f"none of {len(self.phrases)} forbidden phrases found", found=[])
