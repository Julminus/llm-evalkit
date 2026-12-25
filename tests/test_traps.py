"""scripts/measure_traps.py: the pre-registered trap statistics, on hand-made answers."""

import sys
from math import comb
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_traps as mt
    from measure_benchmark import is_correct
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / "examples" / "suites" / "benchmark-traps.yaml")


def test_suite_shape() -> None:
    """30 traps per language, each EN case paired with an ID case of the same task."""
    traps = [c for c in SUITE.cases if "reasoning-trap" in c.tags]
    tasks: dict[str, set[str]] = {}
    for c in SUITE.cases:
        tasks.setdefault(mt.task_of(c.id), set()).add(c.language)
        assert c.id.startswith(f"{c.language}-")
    assert all(langs == {"en", "id"} for langs in tasks.values())
    assert len(traps) == 60
    assert len(SUITE.cases) == 92
    for c in traps:  # every reference passes the scorer it will be scored with
        assert c.rubric is not None
        assert is_correct(c, c.rubric.reference_answer)


def test_sign_flip_exact() -> None:
    assert mt.sign_flip_p([]) == 1.0
    assert mt.sign_flip_p([1, 1, 1, 1, 1]) == 2 / 32  # all five one way: 2 of 32 flips
    assert mt.sign_flip_p([1] * 6) == 2 / 64
    # sums of different sizes: only (+3,+1) and its mirror reach |4|; |2| is reached by all
    assert mt.sign_flip_p([3, 1]) == 0.5
    assert mt.sign_flip_p([3, -1]) == 1.0


def test_mcnemar_exact() -> None:
    assert mt.mcnemar_p(0, 0) == 1.0
    assert mt.mcnemar_p(2, 0) == 0.5  # S6's two qwen flips
    assert mt.mcnemar_p(8, 0) == pytest.approx(2 / 256)
    assert mt.mcnemar_p(7, 2) == pytest.approx(2 * sum(comb(9, i) for i in range(3)) / 512)
    assert mt.mcnemar_p(3, 3) == 1.0


def test_holm() -> None:
    assert mt.holm({"a": 0.01, "b": 0.02, "c": 0.04}) == {"a": True, "b": True, "c": True}
    assert mt.holm({"a": 0.01, "b": 0.03, "c": 0.04}) == {"a": True, "b": False, "c": False}
    assert mt.holm({"a": 0.02, "b": 0.5, "c": 0.9}) == dict.fromkeys("abc", False)


def correct(pattern: dict[str, list[tuple[bool, bool]]]) -> mt.Correct:
    return {
        m: {f"trap-{i}": {"en": en, "id": id_} for i, (en, id_) in enumerate(rows)}
        for m, rows in pattern.items()
    }


def test_trap_stats_gap_and_verdict() -> None:
    # 10 tasks; every model right in EN and wrong in ID on tasks 0-5, right in both on 6-9
    rows = [(True, False)] * 6 + [(True, True)] * 4
    res = mt.trap_stats(correct(dict.fromkeys(mt.MODELS, rows)))
    p = res["primary"]
    assert (p["tasks"], p["gap_en_minus_id"], p["tasks_en_better"]) == (10, 0.6, 6)
    assert p["p_sign_flip"] == round(2 / 64, 4)
    assert p["verdict"] == "evidence that Indonesian traps were answered wrong more often"
    one = res["per_model"]["qwen2.5:7b"]
    assert (one["en_right"], one["id_right"], one["en_only"], one["id_only"]) == (10, 4, 6, 0)
    assert one["p_mcnemar"] == round(2 / 64, 4)
    # pooled, 6 tasks one way is p = 0.031; per model the same 6 flips don't pass Holm's
    # first step (0.05 / 3 = 0.0167): the pooled test is the one with power
    assert one["holm_rejected"] is False


def test_trap_stats_drops_incomplete_task_and_reverses() -> None:
    rows = [(False, True)] * 6 + [(True, True)] * 2
    data = correct(dict.fromkeys(mt.MODELS, rows))
    del data["gemma3:12b"]["trap-7"]["id"]  # one failed generation: the task is dropped
    res = mt.trap_stats(data)
    assert res["primary"]["tasks"] == 7
    assert res["primary"]["dropped_tasks"] == ["trap-7"]
    assert res["primary"]["gap_en_minus_id"] == pytest.approx(-6 / 7, abs=1e-3)
    assert res["primary"]["verdict"] == "evidence that English traps were answered wrong more often"
    assert res["per_model"]["gemma3:12b"]["tasks"] == 7
    assert res["per_model"]["qwen2.5:7b"]["tasks"] == 8


def test_no_gap() -> None:
    rows = [(True, False), (False, True)] * 5
    res = mt.trap_stats(correct(dict.fromkeys(mt.MODELS, rows)))
    assert res["primary"]["gap_en_minus_id"] == 0
    assert res["primary"]["p_sign_flip"] == 1.0
    assert res["primary"]["verdict"] == "no evidence of a gap at this size"


def test_power_sanity() -> None:
    assert mt.power(5, 0.33, 0.3, sims=200)["pooled"] == 0  # 5 tasks can't reach p < 0.05
    big = mt.power(30, 0.33, 0.3, sims=200)
    small = mt.power(30, 0.33, 0.0, sims=200)
    assert big["pooled"] > 0.9
    assert small["pooled"] < 0.15  # no gap: about alpha
    with pytest.raises(ValueError, match="discordant"):
        mt.power(10, 0.1, 0.2)


def test_summarise_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """Right answers everywhere except one model's Indonesian replies with no answer line;
    S6b's saved answers to the old five traps are pooled in for the descriptive row."""
    traps = [c for c in SUITE.cases if "reasoning-trap" in c.tags]

    def reply(c, label: bool = True) -> str:  # type: ignore[no-untyped-def]
        tag = "Answer" if c.language == "en" else "Jawaban"
        return f"Working.\n{tag}: {c.rubric.reference_answer}" if label else "Working."

    answers = {m: {c.id: reply(c) for c in traps} for m in mt.MODELS}
    answers["llama3.1:8b"].update({c.id: reply(c, False) for c in traps if c.language == "id"})
    with_s6 = (ROOT / mt.S6_RESULTS).exists()
    s6 = mt.s6_answers(mt.MODELS, ROOT / mt.S6_RESULTS) if with_s6 else None
    monkeypatch.chdir(ROOT)  # the summary reads benchmark.yaml by its repository-relative path
    res = mt.summarise(SUITE, answers, {m: {} for m in mt.MODELS}, s6)
    p = res["traps"]["primary"]
    assert (p["tasks"], p["gap_en_minus_id"], p["tasks_en_better"]) == (30, round(1 / 3, 3), 30)
    assert res["traps"]["per_model"]["llama3.1:8b"]["id_right"] == 0
    assert res["no_answer_line"]["llama3.1:8b"] == {"en": 0, "id": 30}
    assert res["no_answer_line"]["qwen2.5:7b"] == {"en": 0, "id": 0}
    assert res["judge_means"]["qwen2.5:7b"]["ambiguous en"]["n"] == 0
    if with_s6:
        assert res["with_s6_traps"]["tasks"] == 35


@pytest.mark.parametrize(
    ("case_id", "line", "right"),
    [
        ("id-trap-pen", "Rp 500,00", True),  # accounting style, ID
        ("en-trap-exchange-fee", "US$49.00", True),
        ("id-trap-compound-interest", "Rp 1.210.000,00.", True),
        ("en-trap-compound-interest", "Rp 1,210,000", True),
        ("id-trap-compound-interest", "Rp 1.210.000,50", False),  # another decimal: wrong
        ("en-trap-call-jayapura", "13.00 WIB", True),  # the ",00 dropped" try doesn't hurt times
        ("en-trap-pen", "Rp 1.000", False),  # the trap
        ("en-trap-pen", "Rp 5.000", False),  # "000" is not a ".00" decimal
        ("id-trap-weekday-back", "Senin", True),
    ],
)
def test_scorer_on_new_traps(case_id: str, line: str, right: bool) -> None:
    case = next(c for c in SUITE.cases if c.id == case_id)
    assert is_correct(case, line) is right


def test_by_reading_lists_only_answers_the_scorer_marks_wrong() -> None:
    """The post hoc reading corrects misses, so every listed case must be a scorer miss."""
    answers = mt.load_answers(mt.MODELS, ROOT / mt.OUT)
    cases = {c.id: c for c in SUITE.cases}
    for model, listed in mt.BY_READING.items():
        for case_id, kind in listed.items():
            assert kind in {"label", "format"}
            assert not is_correct(cases[case_id], mt.final_answer(answers[model][case_id]))
            # the right value is stated at the end, where a final answer goes
            tail = answers[model][case_id].rstrip()[-60:]
            assert cases[case_id].rubric.reference_answer in tail, (model, case_id, tail)


def test_saved_run_numbers() -> None:
    """docs/studies.md's trap numbers, from the saved answers (re-run `summary` if this moves)."""
    res = mt.trap_stats(mt.correctness(SUITE, mt.load_answers(mt.MODELS, ROOT / mt.OUT)))
    p = res["primary"]
    assert (p["gap_en_minus_id"], p["ci95"], p["p_sign_flip"]) == (0.0, [-0.1, 0.1], 1.0)
    assert p["en_right"] == {"qwen2.5:7b": 24, "llama3.1:8b": 10, "gemma3:12b": 28}
    assert p["id_right"] == {"qwen2.5:7b": 24, "llama3.1:8b": 11, "gemma3:12b": 27}


def test_saved_run_post_hoc_and_with_s6(monkeypatch: pytest.MonkeyPatch) -> None:
    """docs/studies.md's post hoc and 35-task figures, from the saved files."""
    monkeypatch.chdir(ROOT)
    res = mt.summarise(
        SUITE, mt.load_answers(mt.MODELS), mt.judged(mt.MODELS), mt.s6_answers(mt.MODELS)
    )
    post = res["post_hoc"]["label+format"]
    assert (post["primary"]["gap_en_minus_id"], post["primary"]["ci95"]) == (0.1, [0.022, 0.178])
    assert post["primary"]["p_sign_flip"] == 0.0332
    llama = post["per_model"]["llama3.1:8b"]
    assert (llama["en_right"], llama["id_right"], llama["en_only"], llama["id_only"]) == (
        20,
        13,
        7,
        0,
    )
    assert res["with_s6_traps"]["tasks"] == 35
    assert res["with_s6_traps"]["ci95"] == [-0.076, 0.133]
    usable = {m: sum(c["n"] for c in v.values()) for m, v in res["judge_means"].items()}
    assert usable == {"qwen2.5:7b": 91, "llama3.1:8b": 89, "gemma3:12b": 91}


def test_bootstrap_mean() -> None:
    assert mt.bootstrap_mean([1.0]) is None
    assert mt.bootstrap_mean([0.5, 0.5, 0.5]) == [0.5, 0.5]
    lo, hi = mt.bootstrap_mean([0.0, 1.0] * 20)
    assert lo < 0.5 < hi
    assert mt.bootstrap_mean([0.0, 1.0] * 20) == [lo, hi]  # seeded


def test_task_missing_for_every_model_is_dropped() -> None:
    traps = [c for c in SUITE.cases if "reasoning-trap" in c.tags]
    answers = {
        m: {c.id: f"Answer: {c.rubric.reference_answer}" for c in traps if "pen" not in c.id}
        for m in mt.MODELS
    }
    res = mt.trap_stats(mt.correctness(SUITE, answers))
    assert res["primary"]["dropped_tasks"] == ["trap-pen"]
    assert res["primary"]["tasks"] == 29


def test_scorer_only_adds_readings() -> None:
    """The ",00" rule tries a number both ways, so it never turns right into wrong; the old
    reading stays too (documented shortcut)."""
    pen = next(c for c in SUITE.cases if c.id == "en-trap-pen")
    assert pen.rubric is not None
    rubric = pen.rubric.model_copy(update={"reference_answer": "50000"})
    case = pen.model_copy(update={"rubric": rubric})
    assert is_correct(case, "Rp 500,00")  # read as 50000 as well as 500
