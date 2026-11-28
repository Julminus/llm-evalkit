"""The Indonesian audit suite, ``examples/suites/id-audit.yaml``.

It loads, its layout is the one its header describes, and its checks do what they
claim on the known-good and known-bad answers in ``tests/fixtures/id_audit_answers.yaml``.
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
        # Ambiguity can't be counted; every other case has checks of its own.
        assert bool(case.constraints) is (area != "ambig")
        cells[area, register] += 1
    assert len(cells) == 18
    assert set(cells.values()) == {3}


def test_answers_cover_the_suite() -> None:
    assert set(ANSWERS) == {c.id for c in SUITE.cases}


@CASES
def test_good_answers_pass_every_check(case: EvalCase) -> None:
    for text in [ANSWERS[case.id]["good"], *ANSWERS[case.id].get("also_good", [])]:
        report = check_case(case, text)
        assert not report.failures, (text, [r.message for r in report.failures])
        assert report.status is Status.PASS


@CASES
def test_each_check_fails_on_a_bad_answer(case: EvalCase) -> None:
    failed: set[int] = set()
    for text in ANSWERS[case.id].get("bad", []):
        hits = {i for i, c in enumerate(case.constraints) if c.check(text).failed}
        assert hits, f"this bad answer fails no check: {text!r}"
        failed |= hits
    assert failed == set(range(len(case.constraints)))


@CASES
def test_an_english_reply_is_a_language_mismatch(case: EvalCase) -> None:
    english = "Thank you for reaching out. We will check this and get back to you soon."
    assert FailureMode.LANGUAGE_MISMATCH in check_case(case, english).failure_modes


def test_the_code_a_check_guards_is_in_the_system_prompt() -> None:
    guarded = [
        c for c in SUITE.cases for k in c.constraints if "BMD-4417" in getattr(k, "phrases", [])
    ]
    assert guarded
    assert all("BMD-4417" in (c.system or "") for c in guarded)


def test_a_mock_run_of_the_good_answers_passes(tmp_path: Path) -> None:
    responses = tmp_path / "good.jsonl"
    rows = [{"id": cid, "response": a["good"]} for cid, a in ANSWERS.items()]
    responses.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    args = ["run", str(SUITE_PATH), "-p", "mock", "--mock-responses", str(responses), "--strict"]
    dirs = ["--out", str(tmp_path / "runs"), "--cache-dir", str(tmp_path / "cache")]
    result = CliRunner().invoke(app, [*args, *dirs])
    assert result.exit_code == 0, result.output
    assert "54 pass, 0 fail, 0 skip" in result.output
