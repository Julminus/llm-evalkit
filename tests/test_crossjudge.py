"""scripts/measure_crossjudge.py: the self-preference arithmetic, on hand-made scores."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_crossjudge as mc
finally:
    sys.path.remove(str(ROOT / "scripts"))


def scores(qwen_bonus: int, gemma_bonus: int) -> dict:
    """Two judges, three models, 4 cases; each judge adds its bonus to its own family."""
    out: dict = {}
    for judge, fam, bonus in (
        ("qwen2.5:14b", "qwen2.5-7b", qwen_bonus),
        ("gemma3:12b", "gemma3-12b", gemma_bonus),
    ):
        out[judge] = {
            m: {f"c{i}": {"helpfulness": min(5, 3 + (bonus if m == fam else 0))} for i in range(4)}
            for m in mc.MODELS
        }
    return out


def test_self_preference_is_the_own_judges_extra_gap() -> None:
    s = scores(qwen_bonus=2, gemma_bonus=0)
    qwen = mc.self_preference(s, "helpfulness", "qwen2.5-7b", "qwen2.5:14b", "gemma3:12b")
    gemma = mc.self_preference(s, "helpfulness", "gemma3-12b", "gemma3:12b", "qwen2.5:14b")
    assert (qwen["cases"], qwen["mean"], qwen["ci95"]) == (4, 2.0, [2.0, 2.0])
    # gemma's judge has no bonus, while qwen's judge rates gemma 1 below the mean of qwen and llama.
    assert gemma["mean"] == 1.0


def test_cases_missing_any_of_the_six_scores_are_left_out() -> None:
    s = scores(0, 0)
    del s["gemma3:12b"]["llama3.1-8b"]["c0"]
    assert (
        mc.self_preference(s, "helpfulness", "qwen2.5-7b", "qwen2.5:14b", "gemma3:12b")["cases"]
        == 3
    )


def test_load_skips_errors_and_summarise_agrees_with_itself(tmp_path: Path) -> None:
    paths = {}
    for judge in mc.JUDGES:
        for m in mc.MODELS:
            d = tmp_path / judge.replace(":", "_") / m
            d.mkdir(parents=True)
            lines = [
                {"id": "c0", "scores": {"helpfulness": 4}},
                {"id": "c1", "scores": {}, "error": "unusable"},
            ]
            (d / "judgments.jsonl").write_text(
                "\n".join(json.dumps(x) for x in lines), encoding="utf-8"
            )
        paths[judge] = tmp_path / judge.replace(":", "_") / "{m}" / "judgments.jsonl"
    s = mc.load(paths)
    assert all(list(s[j][m]) == ["c0"] for j in s for m in s[j])
    res = mc.summarise(s)
    assert res["agreement"]["helpfulness"]["exact"] == 1.0
    assert res["usable_judgments"]["gemma3:12b"]["qwen2.5-7b"] == 1
