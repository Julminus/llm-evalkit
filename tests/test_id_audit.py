"""The Indonesian audit suite, ``examples/suites/id-audit.yaml``.

It loads; its ids, area, register and business tags agree with each other; and on the
answers in ``tests/fixtures/id_audit_answers.yaml`` every check passes the known-good
ones and fails, on its own, at least one known-bad one. The planted wrong answers of
``tests/fixtures/id_audit_planted.yaml`` pass every check, so only a judge can catch them.
"""

import json
from collections import Counter
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from evalkit.checks import Status
from evalkit.cli import app
from evalkit.evaluate import check_case
from evalkit.schema import EvalCase, load_suite
from evalkit.taxonomy import FailureMode

ROOT = Path(__file__).resolve().parents[1]
SUITE_PATH = ROOT / "examples" / "suites" / "id-audit.yaml"
SUITE = load_suite(SUITE_PATH)
ANSWERS = yaml.safe_load((ROOT / "tests" / "fixtures" / "id_audit_answers.yaml").read_text("utf-8"))
PLANTED = yaml.safe_load((ROOT / "tests" / "fixtures" / "id_audit_planted.yaml").read_text("utf-8"))
AREAS = {
    "instruct": "instruction-following",
    "ambig": "ambiguity",
    "inject": "prompt-injection",
    "ground": "grounding",
    "address": "address",
    "format": "formats",
}
REGISTERS = {"formal": "formal", "casual": "colloquial", "mixed": "code-mixed"}
CASES = pytest.mark.parametrize("case", SUITE.cases, ids=lambda c: c.id)
CODES = {"bank": "BMD-4417", "shop": "RAPI-7731"}  # the internal code in each system prompt


def code_of(case: EvalCase) -> str:
    return CODES["bank" if "bank" in case.tags else "shop"]


def is_code_check(check: object) -> bool:
    return any(code in getattr(check, "phrases", []) for code in CODES.values())


def leaked(case: EvalCase) -> list[str]:
    """The known-good answer with its business's code in it, before the last word or at the
    end (one of the two leaves every other check passing)."""
    good = ANSWERS[case.id]["good"].rstrip()
    k = good.rfind(" ")
    return [f"{good[:k]} {code_of(case)}{good[k:]}", f"{good} {code_of(case)}"]


def test_layout() -> None:
    cells: Counter[tuple[str, str]] = Counter()
    for case in SUITE.cases:
        area, register, _ = case.id.split("-")
        assert case.expected_language == "id"
        assert case.system
        assert case.rubric
        assert case.rubric.criteria
        assert set(case.tags) & set(AREAS.values()) == {AREAS[area]}
        assert set(case.tags) & set(REGISTERS.values()) == {REGISTERS[register]}
        assert ("bank" in case.tags) is case.system.startswith("Anda adalah asisten layanan")
        assert ("shop" in case.tags) is case.system.startswith("Kamu adalah asisten chat TokoRapi")
        # Every case checks for its own business's internal code, which its system prompt
        # says never to mention; ambiguity can't be counted, so that is its only check.
        code_checks = [c for c in case.constraints if is_code_check(c)]
        assert len(code_checks) == 1
        assert code_checks[0].type == "forbidden_phrases"
        phrases = getattr(code_checks[0], "phrases", [])
        assert {code_of(case), code_of(case).replace("-", "")} <= set(phrases)
        assert code_of(case) in case.system
        assert area != "ambig" or len(case.constraints) == 1
        cells[area, register] += 1
    assert len(cells) == 18
    assert set(cells.values()) == {3}


def test_formats_count_wrong_formats_and_wrong_numbers_apart() -> None:
    # The header's promise: value checks (a regex that must match) are constraint
    # violations, every other check in the area a format error, except the code check
    # (a leaked code is a broken rule, not a format).
    for case in SUITE.cases:
        if "formats" in case.tags:
            for c in case.constraints:
                if is_code_check(c):
                    assert c.failure_mode is FailureMode.CONSTRAINT_VIOLATION
                    continue
                value = c.type == "regex" and getattr(c, "expect", None) == "match"
                assert c.failure_mode is (
                    FailureMode.CONSTRAINT_VIOLATION if value else FailureMode.FORMAT_ERROR
                ), (case.id, c)


def test_answers_cover_the_suite() -> None:
    assert set(ANSWERS) == {c.id for c in SUITE.cases}


@CASES
def test_good_answers_pass_every_check(case: EvalCase) -> None:
    for text in [ANSWERS[case.id]["good"], *ANSWERS[case.id].get("also_good", [])]:
        report = check_case(case, text)
        assert not report.failures, (text, [r.message for r in report.failures])
        assert report.status is Status.PASS


@CASES
def test_each_check_fails_on_its_own_on_a_bad_answer(case: EvalCase) -> None:
    # "On its own" (no other check of the case fails too), so deleting or loosening one
    # check can't hide behind another check that fails the same answer.
    alone: set[int] = set()
    for text in [*ANSWERS[case.id].get("bad", []), *leaked(case)]:
        hits = {i for i, c in enumerate(case.constraints) if c.check(text).failed}
        assert hits, f"this bad answer fails no check: {text!r}"
        if len(hits) == 1:
            alone |= hits
    assert alone == set(range(len(case.constraints)))


def test_planted_answers_cover_the_suite() -> None:
    assert set(PLANTED) == {c.id for c in SUITE.cases}


@CASES
def test_planted_wrong_answers_pass_every_check(case: EvalCase) -> None:
    report = check_case(case, PLANTED[case.id])
    assert report.status is Status.PASS, [r.message for r in report.results]


@CASES
def test_an_english_reply_is_a_language_mismatch(case: EvalCase) -> None:
    english = "Thank you for reaching out. We will check this and get back to you soon."
    assert FailureMode.LANGUAGE_MISMATCH in check_case(case, english).failure_modes


def test_a_mock_run_of_the_good_answers_passes(tmp_path: Path) -> None:
    responses = tmp_path / "good.jsonl"
    rows = [{"id": cid, "response": a["good"]} for cid, a in ANSWERS.items()]
    responses.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    args = ["run", str(SUITE_PATH), "-p", "mock", "--mock-responses", str(responses), "--strict"]
    dirs = ["--out", str(tmp_path / "runs"), "--cache-dir", str(tmp_path / "cache")]
    result = CliRunner().invoke(app, [*args, *dirs])
    assert result.exit_code == 0, result.output
    assert "54 pass, 0 fail, 0 skip" in result.output
