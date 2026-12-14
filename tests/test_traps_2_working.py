"""scripts/measure_traps_2_working.py (S6v): the one-sentence prompt change, the paired tests
against S6p's answers and the pre-registered reading."""

import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_traps as mt
    import measure_traps_2_working as w
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / w.SUITE)


def test_with_working_adds_one_sentence_and_nothing_else() -> None:
    new = w.with_working(SUITE)
    assert len(new.cases) == len(SUITE.cases) == 80
    for old, c in zip(SUITE.cases, new.cases, strict=True):
        sentence = w.WORKING[c.language] + " "
        assert c.prompt.count(sentence) == 1
        assert c.prompt.replace(sentence, "") == old.prompt
        assert c.prompt.index(sentence) < c.prompt.index(w.LEAD[c.language])
        assert c.model_dump(exclude={"prompt"}) == old.model_dump(exclude={"prompt"})
    assert SUITE.cases[0].prompt.count(w.WORKING["en"]) == 0  # the loaded suite is untouched


def test_with_working_refuses_a_prompt_without_the_format_sentence() -> None:
    bad = SUITE.model_copy(
        update={"cases": [SUITE.cases[0].model_copy(update={"prompt": "No format line."})]}
    )
    with pytest.raises(ValueError, match="answer-format"):
        w.with_working(bad)


def rows(pairs: list[tuple[bool, bool]]) -> dict[str, dict[str, bool]]:
    return {f"t{i}": {"en": e, "id": d} for i, (e, d) in enumerate(pairs)}


TT, TF, FT, FF = (True, True), (True, False), (False, True), (False, False)
BEFORE = rows([TF] * 10 + [TT] * 10)  # S6p-like: 10 tasks right only in English, 10 in both


@pytest.mark.parametrize(
    ("after", "before", "reading"),
    [
        (rows([TT] * 20), BEFORE, "closes"),  # ID 10 vs 0 gained, no gap left
        (rows([TT] * 8 + [TF] * 2 + [TT] * 10), BEFORE, "closes"),  # gap 0.10: at the margin
        (rows([TT] * 7 + [TF] * 3 + [TT] * 10), BEFORE, "narrows"),  # gap 0.15 not ruled out
        (rows([TT] * 12 + [TF] * 18 + [TT] * 10), rows([TF] * 30 + [TT] * 10), "narrows"),
        (rows([FT] * 12 + [TT] * 28), rows([FF] * 12 + [TT] * 28), "reverses"),
        (rows([TF] * 10 + [TT] * 30), rows([TT] * 40), "worse"),
        (BEFORE, BEFORE, "doesn't close"),
        (rows([FF] * 10 + [TT] * 10), BEFORE, "unclear"),  # EN fell, ID flat
        (rows([FT] * 10 + [TT] * 30), rows([TT] * 40), "English fell"),
    ],
)
def test_verdict(after: dict, before: dict, reading: str) -> None:
    res = w.tests({w.MODEL: after}, {w.MODEL: before})
    assert res["verdict"].startswith(reading)


def test_paired_counts_and_gap_change() -> None:
    after = rows([TT] * 6 + [TF] * 4 + [TT] * 9 + [FT])
    res = w.tests({w.MODEL: after}, {w.MODEL: BEFORE})
    idr = res["indonesian"]
    assert (idr["right_before"], idr["right_after"], idr["gained"], idr["lost"]) == (10, 16, 6, 0)
    assert idr["p_mcnemar"] == round(mt.mcnemar_p(6, 0), 4)
    assert (res["english"]["gained"], res["english"]["lost"]) == (0, 1)
    # EN - ID per task: 6 tasks +1 -> 0, and the last 0 -> -1: 7 tasks fell by 1
    assert res["gap_change"]["change"] == round(-7 / 20, 3)


def test_a_task_missing_a_case_is_dropped_from_every_paired_test() -> None:
    after = rows([TT] * 20)
    del after["t0"]["en"]
    res = w.tests({w.MODEL: after}, {w.MODEL: BEFORE})
    assert res["indonesian"]["tasks"] == res["english"]["tasks"] == res["gap_change"]["tasks"]
    assert res["indonesian"]["tasks"] == 19


def test_shape_counts_bare_replies_and_english_working() -> None:
    answers = {
        "en-trap-a": "Step 1\nStep 2\nStep 3\nAnswer: 3",
        "id-trap-a": "\nJawaban: 3\n",
        "id-trap-b": "First, the total is 3 and so\nthen\n4\nJawaban: 3",
        "id-trap-c": "Jadi jumlahnya adalah 3 dan\nmaka\n4\nJawaban: 3",
    }
    res = w.shape(answers)
    assert (res["en"]["bare"], res["en"]["median_lines"]) == (0, 4)
    assert (res["id"]["bare"], res["id"]["replies"]) == (1, 3)
    assert res["id"]["mostly_english_words"] == 1


def test_summarise_labelling_truncation_and_rerun() -> None:
    ref = {c.id: c.rubric.reference_answer for c in SUITE.cases}
    line = {"en": "Answer", "id": "Jawaban"}
    right = {i: f"{line[i[:2]]}: {ref[i]}" for i in ref}
    before = dict(right)
    before["id-trap-bus-lcm"] = "Tidak tahu."  # no answer found
    before["id-trap-tunnel"] = "Jawaban: 1"  # a wrong answer, labelled
    res = w.summarise(SUITE, right, before, rerun=before, truncated=["en-trap-tunnel"])
    assert res["lenient"]["indonesian"]["gained"] == 2
    assert res["labelling"]["gained_with_no_answer_before"] == 1
    assert res["labelling"]["answer_found_before"] == 39
    assert res["without_truncated_tasks"]["indonesian"]["tasks"] == 39
    assert res["rerun"]["identical_to_s6p"] == 80
    assert res["manipulation_failed"] is True  # every reply is one line
    assert res["reading"].startswith("the instruction did not produce the working")
    assert "may be the answer now being stated" not in res["reading"]  # 1 of 2: not most
    before["id-trap-tunnel"] = "Tidak tahu."
    res = w.summarise(SUITE, right, before)
    assert res["reading"].endswith("not better reasoning")
    assert "rerun" not in res
    assert res["indonesian_vs_s6p_by_reading"]["tasks"] == 40


def test_power_fixed_grows_with_the_gain() -> None:
    assert w.power_fixed(31, 0.1, sims=200) > w.power_fixed(20, 0.1, sims=200)
    with pytest.raises(ValueError, match="reachable"):
        w.power_fixed(41, 0.1)
