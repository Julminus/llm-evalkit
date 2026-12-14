"""scripts/measure_traps_2_neutral.py (S6w): the neutral sentence, the paired test against
S6v's working arm and the pre-registered reading."""

import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_traps as mt
    import measure_traps_2_neutral as n
    import measure_traps_2_working as w
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / w.SUITE)


def test_neutral_adds_one_sentence_where_s6v_added_the_working() -> None:
    new, working = n.neutral(SUITE), w.with_working(SUITE)
    assert new.name.endswith("-neutral")
    assert working.name.endswith("-working")
    for old, c, wk in zip(SUITE.cases, new.cases, working.cases, strict=True):
        s = n.NEUTRAL[c.language] + " "
        assert c.prompt.count(s) == 1
        assert c.prompt.replace(s, "") == old.prompt
        assert c.prompt.replace(s, w.WORKING[c.language] + " ") == wk.prompt  # same place
        assert c.model_dump(exclude={"prompt"}) == old.model_dump(exclude={"prompt"})


def test_neutral_sentence_asks_for_nothing_about_working_or_format() -> None:
    words = {"step", "working", "answer", "line", "langkah", "jawaban", "baris", "cara"}
    for s in n.NEUTRAL.values():
        assert not words & set(s.lower().rstrip(".").split())


def rows(pairs: list[tuple[bool, bool]]) -> dict[str, dict[str, bool]]:
    return {f"t{i}": {"en": e, "id": d} for i, (e, d) in enumerate(pairs)}


TT, TF, FT, FF = (True, True), (True, False), (False, True), (False, False)
S6P = rows([TF] * 10 + [TT] * 10)


@pytest.mark.parametrize(
    ("working", "neutral", "reading"),
    [
        (rows([TT] * 20), S6P, "the working sentence beats"),  # 10 vs 0
        (S6P, rows([TT] * 20), "a neutral sentence beats"),
        (rows([TT] * 20), rows([TT] * 20), "no evidence the working sentence does more"),
        (rows([TT] * 3 + [TF] * 7 + [TT] * 10), S6P, "unclear"),  # 3 vs 0
        (S6P, rows([TT] * 3 + [TF] * 7 + [TT] * 10), "no evidence the working sentence does more"),
    ],
)
def test_verdict(working: dict, neutral: dict, reading: str) -> None:
    res = n.tests({n.MODEL: working}, {n.MODEL: neutral}, {n.MODEL: S6P})
    assert res["verdict"].startswith(reading)
    assert "verdict" not in res["neutral_vs_s6p"]


def test_primary_counts() -> None:
    working = rows([TT] * 6 + [TF] * 4 + [TT] * 9 + [FT])
    row = n.tests({n.MODEL: working}, {n.MODEL: S6P}, {n.MODEL: S6P})[
        "indonesian_working_vs_neutral"
    ]
    assert (row["right_with_working"], row["right_with_neutral"]) == (16, 10)
    assert (row["working_only"], row["neutral_only"]) == (6, 0)
    assert row["p_mcnemar"] == round(mt.mcnemar_p(6, 0), 4)


def test_summarise_found_truncation_rerun_and_layout() -> None:
    ref = {c.id: c.rubric.reference_answer for c in SUITE.cases}
    line = {"en": "Answer", "id": "Jawaban"}
    right = {i: f"{line[i[:2]]}: {ref[i]}" for i in ref}
    neutral = dict(right)
    neutral["id-trap-bus-lcm"] = "Tidak tahu."  # no answer found
    neutral["id-trap-tunnel"] = "Jawaban: 1"  # wrong, labelled
    res = n.summarise(
        SUITE,
        right,
        neutral,
        neutral,
        rerun=right,
        truncated=["en-trap-tunnel"],
        tokens={"neutral": 1},
    )
    row = res["lenient"]["indonesian_working_vs_neutral"]
    assert (row["working_only"], row["neutral_only"]) == (2, 0)
    assert res["answer_found"]["counts"]["neutral"]["id"] == 39
    assert res["answer_found"]["id_working_vs_neutral"]["a_only"] == 1
    assert res["without_truncated_tasks"]["indonesian_working_vs_neutral"]["tasks"] == 39
    assert res["rerun"]["identical_to_s6v"] == 80
    assert res["rerun"]["primary_against_rerun"] == row
    assert res["neutral_changed_layout"] is False  # every reply is one line: bare
    assert res["reading"].startswith(res["lenient"]["verdict"] + " (working minus neutral 0.05")
    assert "sensitive" not in res["reading"]
    assert res["answer_found"]["reading"].startswith("unclear")  # 1 vs 0
    assert res["replies_answering_the_thanks"]["neutral"] == {"en": 0, "id": 0}
    assert res["input_tokens"] == {"neutral": 1}
    res = n.summarise(SUITE, right, neutral, neutral, rerun=neutral)  # rerun ties neutral
    assert res["rerun"]["verdict_against_rerun"].startswith("no evidence")
    assert res["reading"].endswith(
        "(against the same-session rerun: " + res["rerun"]["verdict_against_rerun"] + ")"
    )
    thanked = {i: "Sama-sama! " + t if i.startswith("id-") else t for i, t in neutral.items()}
    res = n.summarise(SUITE, right, thanked, neutral)
    assert res["replies_answering_the_thanks"]["neutral"] == {"en": 0, "id": 40}
    stepped = {i: "Langkah 1\nLangkah 2\nLangkah 3\n" + t for i, t in neutral.items()}
    res = n.summarise(SUITE, right, stepped, neutral)
    assert res["neutral_changed_layout"] is True
    assert res["reading"].endswith("did not leave the layout as in S6p")
    assert "rerun" not in res


@pytest.mark.parametrize(
    ("a_only", "b_only", "found_a", "found_b", "reading"),
    [
        (10, 0, 37, 27, "the working sentence gets"),
        (0, 10, 27, 37, "a neutral sentence gets"),
        (2, 2, 37, 37, "no evidence the working sentence gets"),
        (3, 1, 37, 35, "unclear"),
    ],
)
def test_found_verdict(a_only: int, b_only: int, found_a: int, found_b: int, reading: str) -> None:
    row = {"a_only": a_only, "b_only": b_only, "found_a": found_a, "found_b": found_b}
    assert n.found_verdict(row).startswith(reading)


def test_power_vs_falls_as_neutral_nears_working() -> None:
    assert n.power_vs(10, 0.1, sims=200) > n.power_vs(19, 0.1, sims=200)
    with pytest.raises(ValueError, match="reachable"):
        n.power_vs(41, 0.1)
    assert n.power_vs(27, 0.1, sims=200, right=37) > n.power_vs(33, 0.1, sims=200, right=37)
