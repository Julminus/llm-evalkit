"""scripts/measure_traps_2.py (S6p): the lenient answer rule and the pre-registered tests."""

import re
import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_traps as mt
    import measure_traps_2 as m2
    from measure_benchmark import final_answer, final_answer_lenient, is_correct
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / m2.SUITE)
TRAPS = [c for c in SUITE.cases if "reasoning-trap" in c.tags]


def test_suite_shape_and_fresh_tasks() -> None:
    """40 tasks, each asked in EN and ID; every reference passes both rules; no task repeats
    an S6o task name."""
    tasks: dict[str, set[str]] = {}
    for c in SUITE.cases:
        tasks.setdefault(mt.task_of(c.id), set()).add(c.language)
    assert len(tasks) == 40
    assert all(langs == {"en", "id"} for langs in tasks.values())
    assert len(TRAPS) == len(SUITE.cases) == 80
    suites = (mt.SUITE, mt.S6_SUITE)  # S6o's and S6's task names, "trap-" or not
    old = {
        mt.task_of(c.id).removeprefix("trap-") for s in suites for c in load_suite(ROOT / s).cases
    }
    assert not {t.removeprefix("trap-") for t in tasks} & old
    for c in TRAPS:
        assert c.rubric is not None
        assert c.rubric.reference_answer is not None
        tag = "Answer" if c.language == "en" else "Jawaban"
        reply = f"Working.\n{tag}: {c.rubric.reference_answer}"
        assert is_correct(c, final_answer(reply))
        assert is_correct(c, final_answer_lenient(reply))
    # an EN and its ID case share the reference: the same numbers
    by_task = {mt.task_of(c.id): c.rubric.reference_answer for c in TRAPS if c.language == "en"}
    assert all(c.rubric.reference_answer == by_task[mt.task_of(c.id)] for c in TRAPS)


@pytest.mark.parametrize(
    ("text", "strict", "lenient"),
    [
        ("Working.\nAnswer: 70", "70", "70"),
        ("The final answer is: Answer: 70", None, "70"),  # label mid-line
        ("... 3 hari. Jawaban: 3.", None, "3."),
        ("The final answer is: $\\boxed{2}$", None, "2"),  # no label: the last box
        ("$\\boxed{1}$ then $\\boxed{5}$", None, "5"),
        ("Answer: 4\nso \\boxed{9}", "4", "4"),  # a label beats a box
        ("Pada hari ke-47.", None, None),  # a plain sentence: still no answer
        ("The answer is 12", None, None),  # "answer is" is not a label
        ("Answer:\n\\boxed{5}", "", ""),  # documented shortcut: an empty label, no box fallback
    ],
)
def test_lenient_rule(text: str, strict: str | None, lenient: str | None) -> None:
    assert final_answer(text) == strict
    assert final_answer_lenient(text) == lenient


def test_lenient_on_s6o_saved_answers() -> None:
    """The rule decided on S6o's answers: it finds 12 of the 13 Claude read as right off the
    line (not the plain sentence), no other wrong-scored one, and loses no strict-right one."""
    answers = mt.load_answers(mt.MODELS, ROOT / mt.OUT)
    cases = {c.id: c for c in load_suite(ROOT / mt.SUITE).cases}
    gained, lost = set(), set()
    for m, texts in answers.items():
        for i, text in texts.items():
            if "reasoning-trap" not in cases[i].tags:
                continue
            strict = is_correct(cases[i], final_answer(text))
            lenient = is_correct(cases[i], final_answer_lenient(text))
            if lenient and not strict:
                gained.add((m, i))
            if strict and not lenient:
                lost.add((m, i))
    listed = {(m, i) for m, d in mt.BY_READING.items() for i in d}
    assert not lost
    assert gained == listed - {("llama3.1:8b", "id-trap-algae")}


def test_s6o_lenient_numbers() -> None:
    """The post hoc estimate the prereg's power uses: llama3.1:8b 20/30 vs 12/30, 8 flips to 0."""
    llama = m2.s6o_lenient()["per_model"]["llama3.1:8b"]
    assert (llama["en_right"], llama["id_right"], llama["en_only"], llama["id_only"]) == (
        20,
        12,
        8,
        0,
    )
    assert llama["p_mcnemar"] == round(2 / 256, 4)


def correct(rows: dict[str, list[tuple[bool, bool]]]) -> mt.Correct:
    return {m: {f"t{i}": {"en": e, "id": d} for i, (e, d) in enumerate(r)} for m, r in rows.items()}


def test_primary_tested_alone_secondaries_with_holm() -> None:
    # llama: 6 EN-only flips, p = 0.031 < 0.05 alone; qwen the same, but Holm over two
    # secondaries needs p < 0.025 first; gemma no flips
    six = [(True, False)] * 6 + [(True, True)] * 4
    res = m2.tests(
        correct({"llama3.1:8b": six, "qwen2.5:7b": six, "gemma3:12b": [(True, True)] * 10})
    )
    assert res["primary"]["verdict"].startswith("supported")
    assert res["primary"]["holm_rejected"] is None
    assert res["per_model"]["qwen2.5:7b"]["holm_rejected"] is False
    assert res["per_model"]["qwen2.5:7b"]["verdict"].startswith("supported")  # unadjusted
    assert res["per_model"]["gemma3:12b"]["verdict"].startswith("not supported")
    assert res["pooled"]["tasks"] == 10


def test_verdict_directions() -> None:
    assert m2.verdict(0, 6, 0.03).startswith("reversed")
    assert m2.verdict(6, 0, 0.05).startswith("not supported")  # p must be below alpha
    assert m2.verdict(3, 3, 1.0).startswith("not supported")


def test_summarise_end_to_end() -> None:
    """llama3.1:8b boxes its English answers (right only under the lenient rule) and gives
    no answer in Indonesian; the others answer every trap right on the line."""

    def line(c) -> str:  # type: ignore[no-untyped-def]
        tag = "Answer" if c.language == "en" else "Jawaban"
        return f"Working.\n{tag}: {c.rubric.reference_answer}"

    answers = {m: {c.id: line(c) for c in TRAPS} for m in m2.SECONDARY}
    answers[m2.PRIMARY] = {
        c.id: f"So $\\boxed{{{c.rubric.reference_answer}}}$" if c.language == "en" else "Hmm."
        for c in TRAPS
    }
    res = m2.summarise(SUITE, answers)
    assert res["lenient"]["primary"]["en_only"] == 40
    assert res["lenient"]["primary"]["verdict"].startswith("supported")
    assert res["strict"]["primary"]["en_right"] == 0
    assert res["strict"]["primary"]["verdict"].startswith("not supported")
    assert res["no_answer"]["strict"][m2.PRIMARY] == {"en": 40, "id": 40}
    assert res["no_answer"]["lenient"][m2.PRIMARY] == {"en": 0, "id": 40}
    assert res["lenient"]["per_model"]["gemma3:12b"]["en_right"] == 40
    row = res["trap_answers"][m2.PRIMARY]["en-trap-brick"]
    assert row == {
        "answer_lenient": "6",
        "answer_strict": None,
        "right_lenient": True,
        "right_strict": False,
    }
    # the post hoc reading adds the 4 listed Indonesian answers, here "Hmm." ones
    assert res["post_hoc_by_reading"]["primary"]["en_only"] == 36


def test_saved_run_numbers() -> None:
    """docs/studies.md's S6p numbers, from the saved answers (re-run `summary` if this moves)."""
    res = m2.summarise(SUITE, mt.load_answers(m2.MODELS, ROOT / m2.OUT))
    llama = res["lenient"]["primary"]
    assert (llama["en_right"], llama["id_right"], llama["en_only"], llama["id_only"]) == (
        31,
        16,
        16,
        1,
    )
    assert (llama["p_mcnemar"], llama["ci95"]) == (0.0003, [0.2, 0.55])
    assert llama["verdict"].startswith("supported")
    pooled = res["lenient"]["pooled"]
    assert (pooled["gap_en_minus_id"], pooled["ci95"], pooled["p_sign_flip"]) == (
        0.125,
        [0.042, 0.2],
        0.0074,
    )
    for m in m2.SECONDARY:
        assert res["lenient"]["per_model"][m]["holm_rejected"] is False
    strict = res["strict"]["primary"]
    assert (strict["en_right"], strict["id_right"], strict["p_mcnemar"]) == (9, 14, 0.2668)
    read = res["post_hoc_by_reading"]["primary"]
    assert (read["en_right"], read["id_right"], read["p_mcnemar"]) == (31, 20, 0.0034)


def test_by_reading_lists_only_lenient_misses_with_the_value_at_the_end() -> None:
    answers = mt.load_answers(m2.MODELS, ROOT / m2.OUT)
    cases = {c.id: c for c in SUITE.cases}
    for model, ids in m2.BY_READING.items():
        for i in ids:
            assert not is_correct(cases[i], final_answer_lenient(answers[model][i]))
            tail = answers[model][i].rstrip()[-40:]
            assert re.search(rf"\b{cases[i].rubric.reference_answer}\b", tail), (model, i, tail)


def test_answers_path_named_after_the_folder() -> None:
    assert mt.answers_path("llama3.1:8b").name == "benchmark-traps-llama3.1-8b.jsonl"  # S6o's
    assert mt.answers_path("llama3.1:8b", m2.OUT).name == "benchmark-traps-2-llama3.1-8b.jsonl"
