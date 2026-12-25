"""scripts/measure_traps_3_models.py (S6af): the registered suite and weights, Holm across four
models, the question's reading, aya-expanse:8b's contrast, and the run's provenance check."""

import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_traps as mt
    import measure_traps_3 as m3
    import measure_traps_3_models as s
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / s.SUITE)


def correct(rows: dict[str, list[tuple[bool, bool]]]) -> mt.Correct:
    return {m: {f"t{i}": {"en": e, "id": d} for i, (e, d) in enumerate(r)} for m, r in rows.items()}


EN_ONLY = [(True, False)] * 10 + [(True, True)] * 10  # p = 0.002: rejected at 0.05 / 4
SEVEN = [(True, False)] * 7 + [(True, True)] * 13  # p = 0.016: alone yes, not at 0.05 / 4
FLAT = [(True, True)] * 20
ID_ONLY = [(False, True)] * 10 + [(True, True)] * 10


def four(aya: list, mistral: list, granite: list, phi: list) -> mt.Correct:
    return correct(dict(zip(s.MODELS, (aya, mistral, granite, phi), strict=True)))


def test_registered_suite_and_models() -> None:
    assert s.SUITE == m3.SUITE  # S6x's 120 traps, bare prompts
    assert s.prompts_sha256(SUITE) == s.PROMPTS_SHA256
    assert len([c for c in SUITE.cases if "reasoning-trap" in c.tags]) == 240
    assert s.MODELS[0] == s.MULTILINGUAL == "aya-expanse:8b"
    assert set(s.DIGESTS) == set(s.MODELS)
    assert all(len(d) == 64 for d in s.DIGESTS.values())
    assert s.OUT not in m3.OUT.values()  # S6x's files are not touched


@pytest.mark.parametrize(
    ("rows", "reading"),
    [
        ((FLAT, FLAT, FLAT, FLAT), "not shown"),
        ((FLAT, EN_ONLY, FLAT, FLAT), "shown in 1 of 4 new models: mistral:7b"),
        ((FLAT, EN_ONLY, EN_ONLY, SEVEN), "shown in 3 of 4"),  # SEVEN passes at step 3, 0.05 / 2
        ((ID_ONLY, FLAT, FLAT, FLAT), "not shown"),  # a reversal is not the gap
    ],
)
def test_question_reading(rows: tuple, reading: str) -> None:
    assert s.tests(four(*rows))["question_reading"].startswith(reading)


def test_holm_across_four() -> None:
    res = s.tests(four(SEVEN, FLAT, FLAT, FLAT))["per_model"]["aya-expanse:8b"]
    assert res["p_mcnemar"] < mt.ALPHA
    assert res["holm_rejected"] is False
    assert res["verdict"].startswith("no evidence")
    rev = s.tests(four(ID_ONLY, FLAT, FLAT, FLAT))["per_model"]["aya-expanse:8b"]
    assert rev["verdict"].startswith("reversed")


def test_contrast() -> None:
    smaller = s.tests(four(FLAT, EN_ONLY, EN_ONLY, EN_ONLY))["aya_vs_others"]
    assert (smaller["aya_gap"], smaller["others_mean_gap"], smaller["aya_minus_others"]) == (
        0,
        0.5,
        -0.5,
    )
    assert smaller["reading"].startswith("smaller")
    assert smaller["tasks"] == 20
    assert s.tests(four(EN_ONLY, FLAT, FLAT, FLAT))["aya_vs_others"]["reading"].startswith("larger")
    same = s.tests(four(EN_ONLY, EN_ONLY, EN_ONLY, EN_ONLY))["aya_vs_others"]
    assert same["reading"].startswith("not shown")
    assert same["aya_minus_others"] == 0
    # a task missing a language in any model is left out of the contrast
    gappy = four(FLAT, EN_ONLY, EN_ONLY, EN_ONLY)
    del gappy["mistral:7b"]["t0"]["id"]
    assert s.contrast(gappy)["tasks"] == 19


def test_summarise_scores_both_rules_and_drops_cut_tasks() -> None:
    traps = [c for c in SUITE.cases if "reasoning-trap" in c.tags]

    def reply(c, boxed: bool) -> str:  # type: ignore[no-untyped-def]
        ref = c.rubric.reference_answer
        return f"So $\\boxed{{{ref}}}$" if boxed else f"Answer: {ref}"

    answers = {
        "aya-expanse:8b": {c.id: reply(c, False) for c in traps},
        "mistral:7b": {c.id: reply(c, c.language == "en") for c in traps},  # boxes English
        "granite3.3:8b": {c.id: "Hmm." if c.language == "id" else reply(c, False) for c in traps},
        "phi4-mini:3.8b": {c.id: reply(c, False) for c in traps},
    }
    cut = ["granite3.3:8b/id-trap-speed-overtaking-trains"]
    res = s.summarise(SUITE, answers, cut)
    len_ = res["lenient"]["per_model"]
    assert (len_["mistral:7b"]["en_right"], len_["mistral:7b"]["id_right"]) == (120, 120)
    assert res["strict"]["per_model"]["mistral:7b"]["en_right"] == 0  # boxed: strict misses
    assert (len_["granite3.3:8b"]["en_only"], len_["granite3.3:8b"]["verdict"][:3]) == (120, "gap")
    assert res["lenient"]["question_reading"] == "shown in 1 of 4 new models: granite3.3:8b"
    assert res["format"]["mistral:7b"]["en"]["boxed"] == 120
    assert res["without_truncated_tasks"]["per_model"]["granite3.3:8b"]["tasks"] == 119
    assert res["right_with_several_numbers"] == {"lenient": [], "strict": []}


def test_provenance() -> None:
    log = (
        "llama_context: n_ctx                 = 8192\nllama_context: n_ctx_seq = 8192\n"
        "srv load_model: prompt cache is disabled - use `--cache-ram N`\n"
    )
    dog = "2026-12-17T08:10:00 peak 20.1/39.1 GB\n2026-12-17T08:11:00 reset at 36.6 GB\n"
    ram = "2026-12-17T08:10:00 peak RAM 15.1 GB, commit 20.0 GB\n"
    got = s.provenance(log * 2, dog, ram)
    assert got == {
        "n_ctx": [8192, 8192],
        "loads_with_prompt_cache_disabled": 2,
        "commit_watchdog_events": ["2026-12-17T08:11:00 reset at 36.6 GB"],
        "ram_watchdog_events": [],
    }


def valid_meta() -> dict:
    return {
        "answers": {m: {"failed": {}, "truncated_ids": []} for m in s.MODELS},
        "s6af": {
            "digests": dict(s.DIGESTS),
            "prompts_sha256": s.PROMPTS_SHA256,
            "ollama_version": s.OLLAMA_VERSION,
            "n_ctx": [4096] * 4,
            "loads_with_prompt_cache_disabled": 4,
            "commit_watchdog_events": [],
            "ram_watchdog_events": [],
        },
    }


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda m: m.pop("s6af"), "no s6af block"),
        (lambda m: m["s6af"]["digests"].update({"mistral:7b": "x"}), "not the registered"),
        (lambda m: m["s6af"].update(ollama_version="0.41.0"), "Ollama 0.41.0"),
        (lambda m: m["answers"].pop("phi4-mini:3.8b"), "models answered"),
        (lambda m: m["s6af"].update(loads_with_prompt_cache_disabled=3), "3 cache-off lines"),
        (lambda m: m["s6af"].update(n_ctx=[4096] * 5), "4 cache-off lines"),  # a reload
        (lambda m: m["s6af"]["ram_watchdog_events"].append("LIMIT"), "a watchdog acted"),
        (lambda m: m["answers"]["mistral:7b"]["failed"].update(dict.fromkeys("abc")), "3 failed"),
    ],
)
def test_problems_make_a_run_invalid(change, problem: str) -> None:  # type: ignore[no-untyped-def]
    meta = valid_meta()
    assert s.problems(meta) == []
    change(meta)
    assert any(problem in p for p in s.problems(meta))


def test_two_failed_cases_are_allowed() -> None:
    meta = valid_meta()
    meta["answers"]["mistral:7b"]["failed"] = dict.fromkeys("ab")
    assert s.problems(meta) == []


def test_floor_qualifies_smaller() -> None:
    weak = [(False, False)] * 20  # aya: nothing right in either language, so no gap
    rows = four(weak, EN_ONLY, EN_ONLY, EN_ONLY)
    got = s.contrast(rows)
    assert (got["aya_en_right"], got["others_mean_en_right"]) == (0, 20)
    assert got["reading"].startswith("smaller")
    assert "may be a floor" in got["reading"]
    assert "floor" not in s.contrast(four(FLAT, EN_ONLY, EN_ONLY, EN_ONLY))["reading"]


def test_power_rows_in_the_prereg() -> None:
    """The prereg's contrast power row (normal approximation; seeded, so it can be pinned)."""
    assert s.contrast_power(120, 0.41, 0.0, 0.2, sims=200) > 0.7


def test_jawapan_is_read_only_post_hoc() -> None:
    text = "Langkah...\nJawapan: 465."
    assert s.lenient_with_jawapan(text) == "465."
    assert s.final_answer_lenient(text) is None  # the registered rule doesn't read it


def test_saved_run_numbers() -> None:
    """docs/studies.md's S6af numbers, from the saved answers (re-run `summary` if this moves)."""
    res = s.summarise(SUITE, mt.load_answers(s.MODELS, ROOT / s.OUT))
    got = {
        rule: {
            m: (r["en_right"], r["id_right"], r["en_only"], r["id_only"], r["p_mcnemar"])
            for m, r in res[rule]["per_model"].items()
        }
        for rule in ("lenient", "strict")
    }
    assert got["lenient"] == {
        "aya-expanse:8b": (58, 44, 28, 14, 0.0436),
        "mistral:7b": (36, 17, 31, 12, 0.0054),
        "granite3.3:8b": (99, 30, 70, 1, 0.0),
        "phi4-mini:3.8b": (103, 34, 71, 2, 0.0),
    }
    assert got["strict"]["phi4-mini:3.8b"][:2] == (103, 18)
    assert all(r["holm_rejected"] for r in res["lenient"]["per_model"].values())
    assert res["lenient"]["question_reading"].startswith("shown in 4 of 4")
    aya = res["lenient"]["aya_vs_others"]
    assert (aya["aya_minus_others"], aya["ci95"]) == (-0.319, [-0.431, -0.211])
    assert aya["reading"].endswith("so this may be a floor, not support")
    ph = s.post_hoc(SUITE, mt.load_answers(s.MODELS, ROOT / s.OUT))
    assert ph["jawapan_replies"]["phi4-mini:3.8b"] == {"en": 0, "id": 41}
    assert ph["lenient_with_jawapan"]["phi4-mini:3.8b"]["id_right"] == 46
    assert ph["lenient_without_wrong_by_reading"]["mistral:7b"]["id_right"] == 11


def test_floor_boundary_gives_no_note() -> None:
    """Exactly 0.15 x tasks below the others' mean is not "more than": no floor note."""
    # 20 tasks: aya 17 right in English, others 20 -> 3 below = 0.15 x 20
    aya = [(True, True)] * 17 + [(False, False)] * 3
    got = s.contrast(four(aya, EN_ONLY, EN_ONLY, EN_ONLY))
    assert (got["aya_en_right"], got["others_mean_en_right"]) == (17, 20)
    assert got["reading"].startswith("smaller")
    assert "floor" not in got["reading"]
