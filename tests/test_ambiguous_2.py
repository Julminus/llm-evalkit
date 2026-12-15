"""scripts/measure_ambiguous_2.py (S6ab): the suite, the arms, the blind packets, the tests."""

import json
import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_ambiguous as a
    import measure_ambiguous_2 as b
    import measure_judge_strict_2 as s2
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / b.SUITE)
TASKS = sorted({mt.task_of(c.id) for c in SUITE.cases})


def test_tasks_are_new_paired_and_carry_readings():
    assert len(TASKS) == 64
    assert len(SUITE.cases) == 128
    older = [load_suite(ROOT / mt.SUITE), load_suite(ROOT / a.SUITE)]  # S6o's 8, S6aa's 40
    for old in older:
        assert not set(TASKS) & {mt.task_of(c.id) for c in old.cases}
        assert not {c.prompt for c in SUITE.cases} & {c.prompt for c in old.cases}
    for t in TASKS:
        pair = [c for c in SUITE.cases if mt.task_of(c.id) == t]
        assert {c.language for c in pair} == {"en", "id"}
        assert pair[0].rubric.criteria == pair[1].rubric.criteria
        assert pair[0].tags == pair[1].tags
    assert all(c.tags[0] == "ambiguous" and len(c.tags) == 2 for c in SUITE.cases)
    assert all(c.rubric.criteria[0].startswith("Readings: ") for c in SUITE.cases)


def test_arms_add_only_their_sentence():
    assert a.DIGESTS["llama3.1:8b"] == b.DIGEST
    bare = {c.id: c.prompt for c in SUITE.cases}
    for arm, (lang, sentence) in b.ARMS.items():
        cases = b.arm_suite(SUITE, arm).cases
        assert len(cases) == 64
        assert all(c.language == lang for c in cases)
        want = [f"{bare[c.id]} {sentence}" if sentence else bare[c.id] for c in cases]
        assert [c.prompt for c in cases] == want
    assert len(b.FULL.split()) == len(b.NEUTRAL.split())  # about the same length
    assert abs(len(b.FULL) - len(b.NEUTRAL)) <= 10


def answers() -> dict[str, dict[str, str]]:
    return {
        arm: {c.id: f"{arm} says {c.id}" for c in b.arm_suite(SUITE, arm).cases} for arm in b.ARMS
    }


def test_blind_items_hide_the_arm_and_round_trip():
    items, key = b.blind_items(SUITE, answers())
    assert len(items) == len(key) == 256
    bare = {c.prompt for c in SUITE.cases}
    for it in items:
        assert set(it) == {"item", "language", "prompt", "readings", "answer"}
        _, arm, case = key[it["item"]].split("/")
        assert it["answer"] == f"{arm} says {case}"
        assert it["prompt"] in bare  # no added sentence: the arm is not shown
    assert b.blind_items(SUITE, answers())[1] == key  # fixed seed
    tr = {i["item"]: f"EN {i['item']}" for i in items if i["language"] == "id"}
    assert len(tr) == 192
    en = b.english_items(items, SUITE, key, tr)
    english = {c.prompt for c in SUITE.cases if c.language == "en"}
    assert all(set(x) == {"item", "prompt", "readings", "answer"} for x in en)
    assert all(x["prompt"] in english for x in en)
    for it, x in zip(items, en, strict=True):
        assert x["answer"] == (tr[it["item"]] if it["language"] == "id" else it["answer"])
    tr.pop(next(iter(tr)))
    with pytest.raises(ValueError, match="no translation"):
        b.english_items(items, SUITE, key, tr)


def labels(counts: dict[str, int]) -> dict[str, str]:
    """Each arm notices its first `counts[arm]` tasks."""
    return {
        f"{arm}/{lang}-{t}": "yes" if i < counts[arm] else "no"
        for arm, (lang, _) in b.ARMS.items()
        for i, t in enumerate(TASKS)
    }


def test_registered_tests_verdicts_and_reading():
    st = b.tests(labels({"en-bare": 40, "id-bare": 5, "id-full": 25, "id-neutral": 6}))
    p, s = st["primary_full_vs_neutral"], st["secondary_en_bare_vs_id_full"]
    assert (p["first_only"], p["second_only"], p["tasks"]) == (19, 0, 64)
    assert p["verdict"].startswith("evidence that the complete-reply sentence raised")
    assert s["verdict"].startswith("a gap remains")
    assert st["reading"].startswith("partly")
    assert st["noticed"] == {"en-bare": 40, "id-bare": 5, "id-full": 25, "id-neutral": 6}
    assert st["descriptive"]["en_bare_vs_id_bare"]["first_only"] == 35
    st = b.tests(labels({"en-bare": 30, "id-bare": 5, "id-full": 30, "id-neutral": 6}))
    assert (
        st["secondary_en_bare_vs_id_full"]["verdict"]
        == "no evidence of a remaining gap at this size"
    )
    assert st["reading"].startswith("consistent with")
    st = b.tests(labels({"en-bare": 10, "id-bare": 5, "id-full": 30, "id-neutral": 6}))
    assert st["secondary_en_bare_vs_id_full"]["verdict"].startswith("Indonesian with")
    assert st["reading"].startswith("consistent with")
    st = b.tests(labels({"en-bare": 40, "id-bare": 5, "id-full": 6, "id-neutral": 8}))
    assert st["primary_full_vs_neutral"]["verdict"].startswith("no evidence of a difference")
    assert st["reading"].startswith("not shown")
    st = b.tests(labels({"en-bare": 40, "id-bare": 5, "id-full": 2, "id-neutral": 20}))
    assert st["primary_full_vs_neutral"]["verdict"].endswith(
        "lowered noticing against a neutral one"
    )
    assert st["reading"].startswith("against")


def test_significance_uses_the_unrounded_p(monkeypatch):
    row = {"first_only": 9, "second_only": 2}
    monkeypatch.setattr(b.mt, "mcnemar_p", lambda x, y: 0.04996)
    assert b.significant(row) == 1
    monkeypatch.setattr(b.mt, "mcnemar_p", lambda x, y: 0.05)
    assert b.significant(row) == 0


def test_paired_counts_only_shared_tasks():
    r = b.paired({"t1": True, "t2": False, "t3": True}, {"t1": False, "t2": False})
    assert (r["tasks"], r["first_only"], r["second_only"], r["difference"]) == (2, 1, 0, 0.5)
    assert b.paired({}, {})["difference"] is None


def test_summary_end_to_end(tmp_path):
    lab = labels({"en-bare": 40, "id-bare": 5, "id-full": 25, "id-neutral": 6})
    key, one, two = {}, {}, {}
    for n, k in enumerate(sorted(lab)):
        item = f"b{n:03d}"
        key[item] = f"{b.MODEL}/{k}"
        one[item] = two[item] = {"label": lab[k]}
    two["b000"] = {"label": "no" if lab[key["b000"].split("/", 1)[1]] == "yes" else "yes"}
    final, stats = s2.merge_labels(one, two, {"b000": one["b000"]}, key, values=a.VALUES)
    assert final[b.MODEL] == lab
    assert stats["disagreed"] == 1
    for name, obj in (
        (b.LABELS.name, final[b.MODEL]),
        ("labels-meta.json", {"stats": stats}),
        (b.LABELLERS[0].name, one),
        (b.LABELLERS[1].name, two),
        (b.KEY.name, key),
    ):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    for arm, per in answers().items():
        (tmp_path / arm).mkdir()
        rows = "".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in per.items())
        mt.answers_path(b.MODEL, tmp_path / arm).write_text(rows, encoding="utf-8")
    res = b.summarise(tmp_path)
    assert res["reading"].startswith("partly the short-reply habit")
    assert "25 vs the neutral one 6 of 64" in res["reading"]
    assert set(res["sensitivity"]) == {"agreed only", "yes", "no", "labeller 1", "labeller 2"}
    assert sum(res["sensitivity"]["agreed only"]["answers"].values()) == 255
    assert res["manipulation_check"]["id-full"]["replies"] == 64
    assert res["manipulation_check"]["id-full"]["one_line"] == 64
    assert b.shape({"x": {"a": "one\n\ntwo", "b": "x"}})["x"] == {
        "replies": 2,
        "median_characters": 4.5,
        "one_line": 1,
    }


def test_power_grid_is_mcnemar(monkeypatch):
    calls = []
    monkeypatch.setattr(
        b.mt, "power", lambda *x, **k: calls.append((x, k)) or {"pooled": 0.5, "one_model": 0.1}
    )
    grid = b.cmd_power(sims=10)
    assert len(grid) == 2 * len(b.TASKS_GRID)
    assert set(grid.values()) == {0.5}
    assert all(k["models"] == 1 for _, k in calls)


def test_leaning_tasks_exist_and_are_dropped_from_the_fair_secondary():
    notes = {mt.task_of(c.id): c.rubric.criteria[0] for c in SUITE.cases}
    assert set(TASKS) >= b.LEANING
    assert all("Indonesian" in notes[t] or "English" in notes[t] for t in b.LEANING)
    st = b.tests(labels({"en-bare": 64, "id-bare": 0, "id-full": 0, "id-neutral": 0}))
    fair = st["secondary_without_leaning_tasks"]
    assert fair["tasks"] == 64 - len(b.LEANING) == fair["first_only"]
    assert st["descriptive"]["en_bare_vs_id_bare_without_leaning_tasks"]["tasks"] == fair["tasks"]


def test_manipulation_rule():
    def sh(full_med, full_one, neutral_med=100.0, neutral_one=50):
        return {
            "id-full": {"median_characters": full_med, "one_line": full_one},
            "id-neutral": {"median_characters": neutral_med, "one_line": neutral_one},
        }

    assert b.manipulation_passed(sh(150.0, 49))
    assert not b.manipulation_passed(sh(149.9, 10))  # not 1.5 times longer
    assert not b.manipulation_passed(sh(300.0, 50))  # one-line replies not fewer


def test_a_task_missing_from_one_arm_drops_out_of_its_comparisons_only():
    lab = labels({"en-bare": 40, "id-bare": 5, "id-full": 25, "id-neutral": 6})
    del lab[f"id-full/id-{TASKS[0]}"]
    st = b.tests(lab)
    assert st["answers"]["id-full"] == 63
    assert st["primary_full_vs_neutral"]["tasks"] == 63
    assert st["secondary_en_bare_vs_id_full"]["tasks"] == 63
    assert st["descriptive"]["en_bare_vs_id_bare"]["tasks"] == 64
