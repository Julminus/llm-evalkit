"""scripts/measure_judge_ref.py (S6t): suite B, the ground truth parse, the paired test."""

import json
import sys
from pathlib import Path

import pytest
import yaml

from evalkit.judge.prompt import build_judge_prompt
from evalkit.schema import Suite, load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_judge_ref as r
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE_TEXT = (ROOT / r.SUITE_A).read_text(encoding="utf-8")


def test_reference_facts_are_the_source_comments():
    facts = r.reference_facts(SUITE_TEXT)
    assert len(facts) == 8
    assert all(f.startswith("Source: ") for f in facts.values())
    assert "-----" not in facts["east-kalimantan"]  # the section rule above it is skipped
    assert facts["toba"].endswith("the supereruption about 74,000 years ago).")


def test_suite_b_differs_from_a_only_by_the_reference():
    a = load_suite(ROOT / r.SUITE_A)
    b = Suite.model_validate(r.build_suite_b(SUITE_TEXT))
    local = {c.id: c for c in a.cases if "local-knowledge" in c.tags}
    assert [c.id for c in b.cases] == list(local)
    for case in b.cases:
        before = build_judge_prompt(local[case.id], "x").user
        after = build_judge_prompt(case, "x").user
        assert local[case.id].rubric.reference_answer is None
        assert (
            after.replace(
                "\n\n<reference_answer>\nAn example of a good answer. Other answers can be just as "
                "good.\n" + case.rubric.reference_answer + "\n</reference_answer>",
                "",
            )
            == before
        )


def test_committed_suite_b_is_the_generated_one():
    committed = yaml.safe_load((ROOT / r.SUITE_B).read_text(encoding="utf-8"))
    assert committed == r.build_suite_b(SUITE_TEXT)


def test_flawed_from_reading_matches_s6o():
    flawed = r.flawed_from_reading((ROOT / r.READING).read_text(encoding="utf-8"))
    assert {m: len(v) for m, v in flawed.items()} == {
        "qwen2.5:7b": 12,
        "llama3.1:8b": 5,
        "gemma3:12b": 9,
    }
    assert "id-local-yia-malioboro" in flawed["llama3.1:8b"]
    assert "id-local-east-kalimantan" not in flawed["llama3.1:8b"]


def test_judge_summary_counts_and_test():
    flawed = {m: set() for m in mt.MODELS}
    flawed["qwen2.5:7b"] = {f"c{i}" for i in range(8)}
    a = {m: {} for m in mt.MODELS}
    b = {m: {} for m in mt.MODELS}
    for i in range(8):  # flawed: B catches all 8, A only c0; c1 unusable under A
        a["qwen2.5:7b"][f"c{i}"] = 2 if i == 0 else (None if i == 1 else 4)
        b["qwen2.5:7b"][f"c{i}"] = 1
    a["qwen2.5:7b"]["ok"], b["qwen2.5:7b"]["ok"] = 5, 2  # a correct answer B false-flags
    res = r.judge_summary({"a": a, "b": b}, flawed)
    assert {k: v for k, v in res["caught_flawed"].items() if k != "b_minus_a_ci95"} == {
        "n": 8,
        "a": 1,
        "b": 8,
        "b_only": 7,
        "a_only": 0,
        "mcnemar_p": mt.mcnemar_p(7, 0),
    }
    assert res["verdict"] == "B catches more flawed answers than A"
    assert res["false_flag_correct"]["b_only"] == 1
    assert res["unusable"] == {"a": ["qwen2.5:7b/c1"], "b": []}
    assert res["per_answer"]["qwen2.5:7b/ok"] == {"flawed": False, "a": 5, "b": 2}


def test_verdicts():
    assert r.verdict({"mcnemar_p": 0.2, "b_only": 5, "a_only": 1}).startswith("no evidence")
    assert r.verdict({"mcnemar_p": 0.01, "b_only": 0, "a_only": 8}).startswith("B catches fewer")


def test_faithfulness_reads_unusable_as_none(tmp_path):
    p = tmp_path / "j.jsonl"
    rows = [
        {"id": "x", "error": None, "scores": {"faithfulness": 3}},
        {"id": "y", "error": "no JSON", "scores": {}},
    ]
    p.write_text("\n".join(json.dumps(x) for x in rows) + "\n", encoding="utf-8")
    assert r.faithfulness(p) == {"x": 3, "y": None}
    assert r.faithfulness(tmp_path / "missing.jsonl") == {}
    assert r.flagged(2)
    assert not r.flagged(None)
    assert not r.flagged(3)


def test_reproduction_counts():
    a = {"m": {"x": 2, "y": 4, "z": None, "w": None}}
    s6o = {"m": {"x": 1, "y": 4, "z": 2, "w": None}}
    assert r.reproduction(a, s6o) == {
        "compared": 2,
        "unusable_in_both": 1,
        "unusable_one_side": 1,
        "same_score": 1,
        "same_flag": 2,
    }
    assert r.reproduction({"m": {"x": 0}}, {"m": {"x": 0}})["compared"] == 1  # 0 is a score


def test_newcombe_paired_interval():
    # S6t's qwen2.5:14b: 3 caught by both, 1 by B only, 1 by A only, 21 by neither
    assert r.newcombe_paired(3, 1, 1, 26) == pytest.approx([-0.15, 0.15], abs=0.005)
    lo, hi = r.newcombe_paired(0, 8, 0, 26)
    assert 0 < lo < 8 / 26 < hi
    lo, hi = r.newcombe_paired(0, 0, 0, 10)  # nothing caught: wide, centred on 0
    assert lo == -hi
    assert hi > 0.2


def test_cross_judge_refuses_different_answer_sets():
    with pytest.raises(ValueError, match="different answers"):
        r.cross_judge(
            {
                "qwen2.5:14b": {"per_answer": {"m/x": {"flawed": True, "a": 1, "b": 1}}},
                "gemma3:12b": {"per_answer": {}},
            }
        )


def test_cross_judge_per_condition_and_model():
    def answers(scores):
        return {f"qwen2.5:7b/c{i}": {"flawed": i < 3, "a": s, "b": s} for i, s in enumerate(scores)}

    judges = {
        "qwen2.5:14b": {"per_answer": answers([5, 5, 2, 1])},
        "gemma3:12b": {"per_answer": answers([1, 2, None, 1])},
    }
    res = r.cross_judge(judges)
    assert res["condition a"]["secondary_only"] == 2  # the second judge alone catches c0 and c1
    assert res["condition a"]["primary_only"] == 1  # c2: unusable under the second judge
    assert res["condition a"]["n"] == 3  # c3 is not flawed
    assert res["per_answering_model"]["qwen2.5:7b"]["gemma3:12b a"] == 2
    assert res["per_answering_model"]["llama3.1:8b"]["flawed"] == 0


def test_flawed_from_reading_ignores_other_tables():
    text = (
        "## Local knowledge\n| task | a | b | c | d | e | f |\n| toba | W: x | ok | ok | ok | ok | ok |\n"
        "## Ambiguous\n| komodo | W | W | W | W | W | W |\n"
    )
    flawed = r.flawed_from_reading(text)
    assert flawed["qwen2.5:7b"] == {"en-local-toba"}
    assert sum(map(len, flawed.values())) == 1
