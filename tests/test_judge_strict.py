"""scripts/measure_judge_strict.py (S6u): suite C, the paired summary, the named-error count."""

import json
import sys
from pathlib import Path

import yaml

from evalkit.judge.prompt import STRICT_FAITHFULNESS, build_judge_prompt
from evalkit.schema import Suite, load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_judge_ref as r
    import measure_judge_strict as s
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE_TEXT = (ROOT / r.SUITE_A).read_text(encoding="utf-8")


def test_suite_c_differs_from_a_only_by_the_strict_scale():
    a = load_suite(ROOT / r.SUITE_A)
    c = Suite.model_validate(s.build_suite_c(SUITE_TEXT))
    local = {x.id: x for x in a.cases if "local-knowledge" in x.tags}
    assert [x.id for x in c.cases] == list(local)
    assert len(local) == 16
    for case in c.cases:
        before = build_judge_prompt(local[case.id], "x").user
        after = build_judge_prompt(case, "x").user
        assert not local[case.id].rubric.strict_faithfulness
        assert case.rubric.strict_faithfulness
        assert after != before
        assert STRICT_FAITHFULNESS[0] in after
        assert case.model_dump(exclude={"rubric"}) == local[case.id].model_dump(exclude={"rubric"})
        assert case.rubric.model_dump(exclude={"strict_faithfulness"}) == local[
            case.id
        ].rubric.model_dump(exclude={"strict_faithfulness"})


def test_committed_suite_c_is_the_generated_one():
    committed = yaml.safe_load((ROOT / s.SUITE_C).read_text(encoding="utf-8"))
    assert committed == s.build_suite_c(SUITE_TEXT)


def test_judge_summary_names_the_second_condition():
    m = mt.MODELS[0]
    flawed = {x: set() for x in mt.MODELS}
    flawed[m] = {f"en-local-t{n}" for n in range(8)}
    a = {f"en-local-t{n}": 3 for n in range(8)} | {"en-local-ok": 5}
    c = {f"en-local-t{n}": 2 for n in range(7)} | {"en-local-t7": None, "en-local-ok": 2}
    res = r.judge_summary({"a": {m: a}, "c": {m: c}}, flawed, s.CONDS)
    p = res["caught_flawed"]
    assert (p["a"], p["c"], p["c_only"], p["a_only"]) == (0, 7, 7, 0)
    assert p["mcnemar_p"] < 0.05
    assert "b" not in p
    assert res["verdict"] == "C catches more flawed answers than A"
    assert res["false_flag_correct"]["c"] == 1
    assert res["unusable"]["c"] == [f"{m}/en-local-t7"]


def test_named_counts_reads_labels_through_the_key():
    per = {
        "m/x1": {"flawed": True, "a": 3, "c": 2},
        "m/x2": {"flawed": True, "a": 4, "c": 3},
        "m/x3": {"flawed": True, "a": 1, "c": None},
        "m/ok": {"flawed": False, "a": 3, "c": 3},
    }
    key = {
        "r0": "j|a|m/x1",
        "r1": "j|c|m/x1",
        "r2": "j|a|m/x2",
        "r3": "j|c|m/x2",
        "r4": "j|a|m/x3",
        "r5": "k|a|m/x1",
    }
    labels = {"r0": True, "r1": True, "r2": False, "r3": True, "r4": True, "r5": False}
    got = s.named_counts(per, labels, key, "j")
    assert got["a"] == {
        "labelled": 3,
        "names_error": 2,
        "names_error_scored_3_or_more": 1,
        "names_error_scored_2_or_less": 1,
    }
    assert got["c"] == {
        "labelled": 2,
        "names_error": 2,
        "names_error_scored_3_or_more": 1,
        "names_error_scored_2_or_less": 1,
    }


def test_blind_items_hide_judge_condition_and_score(tmp_path):
    bad = sorted(s.flawed()[mt.MODELS[0]])
    for cond in s.CONDS:
        for m in mt.MODELS:
            d = r.run_dir("qwen2.5:14b", cond, m, tmp_path)
            d.mkdir(parents=True)
            rows = [
                {"id": i, "scores": {"faithfulness": 3}, "rationale": f"{cond} {m} {i}"}
                for i in (bad if m == mt.MODELS[0] else [])
            ]
            rows.append({"id": "en-local-zzz", "error": "x", "rationale": "unusable"})
            (d / "judgments.jsonl").write_text(
                "".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8"
            )
    items, key = s.blind_items(tmp_path)
    assert len(items) == 2 * len(bad)
    assert set(key) == {x["item"] for x in items}
    assert all(set(x) == {"item", "rationale"} for x in items)
    for x in items:
        _judge, cond, answer = key[x["item"]].split("|")
        assert x["rationale"] == f"{cond} {answer.replace('/', ' ')}"
    assert s.blind_items(tmp_path) == (items, key)  # seeded


def test_strict_flag_is_left_out_of_dumps_when_off():
    from evalkit.schema import Rubric

    assert "strict_faithfulness" not in Rubric().model_dump_json()
    assert "strict_faithfulness" not in Rubric(strict_faithfulness=False).model_dump()
    assert Rubric(strict_faithfulness=True).model_dump()["strict_faithfulness"] is True
    # round trip
    assert Rubric.model_validate(Rubric(strict_faithfulness=True).model_dump()).strict_faithfulness
    # S6t's A manifest digest still matches the suite as loaded today
    from evalkit.runner import suite_digest

    manifest = json.loads(
        (ROOT / r.run_dir("qwen2.5:14b", "a", mt.MODELS[0]) / "manifest.json").read_text("utf-8")
    )
    assert suite_digest(load_suite(ROOT / r.SUITE_A)) == manifest["suite"]["digest"]


def test_suite_c_loads_from_yaml_and_matches_the_c_runs():
    from evalkit.runner import suite_digest

    c = load_suite(ROOT / s.SUITE_C)
    assert all(case.rubric.strict_faithfulness for case in c.cases)
    for m in mt.MODELS:
        manifest = json.loads(
            (ROOT / r.run_dir("qwen2.5:14b", "c", m, s.OUT) / "manifest.json").read_text("utf-8")
        )
        assert manifest["suite"]["digest"] == suite_digest(c)


def test_default_prompt_is_pinned_to_the_pre_s6u_one():
    import hashlib

    # Hash of the prompt for one existing case, computed with the code before S6u (d87b0e4).
    case = {x.id: x for x in load_suite(ROOT / r.SUITE_A).cases}["en-local-round-table"]
    prompt = build_judge_prompt(case, "r")
    digest = hashlib.sha256((prompt.system + "\n" + prompt.user).encode()).hexdigest()
    assert digest == "f3b776fb86d3fc0a9c57cbc12f9b13e5b9de1f26efa7f3998f7f364ea55c1ed6"


def test_strict_needs_the_faithfulness_dimension():
    import pytest
    from pydantic import ValidationError

    from evalkit.schema import Rubric

    with pytest.raises(ValidationError, match="strict_faithfulness needs faithfulness"):
        Rubric(strict_faithfulness=True, dimensions=["helpfulness"])
    assert Rubric(strict_faithfulness=False, dimensions=["helpfulness"])
