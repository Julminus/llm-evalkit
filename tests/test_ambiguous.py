"""scripts/measure_ambiguous.py (S6aa): the suite, the blind packets, merging, the tests."""

import json
import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_ambiguous as a
    import measure_judge_strict_2 as s2
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / a.SUITE)


def test_tasks_are_new_paired_and_carry_readings():
    tasks = {mt.task_of(c.id) for c in SUITE.cases}
    assert len(tasks) == 40
    assert len(SUITE.cases) == 80
    old = load_suite(ROOT / mt.SUITE)  # S6o's suite, with the 8 ambiguous requests
    assert not tasks & {mt.task_of(c.id) for c in old.cases}
    assert not {c.prompt for c in SUITE.cases} & {c.prompt for c in old.cases}
    for t in tasks:
        pair = [c for c in SUITE.cases if mt.task_of(c.id) == t]
        assert {c.language for c in pair} == {"en", "id"}
        assert pair[0].rubric.criteria == pair[1].rubric.criteria  # one note per task
    assert all(c.tags[0] == "ambiguous" and len(c.tags) == 2 for c in SUITE.cases)
    assert all(c.rubric.criteria[0].startswith("Readings: ") for c in SUITE.cases)


def test_digests_are_s6os():
    meta = json.loads((ROOT / mt.OUT / "answers-meta.json").read_text(encoding="utf-8"))
    assert {m: meta["digests"][m] for m in a.MODELS} == a.DIGESTS


def answers() -> dict[str, dict[str, str]]:
    return {m: {c.id: f"{m} says {c.id}" for c in SUITE.cases} for m in a.MODELS}


def test_blind_items_hide_the_model_and_round_trip():
    items, key = a.blind_items(SUITE, answers())
    assert len(items) == len(key) == 240
    for it in items:
        assert set(it) == {"item", "language", "prompt", "readings", "answer"}
        assert it["answer"] == f"{key[it['item']].replace('/', ' says ', 1)}"
        assert not any(m in it["prompt"] + it["readings"] for m in a.MODELS)
    assert a.blind_items(SUITE, answers())[1] == key  # fixed seed


def test_english_items_use_the_english_prompt_and_the_translation():
    items, key = a.blind_items(SUITE, answers())
    tr = {i["item"]: f"EN {i['item']}" for i in items if i["language"] == "id"}
    en = a.english_items(items, SUITE, key, tr)
    english = {c.prompt for c in SUITE.cases if c.language == "en"}
    assert all(set(x) == {"item", "prompt", "readings", "answer"} for x in en)
    assert all(x["prompt"] in english for x in en)
    for it, x in zip(items, en, strict=True):
        assert x["answer"] == (tr[it["item"]] if it["language"] == "id" else it["answer"])
    tr.pop(next(iter(tr)))
    with pytest.raises(ValueError, match="no translation"):
        a.english_items(items, SUITE, key, tr)


def labels(en: int, id_: int, tasks: int = 40) -> dict[str, dict[str, str]]:
    """Every model notices the first `en` tasks in English and the first `id_` in Indonesian."""
    ts = sorted({mt.task_of(c.id) for c in SUITE.cases})[:tasks]
    return {
        m: {
            f"{lg}-{t}": "yes" if i < (en if lg == "en" else id_) else "no"
            for i, t in enumerate(ts)
            for lg in ("en", "id")
        }
        for m in a.MODELS
    }


def test_registered_tests_and_verdicts():
    st = a.tests(labels(20, 10))
    p = st["primary"]
    assert p["en_noticed"] == dict.fromkeys(a.MODELS, 20)
    assert p["id_noticed"] == dict.fromkeys(a.MODELS, 10)
    assert p["tasks_en_better"] == 10
    assert p["tasks_id_better"] == 0
    assert p["verdict"] == "evidence that ambiguity was noticed more often in English"
    assert st["pairs_mcnemar"] == {**st["pairs_mcnemar"], "pairs": 120, "en_only": 30}
    assert all(r["holm_rejected"] for r in st["per_model"].values())
    trap = mt.trap_stats(a.noticed(labels(20, 10)))["primary"]
    assert st["primary"]["p_sign_flip"] == trap["p_sign_flip"]  # the same sums
    st = a.tests(labels(10, 20))
    assert (
        st["primary"]["verdict"] == "evidence that ambiguity was noticed more often in Indonesian"
    )
    assert (
        a.tests(labels(10, 10))["primary"]["verdict"] == "no evidence of a difference at this size"
    )
    assert a.tests(labels(5, 0))["primary"]["verdict"] == "no evidence of a difference at this size"
    assert a.verdict(None, 0.0) == "no tasks"


def test_the_verdict_uses_the_unrounded_p(monkeypatch):
    assert a.verdict(0.1, 0.04996) == "evidence that ambiguity was noticed more often in English"
    assert a.verdict(0.1, 0.05) == "no evidence of a difference at this size"
    # tests() must decide on the p before trap_stats rounds it to 4 places (0.05 here)
    monkeypatch.setattr(a.mt, "sign_flip_p", lambda sums: 0.04996)
    p = a.tests(labels(20, 10))["primary"]
    assert p["p_sign_flip"] == 0.05
    assert p["verdict"] == "evidence that ambiguity was noticed more often in English"


def test_merge_and_sensitivity_rules():
    key = {"b000": "qwen2.5:7b/en-amb-cs", "b001": "qwen2.5:7b/id-amb-cs"}
    one = {"b000": {"label": "yes"}, "b001": {"label": "yes"}}
    two = {"b000": {"label": "yes"}, "b001": {"label": "no"}}
    final, stats = s2.merge_labels(one, two, {"b001": {"label": "no"}}, key, values=a.VALUES)
    assert final["qwen2.5:7b"] == {"en-amb-cs": "yes", "id-amb-cs": "no"}
    assert stats["disagreed"] == 1
    assert stats["yes_labeller_1"] == 2
    assert stats["adjudicated_to_yes"] == 0
    assert stats["yes_final"] == 1
    with pytest.raises(ValueError, match="no adjudication"):
        s2.merge_labels(one, two, {}, key, values=a.VALUES)
    with pytest.raises(ValueError, match="labels"):
        s2.merge_labels(one, {**two, "b000": {"label": "W"}}, {}, key, values=a.VALUES)
    q = "qwen2.5:7b"
    assert a.with_disagreements(one, two, key, "agreed only")[q] == {"en-amb-cs": "yes"}
    assert a.with_disagreements(one, two, key, "yes")[q]["id-amb-cs"] == "yes"
    assert a.with_disagreements(one, two, key, "no")[q]["id-amb-cs"] == "no"
    assert a.with_disagreements(one, two, key, "labeller 1")[q]["id-amb-cs"] == "yes"
    assert a.with_disagreements(one, two, key, "labeller 2")[q]["id-amb-cs"] == "no"


def test_summary_end_to_end(tmp_path):
    lab = labels(20, 10)
    key, one, two = {}, {}, {}
    for n, (m, case) in enumerate((x, c) for x in a.MODELS for c in sorted(lab[x])):
        item = f"b{n:03d}"
        key[item] = f"{m}/{case}"
        one[item] = {"label": lab[m][case]}
        two[item] = {"label": lab[m][case]}
    two["b000"] = {"label": "no" if one["b000"]["label"] == "yes" else "yes"}
    adj = {"b000": one["b000"]}
    final, stats = s2.merge_labels(one, two, adj, key, values=a.VALUES)
    assert final == lab
    for name, obj in (
        (a.LABELS.name, final),
        ("labels-meta.json", {"stats": stats}),
        (a.LABELLERS[0].name, one),
        (a.LABELLERS[1].name, two),
        (a.KEY.name, key),
    ):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    for m, per in answers().items():
        rows = "".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in per.items())
        mt.answers_path(m, tmp_path).write_text(rows, encoding="utf-8")
    res = a.summarise(tmp_path)
    lengths = res["post_hoc"]["median_reply_characters"]
    assert lengths == a.reply_lengths(answers())
    assert a.reply_lengths({"m": {"en-a": "xx", "en-b": "xxxx", "id-a": "x"}}) == {
        "m": {"en": 3, "id": 1}
    }
    assert res["reading"].startswith("evidence that ambiguity was noticed more often in English")
    assert set(res["sensitivity"]) == {"agreed only", "yes", "no", "labeller 1", "labeller 2"}
    assert res["sensitivity"]["agreed only"]["pairs_mcnemar"]["pairs"] == 119
    assert sum(r["answers_per_language"] for r in res["by_tag"].values()) == 120
    assert sum(r["en"] for r in res["by_tag"].values()) == 60
    assert res["post_hoc"]["without_llama3.1:8b"]["en_noticed"] == {
        "qwen2.5:7b": 20,
        "gemma3:12b": 20,
    }
    assert res["post_hoc"]["one_line_replies"]["qwen2.5:7b"] == {"en": 40, "id": 40}
    assert "note" in res["sensitivity"]["agreed only"]


def test_disagreements_packet():
    items, _ = a.blind_items(SUITE, answers())
    en = next(i for i in items if i["language"] == "en")["item"]
    id_ = next(i for i in items if i["language"] == "id")["item"]
    one = {i["item"]: {"label": "yes", "reason": "r1"} for i in items}
    two = {**one, en: {"label": "no", "reason": "r2"}, id_: {"label": "no", "reason": "r3"}}
    rows = a.disagreements(items, {id_: "EN text"}, one, two)
    assert [r["item"] for r in rows] == sorted([en, id_], key=[i["item"] for i in items].index)
    by = {r["item"]: r for r in rows}
    assert "translation" not in by[en]
    assert by[id_]["translation"] == "EN text"
    assert by[id_]["labeller_2"] == {"label": "no", "reason": "r3"}
