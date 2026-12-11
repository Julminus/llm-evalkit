"""scripts/measure_gap.py: the per-task Indonesian gap, on hand-made judged records."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_gap as mg
finally:
    sys.path.remove(str(ROOT / "scripts"))


def rec(case: str, **scores: int) -> dict:
    return {"id": case, "scores": scores}


def test_gap_is_indonesian_minus_english_per_task() -> None:
    records = [
        rec("en-a", helpfulness=5),
        rec("id-a", helpfulness=3),
        rec("en-b", helpfulness=4),
        rec("id-b", helpfulness=4),
        rec("en-c", helpfulness=4),  # no Indonesian score: left out
        {"id": "id-c", "scores": {}, "error": "unusable"},
    ]
    assert mg.per_task(records, "helpfulness") == {"a": -2, "b": 0}
    s = mg.summary(list(mg.per_task(records, "helpfulness").values()))
    assert s["tasks"] == 2
    assert s["mean"] == -1.0
    assert s["ci95"][0] <= -1.0 <= s["ci95"][1]


def test_several_samples_per_case_are_refused() -> None:
    with pytest.raises(ValueError, match="one sample per case"):
        mg.per_task([rec("en-a", helpfulness=5), rec("en-a", helpfulness=1)], "helpfulness")


def test_model_minus_base_uses_shared_tasks() -> None:
    judged = {
        "sailor2:8b": {
            "records": [
                rec("en-a", helpfulness=4),
                rec("id-a", helpfulness=4),
                rec("en-b", helpfulness=5),
                rec("id-b", helpfulness=4),
            ]
        },
        "qwen2.5:7b": {"records": [rec("en-a", helpfulness=5), rec("id-a", helpfulness=3)]},
    }
    out = mg.measure(judged)
    assert out["gap"]["sailor2:8b"]["helpfulness"]["mean"] == -0.5
    diff = out["sailor2:8b minus qwen2.5:7b"]["helpfulness"]
    assert diff["tasks"] == 1
    assert diff["mean"] == 2.0
    assert out["sailor2:8b minus qwen2.5:7b"]["reasoning_quality"] == {"tasks": 0}
    levels = out["sailor2:8b minus qwen2.5:7b, per language"]
    assert levels["en"]["helpfulness"]["mean"] == -1.0  # task a only: 4 - 5
    assert levels["id"]["helpfulness"]["mean"] == 1.0  # 4 - 3
