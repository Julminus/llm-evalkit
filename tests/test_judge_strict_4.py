"""scripts/measure_judge_strict_4.py (S6ah): new tasks, suites C and D, the cap, the verdicts."""

import json
import sys
from pathlib import Path

import pytest
import yaml

from evalkit.judge.prompt import CLAIM_CHECK, STRICT_FAITHFULNESS, build_judge_prompt
from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_judge_ref as r
    import measure_judge_strict_2 as s
    import measure_judge_strict_4 as t
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE_TEXT = (ROOT / t.SUITE).read_text(encoding="utf-8")


def test_tasks_are_new_and_paired():
    new = load_suite(ROOT / t.SUITE)
    tasks = {mt.task_of(c.id) for c in new.cases}
    assert len(tasks) == 24
    assert len(new.cases) == 48
    for old_path in (mt.SUITE, s.SUITE):  # S6o's and S6y's tasks
        old = load_suite(ROOT / old_path).cases
        assert not tasks & {mt.task_of(c.id) for c in old}
        assert not {c.prompt for c in new.cases} & {c.prompt for c in old}
    for task in tasks:
        assert {c.language for c in new.cases if mt.task_of(c.id) == task} == {"en", "id"}
    assert all("local-knowledge" in c.tags and c.rubric.criteria for c in new.cases)
    assert SUITE_TEXT.count("# Source:") == 24  # each task's fact sheet


def test_suites_c_and_d_differ_only_by_their_flags():
    base = {c.id: c for c in load_suite(ROOT / t.SUITE).cases}
    c_dict, d_dict = t.build_suites(SUITE_TEXT)
    for path, built in ((t.SUITE_C, c_dict), (t.SUITE_D, d_dict)):
        assert yaml.safe_load((ROOT / path).read_text(encoding="utf-8")) == built
    c_cases, d_cases = load_suite(ROOT / t.SUITE_C).cases, load_suite(ROOT / t.SUITE_D).cases
    assert [x.id for x in c_cases] == [x.id for x in d_cases] == list(base)
    for c, d in zip(c_cases, d_cases, strict=True):
        a = base[c.id]
        assert c.rubric.strict_faithfulness
        assert not c.rubric.claim_check
        assert d.rubric.strict_faithfulness
        assert d.rubric.claim_check
        assert not a.rubric.strict_faithfulness
        assert not a.rubric.claim_check
        flags = {"strict_faithfulness", "claim_check"}
        assert c.rubric.model_dump(exclude=flags) == a.rubric.model_dump(exclude=flags)
        assert d.rubric.model_dump(exclude=flags) == a.rubric.model_dump(exclude=flags)
        assert c.model_dump(exclude={"rubric"}) == a.model_dump(exclude={"rubric"})
        assert d.model_dump(exclude={"rubric"}) == a.model_dump(exclude={"rubric"})
        assert STRICT_FAITHFULNESS[0] in build_judge_prompt(c, "x").user
        assert CLAIM_CHECK not in build_judge_prompt(c, "x").user
        assert CLAIM_CHECK in build_judge_prompt(d, "x").user


def judgment(faith, claims=None, error=None, raw=None):
    reply = raw if raw is not None else json.dumps({"claims": claims or [], "scores": {}})
    return {"scores": {"faithfulness": faith}, "error": error, "replies": [reply]}


@pytest.mark.parametrize(
    ("rec", "capw", "capwu"),
    [
        (judgment(5, [{"claim": "x", "verdict": "supported"}]), False, False),
        (judgment(5, [{"claim": "x", "verdict": " Wrong "}]), True, True),
        (judgment(4, [{"claim": "x", "verdict": "unsupported"}]), False, True),
        (judgment(2, [{"claim": "x", "verdict": "supported"}]), True, True),  # the score alone
        (judgment(3, raw="no json here"), False, False),  # no claims list: the score decides
        (judgment(1, raw="no json here"), True, True),
        (judgment(5, [{"claim": "x"}, "not a dict"]), False, False),  # no verdict
        # unusable: never caught, whatever the list says
        (judgment(None, [{"claim": "x", "verdict": "wrong"}], error="bad"), False, False),
        ({"scores": None, "replies": []}, False, False),
    ],
)
def test_the_cap(rec, capw, capwu):
    assert t.capped(rec, t.CAPS["capw"]) is capw
    assert t.capped(rec, t.CAPS["capwu"]) is capwu


def test_verdict_wording():
    test = {"capw_only": 12, "c_only": 2, "capw_minus_c_ci95": [0.02, 0.15]}
    assert (
        t.verdict(test, "capw", True, False)
        == "the cap on 'wrong' catches more flawed answers than C"
    )
    assert t.verdict(test, "capw", True, True).endswith("but also flags correct answers")
    fewer = {"capw_only": 1, "c_only": 9, "capw_minus_c_ci95": [-0.13, -0.02]}
    assert (
        t.verdict(fewer, "capw", True, True)
        == "the cap on 'wrong' catches fewer flawed answers than C"
    )
    narrow = {"capw_only": 5, "c_only": 4, "capw_minus_c_ci95": [-0.06, 0.08]}
    assert "by less than 10 points" in t.verdict(narrow, "capw", False, False)
    wide = narrow | {"capw_minus_c_ci95": [-0.06, 0.11]}
    assert t.verdict(wide, "capw", False, False) == "no evidence of a difference at this size"


def write_runs(out: Path, scores: dict[str, dict[str, tuple]]) -> None:
    """scores: cond -> "model/case" -> (faithfulness, claims or None)."""
    for cond, per in scores.items():
        for m in mt.MODELS:
            lines = [
                json.dumps({"id": k.split("/", 1)[1]} | judgment(f, cl))
                for k, (f, cl) in per.items()
                if k.startswith(m + "/")
            ]
            run = r.run_dir(t.JUDGE, cond, m, out)
            run.mkdir(parents=True)
            (run / "judgments.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_summary_counts_and_tests(tmp_path):
    keys = [f"{m}/en-local-{n}" for m in mt.MODELS for n in range(10)]
    bad = keys[:20]  # 20 flawed, 10 clean
    labels: dict[str, dict[str, str]] = {m: {} for m in mt.MODELS}
    for k in keys:
        m, i = k.split("/", 1)
        labels[m][i] = "W" if k in bad else "ok"
    (tmp_path / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    meta = {"stats": {}, "agreed_answers": keys[2:]}
    (tmp_path / "labels-meta.json").write_text(json.dumps(meta), encoding="utf-8")
    wrong = [{"claim": "made up", "verdict": "wrong"}]
    unsup = [{"claim": "maybe", "verdict": "unsupported"}]
    c = {k: (2 if k in bad[:4] else 5, None) for k in keys}  # C catches 4 flawed
    d = {k: (5, wrong if k in bad[:16] else unsup) for k in keys}  # the cap catches 16
    d[bad[0]] = (1, wrong)  # D's own score catches one
    d[keys[-1]] = (5, wrong)  # and the cap flags one clean answer
    write_runs(tmp_path, {"c": c, "d": d})
    key = {f"a{n:03d}": k for n, k in enumerate(keys)}
    (tmp_path / t.KEY.name).write_text(json.dumps(key), encoding="utf-8")
    notes = {"a005": {"label": "W", "wrong": [{"claim": "labelled"}]}}
    for p in t.LABELLERS:
        (tmp_path / p.name).write_text(json.dumps(notes), encoding="utf-8")
    res = t.summarise(tmp_path)
    assert res["caught_flawed"] == {"c": 4, "d": 1, "capw": 16, "capwu": 20}
    assert res["false_flags_clean"] == {"c": 0, "d": 0, "capw": 1, "capwu": 10}
    p1 = res["primaries"]["capw_vs_c"]
    assert (p1["capw_only"], p1["c_only"]) == (12, 0)
    assert p1["holm_rejected"]
    assert p1["clean_flagged"] == 1
    assert p1["verdict"] == "the cap on 'wrong' catches more flawed answers than C"  # 1/10 clean
    p2 = res["primaries"]["capwu_vs_c"]
    assert p2["verdict"].endswith("but also flags correct answers")  # 10 of 10 clean
    assert res["agreed_labels_only"]["capw_vs_c"]["n"] == 18
    assert len(res["cap_only"]) == 16  # 15 flawed the score missed, 1 clean
    assert res["cap_only"][keys[5]]["labelled_wrong"] == ["labelled", "labelled"]
    assert res["cap_only"][keys[5]]["d_wrong_claims"] == ["made up"]
    write_runs(tmp_path / "missing", {"c": dict(list(c.items())[1:]), "d": d})
    (tmp_path / "missing" / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    (tmp_path / "missing" / "labels-meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(ValueError, match="differ from the labelled"):
        t.summarise(tmp_path / "missing")


def test_run_check():
    good = judgment(5, [])
    recs = {f"k{i}": good | {"output_tokens": 300} for i in range(20)}
    assert t.run_check(recs)["ran_as_designed"]
    recs["k0"] = judgment(None, error="bad")  # unusable
    recs["k1"] = judgment(4, raw='{"claims": [')  # a reply cut off
    assert t.run_check(recs)["failed"] == ["k0", "k1"]
    assert t.run_check(recs)["ran_as_designed"]  # 2 of 20 is 10%: not over
    recs["k2"] = good | {"output_tokens": 1536}  # one request at the cap
    recs["k3"] = good | {"output_tokens": 2000, "reasks": 1}  # summed over a re-ask: not counted
    assert t.run_check(recs) == {
        "judgments": 20,
        "failed": ["k0", "k1", "k2"],
        "ran_as_designed": False,
    }


@pytest.mark.parametrize(("flagged", "tripped"), [(3, False), (4, True)])
def test_guard_is_more_than_15_percent(flagged, tripped):
    """3 of 20 clean answers flagged is 15%: held; 4 is more: tripped."""
    flawed, clean = [f"f{i}" for i in range(20)], [f"k{i}" for i in range(20)]
    caught = {
        "c": dict.fromkeys(flawed + clean, False),
        "capw": {k: k in flawed or k in clean[:flagged] for k in flawed + clean},
        "capwu": dict.fromkeys(flawed + clean, False),
    }
    got = t.run_primaries(caught, flawed, clean)["capw_vs_c"]
    assert got["holm_rejected"]
    assert got["verdict"].endswith("but also flags correct answers") is tripped
