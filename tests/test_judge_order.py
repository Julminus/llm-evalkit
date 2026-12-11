"""scripts/measure_judge_order.py: ordering and comparisons, on hand-made rows (no model)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_judge_order as mjo
finally:
    sys.path.remove(str(ROOT / "scripts"))


def r(model: str, case: str, reply: str, **scores: int) -> dict:
    return {"model": model, "id": case, "reply": reply, "scores": scores, "error": None}


def test_b_is_the_exact_reverse_of_a() -> None:
    a = mjo.order("A1", ["en-x", "id-x"])
    assert a[0] == ("sailor2:8b", "en-x")
    assert len(a) == 8
    assert mjo.order("B", ["en-x", "id-x"]) == a[::-1]
    assert mjo.order("EB", ["en-x", "id-x"]) == a[::-1]
    assert mjo.order("E1", ["en-x", "id-x"]) == a
    assert mjo.order("C1", ["en-x"]) == mjo.order("D", ["en-x"])


def test_compare_counts_identical_replies_and_changed_scores_on_shared_cases() -> None:
    a = [r("m", "en-x", "h1", helpfulness=4), r("m", "id-x", "h2", helpfulness=3)]
    b = [r("m", "en-x", "h1", helpfulness=4), r("m", "id-x", "h9", helpfulness=5)]
    b.append(r("m", "en-y", "h3", helpfulness=1))  # not in a: left out
    out = mjo.compare(a, b)
    assert out == {
        "cases": 2,
        "replies_identical": 1,
        "scores_changed": 1,
        "changed_cases": ["m id-x"],
    }


def test_sailor_result_is_the_gap_difference() -> None:
    rows = [
        r("sailor2:8b", "en-a", "", helpfulness=4),
        r("sailor2:8b", "id-a", "", helpfulness=4),
        r("qwen2.5:7b", "en-a", "", helpfulness=5),
        r("qwen2.5:7b", "id-a", "", helpfulness=3),
    ]
    out = mjo.sailor_result(rows)
    assert out["gap difference"]["helpfulness"]["mean"] == 2.0  # 0 - (-2)
    assert out["gap difference"]["faithfulness"] == {"tasks": 0}
    assert out["English level difference"]["helpfulness"]["mean"] == -1.0  # 4 - 5
    assert out["Indonesian level difference"]["helpfulness"]["mean"] == 1.0  # 4 - 3


def test_prefix_effect_splits_changes_by_shared_start_with_the_previous_request() -> None:
    assert mjo.lcp("abcx", "abcy") == 3
    assert mjo.lcp("ab", "abc") == 2
    seq = [("m", "1"), ("m", "2"), ("m", "3")]
    # Forward, "2" follows "1" (shared start 2) and "3" follows "2" (2); reversed, "2"
    # follows "3" (shared start 2: same) and "1" follows "2" (2, but 0 forward: different).
    texts = {("m", "1"): "aa1", ("m", "2"): "aa2", ("m", "3"): "aa3"}
    a = [r("m", "1", "x"), r("m", "2", "y"), r("m", "3", "z")]
    b = [r("m", "1", "X"), r("m", "2", "y"), r("m", "3", "z2")]
    out = mjo.prefix_effect(a, b, texts, seq)
    assert out == {
        "same length": {"cases": 1, "replies_changed": 0},
        "different length": {"cases": 2, "replies_changed": 2},
    }


def test_leading_agreement_counts_identical_cases_from_the_start() -> None:
    seq = [("m", "1"), ("m", "2"), ("m", "3"), ("m", "4")]
    a = [r("m", i, h) for i, h in zip("1234", "abcd", strict=True)]
    b = [r("m", i, h) for i, h in zip("1234", "abXd", strict=True)]
    assert mjo.leading_agreement(a, b, seq) == {
        "identical from the start": 2,
        "rest": 2,
        "rest differing": 1,
    }
    assert mjo.leading_agreement(a, a, seq)["identical from the start"] == 4
