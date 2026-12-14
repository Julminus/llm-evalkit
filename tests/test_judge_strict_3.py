"""S6z: the claim check (rubric.claim_check), suite D, the reworded A' and the registered tests."""

import json
import runpy
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from evalkit.judge import prompt as p
from evalkit.judge.parse import parse_judgment
from evalkit.judge.prompt import CLAIM_CHECK, STRICT_FAITHFULNESS, build_judge_prompt
from evalkit.schema import Dimension, EvalCase, Rubric, Suite, load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_judge_ref as r
    import measure_judge_strict_2 as s
    import measure_judge_strict_3 as z
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

FAITH = Dimension.FAITHFULNESS


def case(**rubric: object) -> EvalCase:
    data = {"id": "c1", "language": "en", "prompt": "Where is Kelimutu?"}
    return EvalCase.model_validate(data | {"rubric": {"criteria": ["x"], **rubric}})


def test_claim_check_adds_the_step_and_the_claims_list_only():
    plain = build_judge_prompt(case(), "r").user
    claims = build_judge_prompt(case(claim_check=True), "r").user
    assert CLAIM_CHECK not in plain
    assert '"claims"' not in plain
    q = p.QUESTIONS[FAITH]
    assert f"faithfulness: {q} {CLAIM_CHECK}" in claims
    assert claims.count(CLAIM_CHECK) == 1
    assert "claims first, then rationale:\n" + '{"claims": [{"claim": ' in claims
    # everything else is the same prompt
    back = claims.replace(f" {CLAIM_CHECK}", "").replace(
        "claims first, then rationale:", "rationale first:"
    )
    back = back.replace(p._output_shape(list(Dimension), True), p._output_shape(list(Dimension)))
    assert back == plain
    assert build_judge_prompt(case(claim_check=False), "r").user == plain


def test_claim_check_stacks_on_the_strict_scale():
    user = build_judge_prompt(case(strict_faithfulness=True, claim_check=True), "r").user
    assert f"faithfulness: {STRICT_FAITHFULNESS[0]} {CLAIM_CHECK}" in user
    assert "  2 = " + STRICT_FAITHFULNESS[1][1] in user


def test_claim_check_flag_is_left_out_of_dumps_and_needs_faithfulness():
    assert "claim_check" not in Rubric().model_dump_json()
    assert "claim_check" not in Rubric(claim_check=False).model_dump()
    assert Rubric(claim_check=True).model_dump()["claim_check"] is True
    assert Rubric.model_validate(Rubric(claim_check=True).model_dump()).claim_check
    with pytest.raises(ValidationError, match="claim_check needs faithfulness"):
        Rubric(claim_check=True, dimensions=["helpfulness"])
    assert Rubric(claim_check=False, dimensions=["helpfulness"])


def test_a_reply_with_claims_parses_to_the_same_judgment():
    body = '"rationale": "ok", "scores": {"faithfulness": 2}, "failure_modes": []}'
    listed = '{"claims": [{"claim": "Kelimutu is on Flores", "verdict": "supported"}], ' + body
    assert parse_judgment(listed, [FAITH]) == parse_judgment("{" + body, [FAITH])
    rec = {"replies": ["junk", listed]}
    assert z.claims_of(rec) == [{"claim": "Kelimutu is on Flores", "verdict": "supported"}]
    assert z.claims_of({"replies": ["{" + body]}) is None
    assert z.claims_of({"replies": ["not json"]}) is None
    assert z.claims_of({"replies": []}) is None
    assert z.claims_of({"replies": ['{"claims": ["loose", {"claim": "x"}]}']}) == [{"claim": "x"}]


def test_suite_d_is_suite_c_plus_the_claim_check():
    c = {x.id: x for x in load_suite(ROOT / s.SUITE_C).cases}
    d = Suite.model_validate(z.build_suite_d((ROOT / s.SUITE_C).read_text(encoding="utf-8")))
    assert [x.id for x in d.cases] == list(c)
    for x in d.cases:
        assert x.rubric.claim_check
        assert x.rubric.strict_faithfulness
        assert not c[x.id].rubric.claim_check
        assert x.model_dump(exclude={"rubric"}) == c[x.id].model_dump(exclude={"rubric"})
        assert x.rubric.model_dump(exclude={"claim_check"}) == c[x.id].rubric.model_dump()
    committed = yaml.safe_load((ROOT / z.SUITE_D).read_text(encoding="utf-8"))
    assert committed == z.build_suite_d((ROOT / s.SUITE_C).read_text(encoding="utf-8"))


def test_reworded_wording_is_new_words_of_about_the_same_length():
    q, anchors = z.REWORDED
    old_q, old = p.QUESTIONS[FAITH], p.ANCHORS[FAITH]
    assert len(anchors) == 5
    assert q != old_q
    assert all(new != was for new, was in zip(anchors, old, strict=True))
    total = len(q) + sum(map(len, anchors))
    old_total = len(old_q) + sum(map(len, old))
    assert abs(total - old_total) / old_total < 0.15


def test_reworded_entry_swaps_only_the_faithfulness_wording(monkeypatch):
    monkeypatch.setitem(p.QUESTIONS, FAITH, p.QUESTIONS[FAITH])  # restored after the test
    monkeypatch.setitem(p.ANCHORS, FAITH, p.ANCHORS[FAITH])
    x = {c.id: c for c in load_suite(ROOT / s.SUITE).cases}["en-local-kelimutu"]

    def block(question, anchors):
        lines = [f"faithfulness: {question}"]
        return "\n".join(lines + [f"  {n} = {a}" for n, a in reversed(list(enumerate(anchors, 1)))])

    before = build_judge_prompt(x, "r").user
    old = block(p.QUESTIONS[FAITH], p.ANCHORS[FAITH])
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    runpy.run_path(str(ROOT / "scripts" / "evalkit_reworded.py"), run_name="not_main")
    after = build_judge_prompt(x, "r").user
    assert old in before
    assert after == before.replace(old, block(*z.REWORDED))


def test_stamp_reworded_records_the_wording(tmp_path):
    for m in mt.MODELS:
        d = r.run_dir(z.JUDGE, "a2", m, tmp_path)
        d.mkdir(parents=True)
        (d / "provenance.json").write_text('{"problems": []}', encoding="utf-8")
    z.stamp_reworded(tmp_path)
    prov = json.loads(
        (r.run_dir(z.JUDGE, "a2", mt.MODELS[0], tmp_path) / "provenance.json").read_text()
    )
    assert prov["problems"] == []
    assert len(prov["faithfulness_wording"]["sha256_16"]) == 16


def caught_sets(**conds: set[str]) -> dict[str, dict[str, bool]]:
    keys = [f"m/f{n}" for n in range(40)] + [f"m/ok{n}" for n in range(10)]
    return {c: {k: k in hits for k in keys} for c, hits in conds.items()}


BAD = [f"m/f{n}" for n in range(40)]
OK = [f"m/ok{n}" for n in range(10)]


def test_primaries_holm_and_the_registered_wording():
    base = {f"m/f{n}" for n in range(5)}
    c = base | {f"m/f{n}" for n in range(5, 20)}  # C: 15 more than A and A'
    d = c | {f"m/f{n}" for n in range(20, 26)}  # D: 6 more than C (p = 0.031, not after Holm)
    got = z.run_primaries(caught_sets(a=base, a2=base, c=c, d=d), BAD, OK)
    assert got["a2_vs_a"]["verdict"] == "no evidence of a difference at this size"
    assert got["a2_vs_a"]["mcnemar_p"] == 1.0
    assert got["c_vs_a2"]["verdict"] == "C catches more flawed answers than A'"
    assert (got["c_vs_a2"]["c_only"], got["c_vs_a2"]["a2_only"]) == (15, 0)
    assert got["d_vs_c"]["mcnemar_p"] == pytest.approx(2 / 64)
    assert not got["d_vs_c"]["holm_rejected"]  # 0.031 > 0.05 / 2 at Holm's second step
    assert got["d_vs_c"]["holm_p"] == pytest.approx(2 * 2 / 64)
    assert got["d_vs_c"]["holm_level"] == 0.025
    assert got["a2_vs_a"]["holm_p"] == 1.0
    assert got["a2_vs_a"]["holm_level"] is None  # Holm stopped at D vs C
    assert got["a2_vs_a"]["ci_at_holm_level"] is None
    lo, hi = got["d_vs_c"]["ci_at_holm_level"]
    assert lo < got["d_vs_c"]["d_minus_c_ci95"][0]  # wider than the 95% interval
    assert hi > got["d_vs_c"]["d_minus_c_ci95"][1]
    assert got["d_vs_c"]["verdict"] == "no evidence of a difference at this size"
    d_more = c | {f"m/f{n}" for n in range(20, 30)}  # 10 vs 0: p = 0.002
    got = z.run_primaries(caught_sets(a=base, a2=base, c=c, d=d_more), BAD, OK)
    assert got["d_vs_c"]["verdict"] == "D catches more flawed answers than C"
    noisy = d_more | {"m/ok0", "m/ok1"}  # 2 of 10 clean flagged: above 15%
    got = z.run_primaries(caught_sets(a=base, a2=base, c=c, d=noisy), BAD, OK)
    assert got["d_vs_c"]["verdict"] == (
        "D catches more flawed answers than C but also flags correct answers"
    )
    fewer = c - {f"m/f{n}" for n in range(5, 20)}  # A' catches 15 fewer... as C here
    got = z.run_primaries(caught_sets(a=c, a2=fewer, c=c, d=c), BAD, OK)
    assert got["a2_vs_a"]["verdict"] == (
        "the rewording alone changes the catch rate (A' catches fewer than A)"
    )
    # the guard is never applied to A' against A
    got = z.run_primaries(caught_sets(a=base, a2=c | set(OK), c=c, d=c), BAD, OK)
    assert got["a2_vs_a"]["verdict"] == (
        "the rewording alone changes the catch rate (A' catches more than A)"
    )


def test_score_changes_and_run_health():
    x, y = {"k1": 3, "k2": 2, "k3": None}, {"k1": 2, "k2": 2, "k3": 5}
    assert z.score_changes(x, y) == {
        "answers": 3,
        "score_changed": 2,
        "flag_changed": 1,
        "second_higher": 0,
        "second_lower": 1,
    }
    recs = {
        "k1": {
            "scores": {"faithfulness": 2},
            "reasks": 1,
            "output_tokens": 1536,
            "input_tokens": 9,
            "replies": ['{"a": 1', '{"a": 1}  '],
        },
        "k2": {"error": "unusable", "reasks": 2, "output_tokens": None, "input_tokens": None},
    }
    h = z.run_health(recs, 1536)
    assert h == {
        "unusable": ["k2"],
        "reasked": 2,
        "at_token_cap": 1,
        "replies": 2,
        "replies_not_closed": 1,
        "max_output_tokens_summed": 1536,
        "max_input_tokens_summed": 9,
        "max_input_tokens_no_reask": 0,
        "max_output_tokens_no_reask": 0,
    }


def test_claim_detail_counts_how_d_used_its_list():
    def rec(score, *verdicts):
        claims = [{"claim": "x", "verdict": v} for v in verdicts]
        body = {"claims": claims, "rationale": "r", "scores": {"faithfulness": score}}
        return {"scores": {"faithfulness": score}, "replies": [json.dumps(body)]}

    d = {"b1": rec(2, "wrong"), "b2": rec(5, "wrong"), "b3": rec(2, "supported"), "ok": rec(5)}
    got = z.claim_detail(d, {"b1": 5, "b2": 5, "b3": 3, "ok": 5}, {"b1", "b2", "b3"})
    assert got == {
        "with_claims_list": 4,
        "claims_listed_mean": 1.0,
        "marked_a_claim_wrong": 2,
        "marked_a_claim_wrong_flawed": 2,
        "marked_wrong_but_scored_above_cut": 1,
        "caught_without_a_wrong_claim": 1,
        "flawed_c_scored_5": 2,
        "of_those_caught_by_d": 1,
        "of_those_with_a_claim_marked_wrong": 2,
    }


def test_summary_needs_every_labelled_answer(tmp_path, monkeypatch):
    m = mt.MODELS[0]
    labels = {m: {"en-local-x": "W", "en-local-y": "ok"}} | {x: {} for x in mt.MODELS[1:]}
    s6y = tmp_path / "s6y"
    s6y.mkdir()
    (s6y / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    meta = {"stats": {}, "agreed_answers": [f"{m}/en-local-x", f"{m}/en-local-y"]}
    (s6y / "labels-meta.json").write_text(json.dumps(meta), encoding="utf-8")
    monkeypatch.setattr(z.s, "OUT", s6y)
    scores = {"a": 3, "a2": 3, "c": 2, "d": 2}
    for c in z.CONDS:
        for model in mt.MODELS:
            run = r.run_dir(z.JUDGE, c, model, tmp_path)
            run.mkdir(parents=True)
            rows = [{"id": i, "scores": {"faithfulness": scores[c]}} for i in labels[model]]
            (run / "judgments.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
            if c in ("a", "c"):  # S6y's runs, for the reproduction count
                old = r.run_dir(z.JUDGE, c, model, s6y)
                old.mkdir(parents=True)
                (old / "judgments.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    res = z.summarise(tmp_path)
    assert res["caught_flawed"] == {"a": 0, "a2": 0, "c": 1, "d": 1}
    assert res["false_flags_clean"] == {"a": 0, "a2": 0, "c": 1, "d": 1}
    assert res["score_changes"]["a_vs_s6y_a"]["score_changed"] == 0
    assert res["caught_flawed_by_group"]["/en-"] == {"a": 0, "a2": 0, "c": 1, "d": 1, "flawed": 1}
    assert res["caught_flawed_by_group"]["/id-"]["flawed"] == 0
    assert res["flawed_score_moves_c_to_d"] == {"2->2": 1}
    assert res["agreed_false_flags_clean"] == {"a": 0, "a2": 0, "c": 1, "d": 1}
    assert res["per_answer"][f"{m}/en-local-x"] == {"flawed": True, "a": 3, "a2": 3, "c": 2, "d": 2}
    (r.run_dir(z.JUDGE, "d", m, tmp_path) / "judgments.jsonl").write_text("")
    with pytest.raises(ValueError, match="differ from the labelled"):
        z.summarise(tmp_path)


def test_cmd_judge_entry_and_token_cap_reach_the_command(tmp_path, monkeypatch):
    calls: list[list[str]] = []

    async def no_server(host):
        return None

    def fake_run(cmd, **kw):
        calls.append(cmd)
        out = tmp_path / cmd[cmd.index("--run-id") + 1]
        out.mkdir()
        manifest = {"status": "complete", "isolate": True, "counts": {}, "duration_s": 1}
        (out / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return type("Done", (), {"returncode": 0, "stderr": ""})()

    log = tmp_path / "server.log"
    log.write_text("", encoding="utf-8")
    monkeypatch.setattr(r, "fresh", no_server)
    monkeypatch.setattr(r.subprocess, "run", fake_run)
    monkeypatch.setattr(r, "read_from", lambda path, at: "prompt cache is disabled" * (path == log))
    monkeypatch.setattr(r.mt, "WATCHDOG_LOG", tmp_path / "none.log")
    suites = {"a": Path("a.yaml"), "a2": Path("a.yaml"), "d": Path("d.yaml")}
    r.cmd_judge(
        "http://h", log, z.JUDGE, mt.MODELS[:1], suites, tmp_path, ["x1"], tmp_path,
        None, {"a2": ["py", "wrap.py"]}, {"d": 1536},
    )  # fmt: skip
    a, a2, d = calls
    assert a[1:4] == ["-m", "evalkit", "judge"]
    assert a[a.index("--max-tokens") + 1] == "1024"
    assert a2[:3] == ["py", "wrap.py", "judge"]
    assert a2[3] == a[4] == "a.yaml"
    assert d[d.index("--max-tokens") + 1] == "1536"


def test_holm_adjusted_is_monotone_and_capped():
    got = z.holm_adjusted({"x": 0.01, "y": 0.04, "z": 0.03})
    assert got == pytest.approx({"x": 0.03, "z": 0.06, "y": 0.06})
    assert z.holm_adjusted({"x": 0.6, "y": 0.9}) == {"x": 1.0, "y": 1.0}
