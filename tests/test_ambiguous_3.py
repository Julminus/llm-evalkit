"""scripts/measure_ambiguous_3.py (S6aj): the suite, the arms, the blind packets, the tests."""

import json
import sys
from pathlib import Path

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_ambiguous as a
    import measure_ambiguous_2 as b
    import measure_ambiguous_3 as c
    import measure_judge_strict_2 as s2
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / c.SUITE)
TASKS = sorted({mt.task_of(x.id) for x in SUITE.cases})


def test_tasks_are_new_paired_and_carry_readings():
    assert len(TASKS) == 64
    assert len(SUITE.cases) == 128
    older = [load_suite(ROOT / p) for p in (mt.SUITE, a.SUITE, b.SUITE)]  # S6o, S6aa, S6ab
    for old in older:
        assert not set(TASKS) & {mt.task_of(x.id) for x in old.cases}
        assert not {x.prompt for x in SUITE.cases} & {x.prompt for x in old.cases}
    for t in TASKS:
        pair = [x for x in SUITE.cases if mt.task_of(x.id) == t]
        assert {x.language for x in pair} == {"en", "id"}
        assert pair[0].rubric.criteria == pair[1].rubric.criteria
        assert pair[0].tags == pair[1].tags
    assert all(x.tags[0] == "ambiguous" and len(x.tags) == 2 for x in SUITE.cases)
    assert all(x.rubric.criteria[0].startswith("Readings: ") for x in SUITE.cases)


def test_arms_add_only_their_sentence():
    assert a.DIGESTS["llama3.1:8b"] == c.DIGEST
    assert c.NEUTRAL_ID == b.NEUTRAL  # S6ab's neutral sentence, reused
    bare = {x.id: x.prompt for x in SUITE.cases}
    for arm, (lang, sentence) in c.ARMS.items():
        assert sentence
        assert arm.startswith(lang)
        cases = c.arm_suite(SUITE, arm).cases
        assert len(cases) == 64
        assert all(x.language == lang for x in cases)
        assert [x.prompt for x in cases] == [f"{bare[x.id]} {sentence}" for x in cases]
    assert {lang for lang, _ in c.ARMS.values()} == {"en", "id"}


def answers() -> dict[str, dict[str, str]]:
    return {
        arm: {x.id: f"{arm} says {x.id}" for x in c.arm_suite(SUITE, arm).cases} for arm in c.ARMS
    }


def test_blind_items_hide_the_arm_and_round_trip():
    items, key = c.blind_items(SUITE, answers())
    assert len(items) == len(key) == 256
    bare = {x.id: x.prompt for x in SUITE.cases}
    for it in items:
        assert set(it) == {"item", "language", "prompt", "readings", "answer"}
        _, arm, case = key[it["item"]].split("/")
        assert it["answer"] == f"{arm} says {case}"
        assert it["prompt"] == bare[case]  # its own bare prompt: the arm is not shown
    assert c.blind_items(SUITE, answers())[1] == key  # fixed seed
    assert sum(i["language"] == "id" for i in items) == 128


def labels(counts: dict[str, int], offset: dict[str, int] | None = None) -> dict[str, str]:
    """Each arm notices `counts[arm]` tasks, starting at task `offset[arm]` (default 0)."""
    offset = offset or {}
    return {
        f"{arm}/{lang}-{t}": "yes" if 0 <= i - offset.get(arm, 0) < counts[arm] else "no"
        for arm, (lang, _) in c.ARMS.items()
        for i, t in enumerate(TASKS)
    }


def counts(en_ask: int, id_ask: int, en_neutral: int, id_neutral: int) -> dict[str, int]:
    return {"en-ask": en_ask, "id-ask": id_ask, "en-neutral": en_neutral, "id-neutral": id_neutral}


def test_reading_rules():
    st = c.tests(labels(counts(60, 30, 40, 5)))
    fam = st["family"]
    assert (fam["primary_en_ask_vs_id_ask"]["first_only"], fam["primary_en_ask_vs_id_ask"]["second_only"]) == (30, 0)  # fmt: skip
    assert all(r["holm_rejected"] for r in fam.values())
    assert st["reading"].startswith("the gap remains when asked, though asking helped")
    assert st["noticed"] == counts(60, 30, 40, 5)
    assert st["descriptive"]["en_neutral_vs_id_neutral"]["first_only"] == 35
    # tasks 5-29: gap 1 with neutral, 0 with ask (narrowed); 40-59: 0 vs 1 (widened)
    assert (st["gap_change"]["narrowed"], st["gap_change"]["widened"]) == (25, 20)
    st = c.tests(labels(counts(60, 6, 40, 5)))
    assert st["reading"].startswith("the gap remains when asked and asking did not help")
    st = c.tests(labels(counts(60, 0, 40, 25)))  # test 2 rejected the other way
    assert st["family"]["id_ask_vs_id_neutral"]["holm_rejected"]
    assert st["reading"].startswith("the gap remains when asked and asking did not help")
    st = c.tests(labels(counts(40, 40, 30, 5)))
    assert st["family"]["primary_en_ask_vs_id_ask"]["difference"] == 0
    assert st["reading"].startswith("closed when asked")
    st = c.tests(labels(counts(10, 10, 10, 10)))
    assert st["reading"].startswith("no gap when asked")
    st = c.tests(labels(counts(40, 34, 30, 5), {"id-ask": 9}))  # 9 vs 3: p 0.15, wide bound
    assert st["family"]["primary_en_ask_vs_id_ask"]["holm_rejected"] is False
    assert st["family"]["primary_en_ask_vs_id_ask"]["ci95"][1] >= c.CLOSED_MARGIN
    assert st["reading"].startswith("not shown either way")
    st = c.tests(labels(counts(10, 40, 10, 5)))
    assert st["reading"].startswith("reversed")


def test_the_margin_is_strict_and_a_missing_interval_is_not_closed():
    helped = {"primary_en_ask_vs_id_ask": False, "id_ask_vs_id_neutral": True}
    up = {"first_only": 9, "second_only": 0}
    row = {"first_only": 1, "second_only": 1, "ci95": [-0.1, c.CLOSED_MARGIN]}
    assert c.reading(row, helped, up).startswith("not shown either way")
    row["ci95"] = [-0.1, c.CLOSED_MARGIN - 0.001]
    assert c.reading(row, helped, up).startswith("closed when asked")
    row["ci95"] = None
    assert c.reading(row, helped, up).endswith("up to 1.0 not ruled out")


def test_holm_is_over_the_three_and_uses_the_unrounded_p(monkeypatch):
    # discordant counts of counts(60, 30, 40, 5): primary (30, 0), id-ask vs neutral (25, 0),
    # en-ask vs neutral (20, 0); every other pair gets p = 1
    def fake(primary: float, id_ask: float, en_ask: float):
        ps = {(30, 0): primary, (25, 0): id_ask, (20, 0): en_ask}
        return lambda x, y: ps.get((x, y), 1.0)

    monkeypatch.setattr(c.mt, "mcnemar_p", fake(0.03, 0.02, 0.001))
    fam = c.tests(labels(counts(60, 30, 40, 5)))["family"]
    # Holm: 0.001 <= 0.05/3, 0.02 <= 0.025, 0.03 <= 0.05: all rejected
    assert all(r["holm_rejected"] for r in fam.values())
    monkeypatch.setattr(c.mt, "mcnemar_p", fake(0.04, 0.03, 0.001))  # 0.03 > 0.025 stops it
    fam = c.tests(labels(counts(60, 30, 40, 5)))["family"]
    assert [r["holm_rejected"] for r in fam.values()] == [False, False, True]
    monkeypatch.setattr(c.mt, "mcnemar_p", fake(0.05001, 0.001, 0.001))  # unrounded: kept
    assert (
        c.tests(labels(counts(60, 30, 40, 5)))["family"]["primary_en_ask_vs_id_ask"][
            "holm_rejected"
        ]
        is False
    )


def test_gap_change_counts_tasks_and_sign():
    # task 0..9: EN noticed with both sentences; ID only with ask on tasks 0..4
    st = c.tests(labels(counts(10, 5, 10, 0)))
    g = st["gap_change"]
    assert (g["tasks"], g["narrowed"], g["widened"]) == (64, 5, 0)
    assert g["mean"] == round(5 / 64, 3)
    st = c.tests(labels(counts(0, 0, 0, 5)))  # ID neutral ahead: gap with neutral is -1
    assert st["gap_change"]["widened"] == 5


def test_summary_end_to_end(tmp_path):
    lab = labels(counts(60, 30, 40, 5))
    key, one, two = {}, {}, {}
    for n, k in enumerate(sorted(lab)):
        item = f"b{n:03d}"
        key[item] = f"{c.MODEL}/{k}"
        one[item] = two[item] = {"label": lab[k]}
    two["b000"] = {"label": "no" if lab[key["b000"].split("/", 1)[1]] == "yes" else "yes"}
    final, stats = s2.merge_labels(one, two, {"b000": one["b000"]}, key, values=a.VALUES)
    assert final[c.MODEL] == lab
    for name, obj in (
        (c.LABELS.name, final[c.MODEL]),
        ("labels-meta.json", {"stats": stats}),
        (c.LABELLERS[0].name, one),
        (c.LABELLERS[1].name, two),
        (c.KEY.name, key),
    ):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    for arm, per in answers().items():
        (tmp_path / arm).mkdir()
        rows = "".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in per.items())
        mt.answers_path(c.MODEL, tmp_path / arm).write_text(rows, encoding="utf-8")
    res = c.summarise(tmp_path)
    assert res["reading"].startswith("the gap remains when asked")
    assert "English 60 vs Indonesian 30 of 64" in res["reading"]
    assert "Holm rejected" in res["reading"]
    assert set(res["sensitivity"]) == {"agreed only", "yes", "no", "labeller 1", "labeller 2"}
    assert sum(res["sensitivity"]["agreed only"]["answers"].values()) == 255
    assert res["reply_shape"]["id-ask"]["replies"] == 64
    assert res["sentences"]["id-neutral"] == b.NEUTRAL
    sens = res["sensitivity"]  # b000's disagreement counted as yes, then as no
    assert sum(sens["yes"]["noticed"].values()) == sum(sens["no"]["noticed"].values()) + 1
    assert sum(res["by_group"][g]["tasks"] for g in res["by_group"]) == 64
    assert len(res["by_group"]) == 9  # the suite's second tag, not "ambiguous"
    assert res["by_group"]["measure"]["tasks"] == 8
    assert sum(r["id-ask"] for r in res["by_group"].values()) == 30
    assert "p = 1.9e-09" in res["reading"]  # never a rounded "p = 0.0"
    assert c.p_text(0, 0) == "1"
    assert res["registered"]["family"]["primary_en_ask_vs_id_ask"]["p_exact"] == 1.86e-09


def test_power_grid(monkeypatch):
    calls = []
    monkeypatch.setattr(
        c.mt, "power", lambda *x, **k: calls.append(x) or {"one_model": k["models"]}
    )
    grid = c.cmd_power(sims=10)
    assert len(grid) == 2 * len(c.TASKS_GRID)
    # 0.05 / 3 is one model's McNemar at ALPHA / models with models=3
    assert all(v == {"alpha_over_3": 3, "alpha": 1} for v in grid.values())
    assert {x[0] for x in calls} == set(c.TASKS_GRID)


def test_leaning_tasks_exist_and_are_dropped_from_the_fair_primary():
    notes = {mt.task_of(x.id): x.rubric.criteria[0] for x in SUITE.cases}
    assert set(TASKS) >= c.LEANING
    assert {t for t, n in notes.items() if "lean:" in n} == c.LEANING  # exactly the marked
    st = c.tests(labels(counts(64, 0, 0, 0)))
    fair = st["primary_without_leaning_tasks"]
    assert fair["tasks"] == 64 - len(c.LEANING) == fair["first_only"]


def test_a_task_missing_from_one_arm_drops_out_of_its_comparisons_only():
    lab = labels(counts(60, 30, 40, 5))
    del lab[f"id-ask/id-{TASKS[0]}"]
    st = c.tests(lab)
    assert st["answers"]["id-ask"] == 63
    assert st["family"]["primary_en_ask_vs_id_ask"]["tasks"] == 63
    assert st["family"]["en_ask_vs_en_neutral"]["tasks"] == 64
    assert st["gap_change"]["tasks"] == 63


def test_committed_key_is_the_seeded_shuffle_of_the_committed_answers():
    # pins the shuffle seed and each item's fields: the committed packet, rebuilt from the answers
    key = json.loads((ROOT / c.KEY).read_text(encoding="utf-8"))
    items, rebuilt = c.blind_items(SUITE, c.load_arms(ROOT / c.OUT))
    assert rebuilt == key
    assert (ROOT / c.BLIND_1).read_text(encoding="utf-8") == a.jsonl(items)
