"""scripts/measure_traps_3.py (S6x): the new suite, the three prompt versions and the
registered tests (working against neutral in Indonesian; English against Indonesian, bare)."""

import re
import sys
from pathlib import Path

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_benchmark as mb
    import measure_traps as mt
    import measure_traps_2_neutral as n
    import measure_traps_2_working as w
    import measure_traps_3 as m3
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / m3.SUITE)


def test_suite_is_120_fresh_pairs_with_whole_number_references() -> None:
    by_id = {c.id: c for c in SUITE.cases}
    tasks = {mt.task_of(i) for i in by_id}
    assert len(tasks) == 120
    assert len(by_id) == len(SUITE.cases) == 240
    for t in tasks:
        en, id_ = by_id[f"en-{t}"], by_id[f"id-{t}"]
        assert (en.language, id_.language) == ("en", "id")
        assert en.rubric == id_.rubric
        assert en.tags == id_.tags
        assert en.tags[0] == "reasoning-trap"
        ref = en.rubric.reference_answer
        assert re.fullmatch(r"[1-9]\d*|0", ref), (t, ref)
        assert mb.is_correct(en, ref)
        assert mb.is_correct(id_, ref)
    old = {
        mt.task_of(c.id)
        for p in ("benchmark.yaml", "benchmark-traps.yaml", "benchmark-traps-2.yaml")
        for c in load_suite(ROOT / "examples/suites" / p).cases
    }
    assert not tasks & old


def test_arms_add_s6v_and_s6w_sentences_in_one_place() -> None:
    arms = m3.arms(SUITE)
    assert list(arms) == ["bare", "working", "neutral"]
    assert arms["bare"] is SUITE
    for old, wk, nt in zip(SUITE.cases, arms["working"].cases, arms["neutral"].cases, strict=True):
        lead = w.LEAD[old.language]
        assert wk.prompt == old.prompt.replace(lead, w.WORKING[old.language] + " " + lead)
        assert nt.prompt == old.prompt.replace(lead, n.NEUTRAL[old.language] + " " + lead)
        assert wk.model_dump(exclude={"prompt"}) == old.model_dump(exclude={"prompt"})


def answers(wrong: dict[str, str] | None = None) -> dict[str, str]:
    line = {"en": "Answer", "id": "Jawaban"}
    res = {c.id: f"{line[c.language]}: {c.rubric.reference_answer}" for c in SUITE.cases}
    return res | (wrong or {})


def test_summarise_registered_tests_and_qualifiers() -> None:
    ids = sorted({mt.task_of(c.id) for c in SUITE.cases})
    bare = answers({f"id-{t}": "Jawaban: -1" for t in ids[:30]})  # 30 Indonesian wrong
    neutral = answers({f"id-{t}": "Tidak tahu." for t in ids[:12]})  # 12 wrong, no answer
    stepped = {i: "1.\n2.\n3.\n" + t for i, t in answers({f"id-{ids[0]}": "x"}).items()}
    s6w = {"working": {"a": True, "b": False}, "neutral": {"a": False, "b": False}}
    res = m3.summarise(
        SUITE,
        {"bare": bare, "working": stepped, "neutral": neutral},
        truncated=[f"en-{ids[0]}"],
        tokens={"bare": 1},
        s6w=s6w,
    )
    row = res["lenient"]["indonesian_working_vs_neutral"]
    assert (row["tasks"], row["working_only"], row["neutral_only"]) == (120, 11, 0)
    assert res["lenient"]["verdict"] == "the working sentence beats a neutral one"
    assert res["reading"].startswith(res["lenient"]["verdict"] + " (working minus neutral 0.092")
    gap = res["lenient"]["gap_bare"]
    assert (gap["en_only"], gap["id_only"], gap["p_mcnemar"]) == (30, 0, 0.0)
    assert gap["verdict"].startswith("supported")
    assert res["gap_reading"].startswith(gap["verdict"] + " (English minus Indonesian 0.25")
    assert res["working_layout_failed"] is False  # every working reply has 4 lines
    assert res["neutral_changed_layout"] is False
    assert res["answer_found"]["counts"]["neutral"]["id"] == 108
    assert res["answer_found"]["reading"].startswith("the working sentence gets")
    assert res["without_truncated_tasks"]["indonesian_working_vs_neutral"]["tasks"] == 119
    assert res["pooled_with_s6w"]["tasks"] == 122
    assert res["pooled_with_s6w"]["working_only"] == 12
    assert res["input_tokens"] == {"bare": 1}
    assert res["replies_answering_the_thanks"]["neutral"] == {"en": 0, "id": 0}
    assert set(res["trap_answers"]) == {"bare", "working", "neutral"}
    ph = res["post_hoc"]
    assert (ph["working_only"], ph["working_only_with_no_answer_stated_with_neutral"]) == (11, 11)
    assert (ph["neutral_only"], ph["neutral_only_with_no_answer_stated_with_working"]) == (0, 0)
    assert ph["both_stated"]["tasks"] == 108
    assert ph["boxed_replies"]["bare"] == {"en": 0, "id": 0}
    assert "pooled_with_s6w" not in m3.summarise(
        SUITE, {"bare": bare, "working": bare, "neutral": stepped}
    )


def test_layout_qualifiers_and_a_tie() -> None:
    plain = answers()
    stepped = {i: "1.\n2.\n3.\n" + t for i, t in plain.items()}
    res = m3.summarise(SUITE, {"bare": plain, "working": plain, "neutral": stepped})
    assert res["lenient"]["verdict"].startswith("no evidence the working sentence does more")
    assert res["working_layout_failed"] is True
    assert res["neutral_changed_layout"] is True
    assert "did not get most Indonesian replies laid out" in res["reading"]
    assert res["reading"].endswith(
        "the neutral sentence also got most Indonesian replies laid out in steps"
    )
    assert res["lenient"]["gap_bare"]["verdict"].startswith("not supported")


def test_pooled_id_skips_tasks_without_both_replies() -> None:
    row = m3.pooled_id({"a": {"id": True}, "b": {"en": True}}, {"a": {"id": False}})
    assert (row["tasks"], row["working_only"], row["neutral_only"]) == (1, 1, 0)
    assert row["p_mcnemar"] == 1.0


def test_a_missing_case_drops_its_task_from_the_paired_tests_only() -> None:
    plain = answers()
    t = mt.task_of(SUITE.cases[0].id)
    no_en = {i: v for i, v in plain.items() if i != f"en-{t}"}
    res = m3.summarise(SUITE, {"bare": plain, "working": no_en, "neutral": plain})
    assert res["lenient"]["indonesian_working_vs_neutral"]["tasks"] == 119
    assert res["lenient"]["gap_bare"]["tasks"] == 120  # the bare arm has both cases
    assert res["answer_found"]["id_working_vs_neutral"]["tasks"] == 120  # per language


def test_working_layout_fails_at_exactly_half_bare() -> None:
    plain = answers()
    ids = sorted(i for i in plain if i.startswith("id-"))
    steps = "1.\n2.\n3.\n"
    half = {i: (steps + t if i in ids[:60] else t) for i, t in plain.items()}
    res = m3.summarise(SUITE, {"bare": plain, "working": half, "neutral": plain})
    assert res["shape"]["working"]["id"]["bare"] == 60
    assert res["working_layout_failed"] is True
    half[ids[60]] = steps + half[ids[60]]
    res = m3.summarise(SUITE, {"bare": plain, "working": half, "neutral": plain})
    assert res["working_layout_failed"] is False


def test_s6w_scores_reproduce_s6w_primary() -> None:
    s6w = m3.s6w_scores()
    assert len(s6w["working"]) == len(s6w["neutral"]) == 40
    row = m3.pooled_id(
        {t: {"id": r} for t, r in s6w["working"].items()},
        {t: {"id": r} for t, r in s6w["neutral"].items()},
    )
    assert (row["right_with_working"], row["right_with_neutral"]) == (22, 20)
    assert (row["working_only"], row["neutral_only"]) == (10, 8)


def test_by_reading_counts_only_the_listed_replies() -> None:
    wrong = {mt.task_of(c.id): {"en": False, "id": False} for c in SUITE.cases}
    row = m3.by_reading({"working": wrong, "neutral": {t: dict(v) for t, v in wrong.items()}})
    assert (row["working_only"], row["neutral_only"]) == (2, 6)
    assert row["tasks"] == 120
    assert not any(v["id"] for v in wrong.values())  # the input is not changed


def test_published_s6x_counts_from_the_saved_answers() -> None:
    answers = {k: mt.load_answers([m3.MODEL], ROOT / d)[m3.MODEL] for k, d in m3.OUT.items()}
    c = {k: w.correct(SUITE, v)[m3.MODEL] for k, v in answers.items()}
    row = n.versus(c["working"], c["neutral"], "id")
    assert (row["right_with_working"], row["right_with_neutral"]) == (58, 42)
    assert (row["working_only"], row["neutral_only"]) == (31, 15)
    gap = mt.trap_stats({m3.MODEL: c["bare"]})["per_model"][m3.MODEL]
    assert (gap["en_right"], gap["id_right"], gap["en_only"], gap["id_only"]) == (77, 44, 41, 8)
    assert m3.gap_format(SUITE, answers["bare"]) == {"en_only": 41, "no_id_answer_stated": 15}
    assert m3.by_reading(c)["p_mcnemar"] == round(mt.mcnemar_p(30, 18), 4)


def test_gap_decides_on_the_unrounded_p(monkeypatch) -> None:
    # trap_stats rounds p to 4 places (0.05 here); the verdict must use the exact value
    monkeypatch.setattr(m3.mt, "mcnemar_p", lambda a, b: 0.04996)
    row = m3.gap({"t1": {"en": True, "id": False}, "t2": {"en": True, "id": True}})
    assert row["p_mcnemar"] == 0.05
    assert row["verdict"].startswith("supported")
