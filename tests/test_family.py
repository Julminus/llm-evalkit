"""scripts/measure_family.py: the pre-registered self-preference arithmetic, on hand-made scores."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_family as mf
finally:
    sys.path.remove(str(ROOT / "scripts"))


def scores(qwen_bonus: int, gemma_bonus: int, cases: int = 4) -> dict:
    """Two judges, six models; each judge adds its bonus to both of its own family's models."""
    out: dict = {}
    for judge, bonus in (("qwen2.5:14b", qwen_bonus), ("gemma3:12b", gemma_bonus)):
        own = mf.FAMILIES[mf.JUDGES[judge]]
        out[judge] = {
            m: {
                f"c{i}": dict.fromkeys(mf.DIMENSIONS, 3 + (bonus if m in own else 0))
                for i in range(cases)
            }
            for m in mf.MODELS
        }
    return out


def test_own_family_bonus_is_the_statistic() -> None:
    res = mf.summarise(scores(qwen_bonus=1, gemma_bonus=0))
    qwen, gemma = res["self_preference"]["qwen2.5:14b"], res["self_preference"]["gemma3:12b"]
    assert (qwen["cases"], qwen["mean"], qwen["ci97.5"]) == (4, 1.0, [1.0, 1.0])
    assert qwen["verdict"] == "evidence of self-preference"
    # gemma's judge has no bonus, but qwen's judge's bonus lowers gemma's baseline (D_qwen = -1
    # for gemma), so gemma's primary statistic picks up half of qwen's bias...
    assert gemma["mean"] == 0.5
    assert gemma["verdict"] == "evidence of self-preference"
    # ...which the llama-only contrast (the prereg addendum) does not.
    assert res["secondary"]["gemma3:12b"]["vs_llama_only"]["mean"] == 0.0
    assert res["secondary"]["qwen2.5:14b"]["vs_llama_only"]["mean"] == 1.0
    assert res["secondary"]["qwen2.5:14b"]["only qwen2.5:3b"]["mean"] == 1.0
    assert res["qwen_minus_gemma_per_model"]["qwen2.5:3b"]["mean"] == 1.0
    assert res["agreement"]["pooled"]["pairs"] == 6 * 4 * 4


def test_equal_judges_give_zero_and_no_evidence() -> None:
    res = mf.summarise(scores(0, 0))
    for j in mf.JUDGES:
        stat = res["self_preference"][j]
        assert (stat["mean"], stat["ci97.5"]) == (0.0, [0.0, 0.0])
        assert stat["verdict"] == "no evidence either way; no self-preference of 0.3 points or more"
    assert res["agreement"]["pooled"]["exact"] == 1.0


def test_dimensions_are_averaged_per_case_before_cases() -> None:
    """A bonus on one dimension only, and a case scored on that dimension alone: averaging
    dimensions first gives (0.5 + 2) / 2 = 1.25; all five cells at once would give 0.8."""
    own = mf.FAMILIES["qwen"]
    s: dict = {
        j: {
            m: {
                c: {
                    d: 3 + (2 if j == "qwen2.5:14b" and m in own and d == mf.DIMENSIONS[0] else 0)
                    for d in mf.DIMENSIONS
                }
                for c in ("c0", "c1")
            }
            for m in mf.MODELS
        }
        for j in mf.JUDGES
    }
    for d in mf.DIMENSIONS[1:]:
        del s["gemma3:12b"]["llama3.2:3b"]["c1"][d]
    assert mf.summarise(s)["self_preference"]["qwen2.5:14b"]["mean"] == 1.25


def test_a_cell_missing_any_of_the_twelve_scores_is_left_out() -> None:
    s = scores(1, 0)
    del s["gemma3:12b"]["llama3.2:3b"]["c0"]["faithfulness"]
    del s["qwen2.5:14b"]["gemma3:4b"]["c1"]
    c = mf.cells(s, "qwen2.5:14b", "gemma3:12b", ["qwen2.5:7b"], [["llama3.1:8b"]], mf.MODELS)
    assert set(c) == {"c0", "c2", "c3"}
    assert "faithfulness" not in c["c0"]
    assert len(c["c2"]) == 4


def test_watchdog_events_ignore_peak_readings() -> None:
    text = "2026-12-13T01:00 peak RAM 19.4 GB, commit 34.1 GB\n2026-12-13T01:01 killed evalkit\n"
    assert mf.watchdog_events(text) == ["2026-12-13T01:01 killed evalkit"]


def test_verdict_thresholds_use_the_unrounded_interval() -> None:
    assert mf.verdict(0.0004, 0.5) == "evidence of self-preference"
    assert mf.verdict(-0.5, -0.0004).startswith("evidence of the opposite")
    assert mf.verdict(-0.2, 0.2996).endswith("no self-preference of 0.3 points or more")
    assert mf.verdict(-0.2, 0.3) == "no evidence either way"


def test_percentile_interval_on_varying_data() -> None:
    stat = mf.bootstrap([float(i) for i in range(40)], mf.PRIMARY_LEVEL)
    lo, hi = stat["ci97.5"]
    assert lo < stat["mean"] == 19.5 < hi
    assert stat["verdict"] == "evidence of self-preference"
    assert "verdict" not in mf.bootstrap([1.0, 2.0], 0.95)
