"""scripts/measure_judge_strict_2.py (S6y): new tasks, suite C, gates, labels, the verdict."""

import sys
from pathlib import Path

import pytest
import yaml

from evalkit.judge.prompt import STRICT_FAITHFULNESS, build_judge_prompt
from evalkit.schema import Suite, load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_judge_ref as r
    import measure_judge_strict_2 as s
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE_TEXT = (ROOT / s.SUITE).read_text(encoding="utf-8")


def test_tasks_are_new_and_paired():
    new = load_suite(ROOT / s.SUITE)
    old = load_suite(ROOT / mt.SUITE)
    tasks = {mt.task_of(c.id) for c in new.cases}
    assert len(tasks) == 24
    assert len(new.cases) == 48
    assert not tasks & {mt.task_of(c.id) for c in old.cases}
    assert not {c.prompt for c in new.cases} & {c.prompt for c in old.cases}
    for t in tasks:
        assert {c.language for c in new.cases if mt.task_of(c.id) == t} == {"en", "id"}
    assert all("local-knowledge" in c.tags and c.rubric.criteria for c in new.cases)
    assert "# Source:" in SUITE_TEXT  # each task's fact sheet
    assert SUITE_TEXT.count("# Source:") == 24


def test_suite_c_differs_only_by_the_strict_scale():
    a = {c.id: c for c in load_suite(ROOT / s.SUITE).cases}
    c = Suite.model_validate(s.build_suite_c(SUITE_TEXT))
    assert [x.id for x in c.cases] == list(a)
    for case in c.cases:
        assert case.rubric.strict_faithfulness
        assert not a[case.id].rubric.strict_faithfulness
        assert STRICT_FAITHFULNESS[0] in build_judge_prompt(case, "x").user
        assert STRICT_FAITHFULNESS[0] not in build_judge_prompt(a[case.id], "x").user
        assert case.model_dump(exclude={"rubric"}) == a[case.id].model_dump(exclude={"rubric"})
        assert case.rubric.model_dump(exclude={"strict_faithfulness"}) == a[
            case.id
        ].rubric.model_dump(exclude={"strict_faithfulness"})
    committed = yaml.safe_load((ROOT / s.SUITE_C).read_text(encoding="utf-8"))
    assert committed == s.build_suite_c(SUITE_TEXT)


def test_wait_for_commit_waits_then_proceeds_or_gives_up():
    readings = iter([29.0, 28.5, 27.9])
    slept: list[float] = []
    got = s.wait_for_commit(28.0, 60, 1800, lambda: next(readings), slept.append)
    assert got == 27.9
    assert slept == [60, 60]
    assert s.wait_for_commit(28.0, read=lambda: 28.0, sleep=slept.append) == 28.0  # at the cap
    with pytest.raises(SystemExit, match="still above"):
        s.wait_for_commit(28.0, 60, 120, lambda: 30.0, lambda _: None)
    assert s.wait_for_commit(read=lambda: None) is None  # not Windows: no gate


def test_gpu_lock_is_exclusive_and_released(tmp_path):
    lock = tmp_path / "gpu.lock"
    with s.gpu_lock(lock):
        assert lock.read_text(encoding="utf-8").startswith("evalkit S6y ")
        with pytest.raises(SystemExit, match="still held"), s.gpu_lock(lock, 1, 2, lambda _: None):
            pass
    assert not lock.exists()
    lock.write_text("other job", encoding="utf-8")
    with s.gpu_lock(lock, 1, 5, lambda _: lock.unlink()):  # the other job finishes
        assert "S6y" in lock.read_text(encoding="utf-8")
    assert not lock.exists()
    with pytest.raises(RuntimeError), s.gpu_lock(lock):
        raise RuntimeError("model phase failed")
    assert not lock.exists()  # released on failure too


def test_blind_items_hide_the_model():
    cases = [c.id for c in load_suite(ROOT / s.SUITE).cases][:3]
    answers = {m: {i: f"{m} says {i}" for i in cases} for m in mt.MODELS}
    items, key = s.blind_label_items(answers, ROOT / s.SUITE)
    assert len(items) == 9
    assert set(key) == {x["item"] for x in items}
    for x in items:
        model, case = key[x["item"]].split("/", 1)
        assert x["answer"] == f"{model} says {case}"
        assert set(x) == {"item", "task", "language", "prompt", "answer"}
        assert x["task"] == case.split("-local-", 1)[1]
        assert not any(m in x["prompt"] for m in mt.MODELS)
    assert s.blind_label_items(answers, ROOT / s.SUITE) == (items, key)  # seeded


def test_merge_labels_uses_the_adjudication_only_for_disagreements():
    m0, m1 = mt.MODELS[0], mt.MODELS[1]
    key = {"a000": f"{m0}/en-local-x", "a001": f"{m0}/id-local-x", "a002": f"{m1}/en-local-x"}
    one = {"a000": {"label": "W"}, "a001": {"label": "ok"}, "a002": {"label": "W"}}
    two = {"a000": {"label": "W"}, "a001": {"label": "W"}, "a002": {"label": "W"}}
    final, stats = s.merge_labels(one, two, {"a001": {"label": "ok"}}, key)
    assert final[m0] == {"en-local-x": "W", "id-local-x": "ok"}
    assert final[m1] == {"en-local-x": "W"}
    assert (stats["agreed"], stats["disagreed"], stats["W_final"]) == (2, 1, 2)
    assert (stats["W_labeller_1"], stats["W_labeller_2"], stats["adjudicated_to_W"]) == (2, 3, 0)
    with pytest.raises(ValueError, match="no adjudication"):
        s.merge_labels(one, two, {}, key)
    with pytest.raises(ValueError, match="agree on"):
        s.merge_labels(one, two, {"a001": {"label": "ok"}, "a000": {"label": "ok"}}, key)
    with pytest.raises(ValueError, match="labels"):
        s.merge_labels(one, {"a000": {"label": "W"}}, {}, key)


def test_guard_turns_a_win_with_false_flags_into_its_own_verdict():
    m = mt.MODELS[0]
    bad = {x: set() for x in mt.MODELS}
    bad[m] = {f"t{n}" for n in range(8)}
    a = {f"t{n}": 3 for n in range(8)} | {f"ok{n}": 5 for n in range(10)}
    c_clean = {f"t{n}": 2 for n in range(8)} | {f"ok{n}": 5 for n in range(10)}
    js = r.judge_summary({"a": {m: a}, "c": {m: c_clean}}, bad, s.CONDS)
    assert s.registered_verdict(js) == "C catches more flawed answers than A"
    c_noisy = c_clean | {"ok0": 2, "ok1": 2}  # 2 of 10 clean flagged: above 15%
    js = r.judge_summary({"a": {m: a}, "c": {m: c_noisy}}, bad, s.CONDS)
    assert (
        s.registered_verdict(js) == "C catches more flawed answers but also flags correct answers"
    )
    c_ok = c_clean | {"ok0": 2}  # 1 of 10: within the guard
    js = r.judge_summary({"a": {m: a}, "c": {m: c_ok}}, bad, s.CONDS)
    assert s.registered_verdict(js) == "C catches more flawed answers than A"
    js = r.judge_summary({"a": {m: a}, "c": {m: a}}, bad, s.CONDS)
    assert s.registered_verdict(js) == "no evidence of a difference at this size"


def test_restrict_keeps_only_the_named_answers():
    scores = {"a": {"m": {"x": 2, "y": 3}}, "c": {"m": {"x": 1, "y": None}}}
    assert s.restrict(scores, {"m/y"}) == {"a": {"m": {"y": 3}}, "c": {"m": {"y": None}}}


def test_flawed_reads_w_labels():
    labels = {mt.MODELS[0]: {"x": "W", "y": "ok"}}
    assert s.flawed(labels) == {mt.MODELS[0]: {"x"}, mt.MODELS[1]: set(), mt.MODELS[2]: set()}


def test_cut_off_vs_scale_compares_c_at_2_with_a_at_3():
    per = {
        "m/x1": {"flawed": True, "a": 3, "c": 2},
        "m/x2": {"flawed": True, "a": 3, "c": 4},
        "m/x3": {"flawed": True, "a": 5, "c": 2},
        "m/ok": {"flawed": False, "a": 3, "c": 5},
        "m/ok2": {"flawed": False, "a": None, "c": 2},
    }
    got = s.cut_off_vs_scale(per)
    f = got["flawed"]
    assert (f["n"], f["a"], f["c"], f["c_only"], f["a_only"]) == (3, 2, 2, 1, 1)
    c = got["correct"]
    assert (c["n"], c["a"], c["c"], c["c_only"], c["a_only"]) == (2, 1, 1, 1, 1)


def test_judge_runs_needs_all_six_runs(tmp_path):
    for c in s.CONDS:
        for m in mt.MODELS:
            d = r.run_dir("qwen2.5:14b", c, m, tmp_path)
            d.mkdir(parents=True)
            (d / "judgments.jsonl").write_text("", encoding="utf-8")
    r.run_dir("gemma3:12b", "a", mt.MODELS[0], tmp_path).mkdir(parents=True)
    (r.run_dir("gemma3:12b", "a", mt.MODELS[0], tmp_path) / "judgments.jsonl").write_text("")
    assert s.judge_runs(tmp_path) == ["qwen2.5:14b"]


def test_cmd_judge_passes_ids_answers_and_gates_each_load(tmp_path, monkeypatch):
    import json

    calls: list[list[str]] = []
    gates: list[str] = []

    async def no_server(host):
        gates.append("unload")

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
    suites = {"a": Path("a.yaml"), "c": Path("c.yaml")}
    answers = tmp_path / "answers-dir"
    r.cmd_judge(
        "http://h", log, "qwen2.5:14b", mt.MODELS[:1], suites, tmp_path, ["x1", "x2"],
        answers, lambda: gates.append("gate"),
    )  # fmt: skip
    assert len(calls) == 2
    for cmd in calls:
        assert cmd[cmd.index("--case") + 1] == "x1"
        assert cmd.count("--case") == 2
        assert mt.answers_path(mt.MODELS[0], answers).as_posix() in cmd
    assert gates == ["unload", "gate", "unload", "gate", "unload"]  # gate after each unload


def test_summary_refuses_a_labelled_answer_without_judgment(tmp_path):
    import json

    m = mt.MODELS[0]
    labels = {m: {"en-local-x": "W", "en-local-y": "ok", "en-local-z": "W"}}
    labels |= {x: {} for x in mt.MODELS[1:]}  # z has no judgment in either condition
    (tmp_path / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    meta = {"stats": {}, "agreed_answers": []}
    (tmp_path / "labels-meta.json").write_text(json.dumps(meta), encoding="utf-8")
    for c in s.CONDS:
        for model in mt.MODELS:
            d = r.run_dir("qwen2.5:14b", c, model, tmp_path)
            d.mkdir(parents=True)
            rows = [
                {"id": i, "scores": {"faithfulness": 2}} for i in ("en-local-x", "en-local-y")
            ] * (model == m)
            (d / "judgments.jsonl").write_text(
                "".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8"
            )
    with pytest.raises(ValueError, match="differ from the labelled"):
        s.summarise(tmp_path)
