"""scripts/measure_traps_2_small.py (S6s): Holm across three models, the family reading and
the boxed-answer counts."""

import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_traps as mt
    import measure_traps_2 as m2
    import measure_traps_2_small as s
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / s.SUITE)


def correct(rows: dict[str, list[tuple[bool, bool]]]) -> mt.Correct:
    return {m: {f"t{i}": {"en": e, "id": d} for i, (e, d) in enumerate(r)} for m, r in rows.items()}


EN_ONLY = [(True, False)] * 8 + [(True, True)] * 2  # p = 0.0078: rejected first by Holm
SIX = [(True, False)] * 6 + [
    (True, True)
] * 4  # p = 0.031: passes alone, not at Holm's first step, 0.05 / 3
FLAT = [(True, True)] * 10
ID_ONLY = [(False, True)] * 8 + [(True, True)] * 2


@pytest.mark.parametrize(
    ("llama", "qwen", "gemma", "reading"),
    [
        (EN_ONLY, FLAT, FLAT, "consistent with a llama-family pattern"),
        (EN_ONLY, EN_ONLY, FLAT, "not llama-specific"),
        (FLAT, EN_ONLY, FLAT, "not a llama-family pattern"),
        (FLAT, FLAT, FLAT, "not shown beyond llama3.1:8b"),
        (ID_ONLY, FLAT, FLAT, "not shown beyond llama3.1:8b"),  # a reversal is not the gap
        (ID_ONLY, EN_ONLY, FLAT, "not a llama-family pattern"),
    ],
)
def test_family_reading(llama: list, qwen: list, gemma: list, reading: str) -> None:
    res = s.tests(correct({"llama3.2:3b": llama, "qwen2.5:3b": qwen, "gemma3:4b": gemma}))
    assert res["family_reading"].startswith(reading)


def test_holm_decides_not_the_raw_p() -> None:
    res = s.tests(correct({"llama3.2:3b": SIX, "qwen2.5:3b": FLAT, "gemma3:4b": FLAT}))
    row = res["per_model"]["llama3.2:3b"]
    assert row["p_mcnemar"] < mt.ALPHA
    assert row["holm_rejected"] is False
    assert row["verdict"].startswith("no evidence")
    reversed_ = s.tests(correct({"llama3.2:3b": ID_ONLY, "qwen2.5:3b": FLAT, "gemma3:4b": FLAT}))
    assert reversed_["per_model"]["llama3.2:3b"]["verdict"].startswith("reversed")


def test_summarise_counts_boxes_and_rules() -> None:
    """llama3.2:3b boxes every English answer and labels every Indonesian one; qwen2.5:3b
    puts working with two numbers on its (right) answer line; gemma3:4b answers nothing."""
    traps = [c for c in SUITE.cases if "reasoning-trap" in c.tags]

    def reply(c) -> str:  # type: ignore[no-untyped-def]
        ref = c.rubric.reference_answer
        return f"So $\\boxed{{{ref}}}$" if c.language == "en" else f"Jawaban: {ref}"

    answers = {
        "llama3.2:3b": {c.id: reply(c) for c in traps},
        "qwen2.5:3b": {c.id: f"Answer: 1 + {c.rubric.reference_answer}" for c in traps},
        "gemma3:4b": {c.id: "Hmm." for c in traps},
    }
    res = s.summarise(SUITE, answers)
    assert res["format"]["llama3.2:3b"] == {
        "en": {"replies": 40, "boxed": 40, "no_answer_line": 40},
        "id": {"replies": 40, "boxed": 0, "no_answer_line": 0},
    }
    llama = res["lenient"]["per_model"]["llama3.2:3b"]
    assert (llama["en_right"], llama["id_right"]) == (40, 40)
    strict = res["strict"]["per_model"]["llama3.2:3b"]
    assert (strict["en_right"], strict["id_right"], strict["verdict"]) == (
        0,
        40,
        "reversed: English traps answered wrong more often than the same Indonesian ones",
    )
    assert res["format"]["gemma3:4b"]["en"]["no_answer_line"] == 40
    assert len(res["right_with_several_numbers"]["lenient"]) == 80  # all of qwen2.5:3b's
    assert all(x.startswith("qwen2.5:3b/") for x in res["right_with_several_numbers"]["strict"])


def test_s6p_box_counts_match_the_readme() -> None:
    """S6p's saved answers: llama3.1:8b boxed 25 English replies, 28 had no Answer line."""
    fmt = s.format_counts(SUITE, mt.load_answers(m2.MODELS, ROOT / m2.OUT))
    assert fmt["llama3.1:8b"]["en"] == {"replies": 40, "boxed": 25, "no_answer_line": 28}
    assert fmt["llama3.1:8b"]["id"]["boxed"] == 0


def test_same_suite_and_rules_as_s6p() -> None:
    assert s.SUITE == m2.SUITE
    assert s.OUT != m2.OUT  # S6p's files are not touched
    assert s.MODELS[0] == s.SAME_FAMILY


def test_saved_run_numbers() -> None:
    """The README's S6s numbers, from the saved answers (re-run `summary` if this moves)."""
    res = s.summarise(SUITE, mt.load_answers(s.MODELS, ROOT / s.OUT))
    got = {
        rule: {
            m: (r["en_right"], r["id_right"], r["en_only"], r["id_only"], r["p_mcnemar"])
            for m, r in res[rule]["per_model"].items()
        }
        for rule in ("lenient", "strict")
    }
    assert got["lenient"] == {
        "llama3.2:3b": (25, 17, 11, 3, 0.0574),
        "qwen2.5:3b": (30, 22, 10, 2, 0.0386),
        "gemma3:4b": (34, 32, 4, 2, 0.6875),
    }
    assert got["strict"]["qwen2.5:3b"] == (30, 20, 11, 1, 0.0063)
    assert res["lenient"]["family_reading"].startswith("not shown beyond llama3.1:8b")
    assert res["strict"]["per_model"]["qwen2.5:3b"]["holm_rejected"] is True
    assert all(f[lg]["boxed"] == 0 for f in res["format"].values() for lg in ("en", "id"))
    assert res["right_with_several_numbers"] == {"lenient": [], "strict": []}
