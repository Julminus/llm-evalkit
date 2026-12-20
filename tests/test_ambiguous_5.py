"""scripts/measure_ambiguous_5.py (S6al): S6ak's ask arms in four other models."""

import json
import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_ambiguous as a
    import measure_ambiguous_3 as c
    import measure_ambiguous_4 as d
    import measure_ambiguous_5 as e
    import measure_judge_strict_2 as s2
    import measure_traps as mt
    import measure_traps_3_models as t3
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / e.SUITE)
TASKS = sorted({mt.task_of(x.id) for x in SUITE.cases})


def test_s6ak_suite_and_sentences_unchanged_and_models_pinned():
    assert e.SUITE == d.SUITE
    assert t3.prompts_sha256(SUITE) == e.PROMPTS_SHA256
    assert len(TASKS) == 64
    assert e.ARMS == {"en-ask": ("en", c.ASK_EN), "id-ask": ("id", c.ASK_ID)}
    assert list(e.DIGESTS) == e.MODELS
    assert e.MODELS[:2] == list(e.FOR_INDONESIAN)
    assert d.MODEL not in e.MODELS  # llama3.1:8b is the comparison, not re-run
    assert e.LLAMA == d.MODEL
    assert all("/" not in m for m in [*e.MODELS, e.LLAMA])  # the label key's separator
    assert e.DIGESTS["qwen2.5:7b"] == a.DIGESTS["qwen2.5:7b"]
    assert e.DIGESTS["aya-expanse:8b"] == t3.DIGESTS["aya-expanse:8b"]


def answers(models=None, echo=0):
    """model -> arm -> case -> text; in each model's id-ask arm the first `echo` tasks (in
    TASKS order) echo S6aj's last words."""
    return {
        m: {
            arm: {
                x.id: "Maksud saya yang mana."
                if arm == "id-ask" and TASKS.index(mt.task_of(x.id)) < echo
                else f"{m} {arm} {x.id}"
                for x in d.arm_suite(SUITE, arm).cases
            }
            for arm in e.ARMS
        }
        for m in (models or e.MODELS)
    }


def test_blind_items_hide_model_and_arm_and_round_trip():
    items, key = e.blind_items(SUITE, answers([*e.MODELS, e.LLAMA]))
    assert len(items) == len(key) == 640
    assert sum(i["language"] == "id" for i in items) == 320
    bare = {x.id: x.prompt for x in SUITE.cases}
    for it in items:
        assert set(it) == {"item", "language", "prompt", "readings", "answer"}
        m, arm, case = key[it["item"]].split("/")
        assert it["answer"] == f"{m} {arm} {case}"
        assert it["prompt"] == bare[case]
    assert e.blind_items(SUITE, answers([*e.MODELS, e.LLAMA]))[1] == key  # fixed seed
    assert {k.split("/")[0] for k in key.values()} == {*e.MODELS, e.LLAMA}


def test_llama_s6ak_answers_are_loaded_as_committed():
    ans = e.llama_answers(ROOT / d.OUT)
    assert {arm: len(x) for arm, x in ans.items()} == {"en-ask": 64, "id-ask": 64}


def test_quarters_and_the_start_limit():
    assert e.quarters(640) == [(0, 159), (160, 319), (320, 479), (480, 639)]
    assert e.quarters(320) == [(0, 79), (80, 159), (160, 239), (240, 319)]
    assert e.quarters(10) == [(0, 2), (3, 5), (6, 8), (9, 9)]
    from datetime import datetime

    assert not e.past_start_limit(datetime(2026, 12, 20, 11, 29, 59))
    assert e.past_start_limit(datetime(2026, 12, 20, 11, 30))


def labels(counts, offset=None):
    """model -> "<arm>/<case>" -> label; model m's arm notices counts[m][arm] tasks from task
    offset[m][arm] (default 0)."""
    offset = offset or {}
    return {
        m: {
            f"{arm}/{lang}-{t}": "yes"
            if 0 <= i - offset.get(m, {}).get(arm, 0) < per[arm]
            else "no"
            for arm, (lang, _) in e.ARMS.items()
            for i, t in enumerate(TASKS)
        }
        for m, per in counts.items()
    }


def same(en, id_, models=None):
    return {m: {"en-ask": en, "id-ask": id_} for m in (models or e.MODELS)}


def test_per_model_readings_and_holm_over_the_models():
    st = e.tests(labels(same(54, 24)), answers(), None)
    assert set(st["family"]) == set(e.MODELS)
    for r in st["family"].values():
        assert (r["first_only"], r["second_only"]) == (30, 0)
        assert r["holm_rejected"]
        assert r["status"] == "gap"
        assert r["reading"].startswith("shown")
    assert st["shown_in"] == "the gap was shown in 4 of 4 models"
    assert st["overall"].startswith("not llama3.1:8b's alone")
    st = e.tests(labels(same(50, 50)), answers(), None)
    assert {r["status"] for r in st["family"].values()} == {"closed"}
    assert st["overall"].startswith("points at llama3.1:8b")
    st = e.tests(labels(same(10, 40)), answers(), None)
    assert {r["status"] for r in st["family"].values()} == {"reversed"}
    assert st["overall"] == "mixed: see the per-model readings"


def test_overall_branches():
    ind, other = e.FOR_INDONESIAN, ("qwen2.5:7b", "gemma3:12b")
    both = dict.fromkeys(ind, "closed")
    assert e.overall({**both, other[0]: "gap", other[1]: "unclear"}).startswith(
        "points at the models"
    )
    assert e.overall({**both, **dict.fromkeys(other, "closed")}).startswith("points at llama")
    assert e.overall({**both, other[0]: "unclear", other[1]: "closed"}).startswith("mixed")
    assert e.overall({ind[0]: "gap", ind[1]: "closed"}).startswith("mixed")
    assert e.overall({ind[0]: "gap"}).startswith("mixed")  # aya not analysed
    assert e.overall({**dict.fromkeys(ind, "gap"), other[0]: "closed"}).startswith("not llama")
    assert e.overall({**both, **dict.fromkeys(other, "closed"), ind[0]: "floor"}).startswith(
        "mixed"
    )
    assert e.overall(both).startswith("mixed")  # two models analysed: not "points at llama"
    assert e.overall({**both, other[0]: "closed"}).startswith("mixed")
    # cases 2 and 3 need llama3.1:8b's own gap back under this pass's labels
    four = {**both, **dict.fromkeys(other, "closed")}
    assert e.overall(four, llama_gap=True).startswith("points at llama")
    assert e.overall(four, llama_gap=False) == e.LLAMA_GONE
    assert e.overall({**both, other[0]: "gap"}, llama_gap=False) == e.LLAMA_GONE
    assert e.overall(dict.fromkeys(ind, "gap"), llama_gap=False).startswith("not llama")


def test_floor_note_and_floor_does_not_count_as_closed():
    st = e.tests(labels(same(5, 5)), answers(), None)
    for r in st["family"].values():
        assert r["status"] == "closed"
        assert "floor note: English noticed only 5 of 64" in r["reading"]
    assert st["overall"] == "mixed: see the per-model readings"
    st = e.tests(labels(same(32, 32)), answers(), None)  # at the floor: no note
    assert all("floor" not in r["reading"] for r in st["family"].values())
    assert st["overall"].startswith("points at llama3.1:8b")


def test_holm_uses_the_unrounded_p_over_four(monkeypatch):
    lab = labels({**same(50, 50), "sailor2:8b": {"en-ask": 54, "id-ask": 24}})
    for p, rejected in ((0.0125, True), (0.012501, False)):  # 0.05 / 4
        monkeypatch.setattr(e.mt, "mcnemar_p", lambda x, y, p=p: p if (x, y) == (30, 0) else 1.0)
        fam = e.tests(lab, answers(), None)["family"]
        assert fam["sailor2:8b"]["holm_rejected"] is rejected
    # at 0.02 nothing is rejected (first step 0.05 / 4): readings follow Holm, not p < 0.05
    monkeypatch.setattr(e.mt, "mcnemar_p", lambda x, y: 0.02)
    st = e.tests(lab, answers(), None)
    assert not any(r["holm_rejected"] for r in st["family"].values())
    assert st["family"]["sailor2:8b"]["status"] == "unclear"


def test_a_model_left_out_part_way_is_not_analysed(tmp_path):
    for m, per in answers(e.MODELS[:2]).items():
        for arm, x in per.items():
            p = mt.answers_path(m, tmp_path / arm)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in x.items()))
    only_en = mt.answers_path(e.MODELS[2], tmp_path / "en-ask")
    only_en.write_text(json.dumps({"id": "en-x", "response": "y"}) + "\n")
    # aya's id-ask load failed a check after its file was written: it drops out too
    loads = [
        {"model": m, "arm": arm, "valid": (m, arm) != (e.MODELS[1], "id-ask")}
        for m in e.MODELS[:2]
        for arm in e.ARMS
    ]
    loads.append({"model": e.MODELS[2], "arm": "en-ask", "valid": True})
    assert e.answered(tmp_path) == {}  # no answers-run.json: the step refused, none valid
    run = {"loads": loads, "stopped": "x: 2 cache-off lines"}
    (tmp_path / "answers-run.json").write_text(json.dumps(run))
    assert list(e.answered(tmp_path)) == e.MODELS[:1]
    nr = e.not_run(tmp_path)["not_run"]
    assert nr[e.MODELS[1]] == nr[e.MODELS[2]] == "an invalid load (x: 2 cache-off lines)"
    assert nr[e.MODELS[3]] == "not started (x: 2 cache-off lines)"
    loads[3]["valid"] = True  # aya id-ask
    (tmp_path / "answers-run.json").write_text(json.dumps(run))
    assert list(e.answered(tmp_path)) == e.MODELS[:2]
    st = e.tests(labels(same(54, 24, e.MODELS[:2])), e.answered(tmp_path), None)
    assert st["shown_in"] == "the gap was shown in 2 of 2 models"


def test_without_leaning_rows_carry_a_status_and_agreement():
    st = e.tests(labels(same(54, 24)), answers(), None)
    for m in e.MODELS:
        row = st["without_leaning_tasks"][m]
        assert row["tasks"] == 64 - len(d.LEANING)
        assert row["status"] in {"gap", "reversed", "closed", "unclear"}
        assert row["agrees_with_full_test"] == (row["status"] == "gap")


def test_task_missing_drops_out_of_that_models_test_only():
    lab = labels(same(54, 24))
    del lab["aya-expanse:8b"][f"id-ask/id-{TASKS[0]}"]
    st = e.tests(lab, answers(), None)
    assert st["answers"]["aya-expanse:8b"] == {"en-ask": 64, "id-ask": 63}
    assert st["family"]["aya-expanse:8b"]["tasks"] == 63
    assert st["family"]["sailor2:8b"]["tasks"] == 64


def test_echoes_and_gap_vs_llama_are_descriptive():
    lab = labels(same(54, 24))
    llama = e.noticed(labels({"x": {"en-ask": 54, "id-ask": 44}})["x"])
    st = e.tests(lab, answers(echo=30), llama)
    assert "llama3.1:8b_this_pass" not in st["descriptive"]  # S6ak's labels as the reference
    # first 30 id-ask answers echo; tasks 0-23 are labelled yes, so 24-29 are empty echoes
    assert st["descriptive"]["echoes_id_ask"]["sailor2:8b"] == {"echoes": 30, "empty_echoes": 6}
    g = st["descriptive"]["gap_minus_llama_gap"]["gemma3:12b"]
    # model gap on tasks 24-53, llama's on 44-53: the model's larger on 24-43
    assert (g["tasks"], g["model_gap_larger"], g["llama_gap_larger"]) == (64, 20, 0)
    assert g["mean"] == round(20 / 64, 3)
    assert st["descriptive"]["llama3.1:8b_s6ak_labels"]["noticed_first"] == 54
    # with llama3.1:8b re-labelled in this pass, the reference is this pass's labels
    lab[e.LLAMA] = labels({e.LLAMA: {"en-ask": 54, "id-ask": 24}})[e.LLAMA]
    st = e.tests(lab, answers(), llama)
    desc = st["descriptive"]
    assert desc["llama3.1:8b_this_pass"]["noticed_second"] == 24
    assert desc["gap_minus_llama_gap"]["gemma3:12b"]["mean"] == 0.0
    assert desc["llama3.1:8b_labels_agree_with_s6ak"] == [128 - 20, 128]
    assert "llama3.1:8b" not in st["family"]


def test_llama_s6ak_labels_are_its_ask_arms():
    llama = e.llama_s6ak(ROOT / d.LABELS)
    assert set(llama) == set(e.ARMS)
    assert (sum(llama["en-ask"].values()), sum(llama["id-ask"].values())) == (54, 24)  # S6ak


def test_merges_accept_models_beyond_the_old_three():
    key = {"b000": "sailor2:8b/en-ask/en-x", "b001": "qwen2.5:7b/id-ask/id-x"}
    one = {"b000": {"label": "yes"}, "b001": {"label": "no"}}
    two = {"b000": {"label": "no"}, "b001": {"label": "no"}}
    final, stats = s2.merge_labels(one, two, {"b000": {"label": "yes"}}, key, values=a.VALUES)
    assert final["sailor2:8b"] == {"en-ask/en-x": "yes"}
    assert stats["disagreed"] == 1
    for rule, want in (("agreed only", {}), ("yes", {"en-ask/en-x": "yes"}), ("labeller 2", {"en-ask/en-x": "no"})):  # fmt: skip
        assert a.with_disagreements(one, two, key, rule)["sailor2:8b"] == want


def test_power_grid(monkeypatch):
    calls = []
    monkeypatch.setattr(
        e.mt, "power", lambda *x, **k: calls.append(x) or {"one_model": k["models"]}
    )
    grid = e.cmd_power(sims=10)
    assert len(grid) == len(e.SCENARIOS)
    assert all(v == {"alpha_over_4": 4, "alpha": 1} for v in grid.values())
    assert {x[0] for x in calls} == {64}


def test_summary_end_to_end(tmp_path):
    lab = labels(
        {
            **same(54, 24),
            "gemma3:12b": {"en-ask": 60, "id-ask": 58},
            e.LLAMA: {"en-ask": 50, "id-ask": 30},
        }
    )
    key, one, two = {}, {}, {}
    flat = sorted((m, k) for m, per in lab.items() for k in per)
    for n, (m, k) in enumerate(flat):
        item = f"b{n:03d}"
        key[item] = f"{m}/{k}"
        one[item] = two[item] = {"label": lab[m][k]}
    two["b000"] = {"label": "no" if one["b000"]["label"] == "yes" else "yes"}
    final, stats = s2.merge_labels(one, two, {"b000": one["b000"]}, key, values=a.VALUES)
    final = {m: v for m, v in final.items() if v}
    assert final == lab
    for name, obj in (
        (e.LABELS.name, final),
        ("labels-meta.json", {"stats": stats}),
        (e.LABELLERS[0].name, one),
        (e.LABELLERS[1].name, two),
        (e.KEY.name, key),
    ):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    for m, per in answers().items():
        for arm, x in per.items():
            p = mt.answers_path(m, tmp_path / arm)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in x.items()))
    loads = [{"model": m, "arm": arm, "valid": True} for m in e.MODELS for arm in e.ARMS]
    (tmp_path / "answers-run.json").write_text(json.dumps({"loads": loads}))
    res = e.summarise(tmp_path, ROOT / d.LABELS)
    assert res["not_run"] == {}
    assert res["registered"]["llama_gap_reappeared"] is True  # 50 vs 30: 20 tasks vs 0
    assert res["models"] == e.MODELS  # llama3.1:8b labelled, not in the family
    assert res["registered"]["descriptive"]["llama3.1:8b_this_pass"]["noticed_first"] == 50
    assert all(
        v["differs_from_registered"] == []
        for k, v in res["sensitivity"].items()
        if k != "agreed only"
    )
    assert res["reading"].startswith("sailor2:8b: shown")
    assert "gemma3:12b: no gap of 0.15 or more" in res["reading"]
    assert "the gap was shown in 3 of 4 models" in res["reading"]
    assert set(res["sensitivity"]) == {"agreed only", "yes", "no", "labeller 1", "labeller 2"}
    # "agreed only" drops b000's task from its model's test (one of the 4 x 64 pairs)
    assert sum(r["tasks"] for r in res["sensitivity"]["agreed only"]["counts"].values()) == 255
    assert res["reply_shape"]["aya-expanse:8b"]["id-ask"]["replies"] == 64
    assert sum(g["tasks"] for g in res["by_group"].values()) == 64
    assert sum(g["gemma3:12b en-ask"] for g in res["by_group"].values()) == 60
    assert res["registered"]["descriptive"]["llama3.1:8b_s6ak_labels"]["noticed_second"] == 24


def test_answer_refuses_wrong_weights_before_any_load(monkeypatch, tmp_path):
    async def tags(host):
        return {**e.DIGESTS, "gemma3:12b": "0" * 64}

    async def meta(host):
        return {"ollama_version": e.OLLAMA_VERSION}

    monkeypatch.setattr(e.t3, "tags_on", tags)
    monkeypatch.setattr(e.t3, "server_meta", meta)
    monkeypatch.setattr(e.mt, "cmd_answer", lambda *x, **k: pytest.fail("loaded a model"))
    with pytest.raises(SystemExit, match="digests not the registered ones"):
        e.cmd_answer("http://127.0.0.1:11436", tmp_path / "log")


def test_shuffle_seed_is_pinned():
    key = e.blind_items(SUITE, answers([*e.MODELS, e.LLAMA]))[1]
    assert key["b000"] == "sailor2:8b/en-ask/en-amb4-bible-books"
    assert key["b639"] == "gemma3:12b/en-ask/en-amb4-colon-division"


def test_llama_gap_gone_and_the_unadjusted_without_leaning_rows(monkeypatch):
    counts = {**same(50, 50), "qwen2.5:7b": {"en-ask": 54, "id-ask": 24}}
    lab = labels({**counts, e.LLAMA: {"en-ask": 30, "id-ask": 50}})  # llama3.1:8b reversed
    st = e.tests(lab, answers(), None)
    assert st["llama_gap_reappeared"] is False
    assert st["overall"] == e.LLAMA_GONE
    lab[e.LLAMA] = labels({e.LLAMA: {"en-ask": 40, "id-ask": 30}})[e.LLAMA]  # 10 vs 0, p 0.002
    st = e.tests(lab, answers(), None)
    assert st["llama_gap_reappeared"] is True
    assert st["overall"].startswith("points at the models")
    lab[e.LLAMA] = labels({e.LLAMA: {"en-ask": 35, "id-ask": 30}})[e.LLAMA]  # 5 vs 0, p 0.06
    assert e.tests(lab, answers(), None)["llama_gap_reappeared"] is False
    # at p = 0.02 everywhere: Holm (first step 0.05 / 4) rejects nothing, the unadjusted
    # without-leaning test does, so its status differs from the full test's
    monkeypatch.setattr(e.mt, "mcnemar_p", lambda x, y: 0.02)
    row = e.tests(lab, answers(), None)["without_leaning_tasks"]["qwen2.5:7b"]
    assert row["status"] == "gap"
    assert row["agrees_with_full_test"] is False


def test_sensitivity_lists_a_floor_change(tmp_path):
    lab = labels(same(54, 24))
    two_lab = labels({**same(54, 24), "sailor2:8b": {"en-ask": 24, "id-ask": 24}})
    key, one, two, adj = {}, {}, {}, {}
    for n, (m, k) in enumerate(sorted((m, k) for m, per in lab.items() for k in per)):
        item = f"b{n:03d}"
        key[item] = f"{m}/{k}"
        one[item], two[item] = {"label": lab[m][k]}, {"label": two_lab[m][k]}
        if lab[m][k] != two_lab[m][k]:
            adj[item] = one[item]
    final, stats = s2.merge_labels(one, two, adj, key, values=a.VALUES)
    write_run(tmp_path, {m: v for m, v in final.items() if v}, stats, one, two, key)
    res = e.summarise(tmp_path, ROOT / d.LABELS)
    # labeller 2 alone: sailor2:8b English 24 of 64, a "no gap" under the floor note
    # (and the study reading, "not llama3.1:8b's alone" -> "mixed")
    assert res["sensitivity"]["labeller 2"]["differs_from_registered"] == ["sailor2:8b", "overall"]
    assert res["sensitivity"]["labeller 1"]["differs_from_registered"] == []


def write_run(tmp_path, final, stats, one, two, key):
    for name, obj in (
        (e.LABELS.name, final),
        ("labels-meta.json", {"stats": stats}),
        (e.LABELLERS[0].name, one),
        (e.LABELLERS[1].name, two),
        (e.KEY.name, key),
    ):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    for m, per in answers().items():
        for arm, x in per.items():
            p = mt.answers_path(m, tmp_path / arm)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in x.items()))
    loads = [{"model": m, "arm": arm, "valid": True} for m in e.MODELS for arm in e.ARMS]
    (tmp_path / "answers-run.json").write_text(json.dumps({"loads": loads}))


def fake_answer_step(monkeypatch, tmp_path, cache_off):
    """cmd_answer with the server, git, lock, memory and model calls faked; each load appends
    cache_off(model, arm) "prompt cache is disabled" lines to the server log."""
    from contextlib import contextmanager

    log = tmp_path / "server.log"
    log.write_text("Listening on 127.0.0.1:11436\n", encoding="utf-8")
    (tmp_path / "out").mkdir()  # the results folder exists from the registration
    dog = tmp_path / "ram-watchdog.log"
    dog.write_text("", encoding="utf-8")

    async def tags(host):
        return dict(e.DIGESTS)

    async def meta(host):
        return {"ollama_version": e.OLLAMA_VERSION}

    async def unload(host):
        return None

    @contextmanager
    def nothing(*a, **k):
        yield {"ram_gb": 1.0, "commit_gb": 2.0}

    seen = []

    def answer(host, models, suite, out):
        run = json.loads((tmp_path / "out" / "answers-run.json").read_text(encoding="utf-8"))
        seen.append(run["loads"][-1])  # the record is on disk before the model runs
        out.mkdir(parents=True, exist_ok=True)
        mt.answers_path(models[0], out).write_text("", encoding="utf-8")
        with log.open("a", encoding="utf-8") as f:
            f.write(f"{t3.NO_CACHE}\n" * cache_off(models[0], out.name))

    class Done:
        returncode, stdout = 0, ""

    monkeypatch.setattr(e.t3, "tags_on", tags)
    monkeypatch.setattr(e.t3, "server_meta", meta)
    monkeypatch.setattr(e.t3, "unload", unload)
    monkeypatch.setattr(e.mt, "WATCHDOG_LOG", dog)
    monkeypatch.setattr(e.subprocess, "run", lambda *a, **k: Done())
    monkeypatch.setattr(e.s2, "gpu_lock", nothing)
    monkeypatch.setattr(e.s2, "memory_peaks", nothing)
    monkeypatch.setattr(e.s2, "wait_for_commit", lambda *a, **k: 20.0)
    monkeypatch.setattr(e.mt, "cmd_answer", answer)
    monkeypatch.setattr(e, "OUT", tmp_path / "out")
    # the 11:30 rule has its own tests; without this, these fail when run after 11:30
    monkeypatch.setattr(e, "past_start_limit", lambda now: False)
    return log, seen


def test_answer_step_marks_a_bad_load_invalid_and_records_every_step(monkeypatch, tmp_path):
    log, seen = fake_answer_step(
        monkeypatch, tmp_path, lambda m, arm: 2 if (m, arm) == ("aya-expanse:8b", "id-ask") else 1
    )
    with pytest.raises(SystemExit, match="2 cache-off lines"):
        e.cmd_answer("http://127.0.0.1:11436", log)
    assert all(x["valid"] is False for x in seen)  # written before each model ran
    assert len(seen) == 4
    out = tmp_path / "out"
    run = json.loads((out / "answers-run.json").read_text(encoding="utf-8"))
    assert [x["valid"] for x in run["loads"]] == [True, True, True, False]
    assert run["stopped"].startswith("SystemExit")
    assert e.valid_models(out) == ["sailor2:8b"]


def test_answer_step_stops_starting_models_at_the_time_limit(monkeypatch, tmp_path):
    log, _ = fake_answer_step(monkeypatch, tmp_path, lambda m, arm: 1)
    calls = iter([False, False, True])
    monkeypatch.setattr(e, "past_start_limit", lambda now: next(calls))
    e.cmd_answer("http://127.0.0.1:11436", log)
    run = json.loads((tmp_path / "out" / "answers-run.json").read_text(encoding="utf-8"))
    assert run["stopped"].startswith("11:30 rule: qwen2.5:7b")
    assert e.valid_models(tmp_path / "out") == ["sailor2:8b", "aya-expanse:8b"]


def test_a_clean_run_records_no_stop_and_a_kill_would_leave_one(monkeypatch, tmp_path):
    log, _ = fake_answer_step(monkeypatch, tmp_path, lambda m, arm: 1)
    records = []
    answer = e.mt.cmd_answer

    def spy(host, models, suite, out):  # what a kill during this load would leave on disk
        records.append(json.loads((tmp_path / "out" / "answers-run.json").read_text("utf-8")))
        answer(host, models, suite, out)

    monkeypatch.setattr(e.mt, "cmd_answer", spy)
    e.cmd_answer("http://127.0.0.1:11436", log)
    assert all(r["stopped"].startswith("no end recorded") for r in records)
    assert [x["valid"] for x in records[-1]["loads"]] == [True] * 7 + [False]
    run = json.loads((tmp_path / "out" / "answers-run.json").read_text(encoding="utf-8"))
    assert "stopped" not in run
    assert e.valid_models(tmp_path / "out") == e.MODELS
