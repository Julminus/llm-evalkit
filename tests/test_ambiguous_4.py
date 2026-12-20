"""scripts/measure_ambiguous_4.py (S6ak): the suite, the arms, echo, the tests."""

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
    import measure_ambiguous_4 as d
    import measure_judge_strict_2 as s2
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / d.SUITE)
TASKS = sorted({mt.task_of(x.id) for x in SUITE.cases})


def test_tasks_are_new_paired_and_carry_readings():
    assert len(TASKS) == 64
    assert len(SUITE.cases) == 128
    older = [load_suite(ROOT / p) for p in (mt.SUITE, a.SUITE, b.SUITE, c.SUITE)]
    for old in older:  # S6o, S6aa, S6ab, S6aj
        assert not set(TASKS) & {mt.task_of(x.id) for x in old.cases}
        assert not {x.prompt for x in SUITE.cases} & {x.prompt for x in old.cases}
    for t in TASKS:
        pair = [x for x in SUITE.cases if mt.task_of(x.id) == t]
        assert {x.language for x in pair} == {"en", "id"}
        assert pair[0].rubric.criteria == pair[1].rubric.criteria
        assert pair[0].tags == pair[1].tags
    assert all(x.tags[0] == "ambiguous" and len(x.tags) == 2 for x in SUITE.cases)
    assert all(x.rubric.criteria[0].startswith("Readings: ") for x in SUITE.cases)


def test_arms_add_only_their_sentence_and_reuse_s6aj_s():
    assert a.DIGESTS["llama3.1:8b"] == d.DIGEST
    assert d.ARMS["en-ask"][1] == c.ASK_EN
    assert d.ARMS["id-ask"][1] == c.ASK_ID
    bare = {x.id: x.prompt for x in SUITE.cases}
    for arm, (lang, sentence) in d.ARMS.items():
        assert arm.startswith(lang)
        assert bool(sentence) == ("ask" in arm)
        cases = d.arm_suite(SUITE, arm).cases
        assert len(cases) == 64
        assert all(x.language == lang for x in cases)
        want = [f"{bare[x.id]} {sentence}".rstrip() for x in cases]
        assert [x.prompt for x in cases] == want  # bare arms: no trailing space


def test_echo_rule():
    s = c.ASK_ID
    assert d.echoes("Maksud saya yang mana.", s)  # S6aj's seven
    assert d.echoes("pertanyaan INI bisa, punya lebih", s)  # case and punctuation ignored
    assert not d.echoes("Maksud Anda yang mana?", s)  # 3 words of the sentence: not an echo
    assert not d.echoes("Maksud saya", s)
    assert not d.echoes("", s)
    assert d.echoes("arti yang saya maksud", d.ASK2_ID)
    assert not d.echoes("yang saya maksud", d.ASK2_ID)
    assert d.echoes("yang saya maksud", d.ASK2_ID, n=3)
    ans = {arm: {f"{arm[:2]}-{TASKS[0]}": "maksud saya yang mana"} for arm in d.ARMS}
    echo = d.echo_by_arm(ans)
    assert echo["id-ask"][TASKS[0]]
    assert not echo["id-ask2"][TASKS[0]]
    assert not echo["en-bare"][TASKS[0]]
    assert not echo["id-bare"][TASKS[0]]


def test_the_s6aj_calibration_in_the_comment():
    """The ECHO_WORDS comment's numbers: 12 echoes, 9 empty, on S6aj's id-ask arm."""
    answers = mt.load_answers([d.MODEL], ROOT / c.OUT / "id-ask")[d.MODEL]
    labels = json.loads((ROOT / c.LABELS).read_text(encoding="utf-8"))
    echo = [i for i, t in answers.items() if d.echoes(t, c.ASK_ID)]
    assert len(echo) == 12
    assert sum(labels[f"id-ask/{i}"] == "no" for i in echo) == 9


def test_blind_items_hide_the_arm_and_round_trip():
    items, key = d.blind_items(SUITE, answers())
    assert len(items) == len(key) == 320
    bare = {x.id: x.prompt for x in SUITE.cases}
    for it in items:
        assert set(it) == {"item", "language", "prompt", "readings", "answer"}
        _, arm, case = key[it["item"]].split("/")
        assert it["answer"] == f"{arm} says {case}"
        assert it["prompt"] == bare[case]
    assert d.blind_items(SUITE, answers())[1] == key  # fixed seed
    assert sum(i["language"] == "id" for i in items) == 192


def answers(echo: dict[str, int] | None = None) -> dict[str, dict[str, str]]:
    """Each arm's first `echo[arm]` tasks answer with the arm's whole sentence."""
    echo = echo or {}
    return {
        arm: {
            x.id: d.ARMS[arm][1] if n < echo.get(arm, 0) else f"{arm} says {x.id}"
            for n, x in enumerate(d.arm_suite(SUITE, arm).cases)
        }
        for arm in d.ARMS
    }


def labels(counts: dict[str, int], offset: dict[str, int] | None = None) -> dict[str, str]:
    """Each arm notices `counts[arm]` tasks, starting at task `offset[arm]` (default 0)."""
    offset = offset or {}
    return {
        f"{arm}/{lang}-{t}": "yes" if 0 <= i - offset.get(arm, 0) < counts[arm] else "no"
        for arm, (lang, _) in d.ARMS.items()
        for i, t in enumerate(TASKS)
    }


def counts(en_bare: int, id_bare: int, en_ask: int, id_ask: int, id_ask2: int) -> dict[str, int]:
    return dict(zip(d.ARMS, (en_bare, id_bare, en_ask, id_ask, id_ask2), strict=True))


def test_readings():
    # every id-ask answer is its sentence: an echo, empty where labelled no (42); id-ask2 none
    st = d.tests(labels(counts(35, 6, 61, 22, 25)), answers({"id-ask": 64}))
    fam, r = st["family"], st["readings"]
    assert (fam["primary_en_ask_vs_id_ask"]["first_only"], fam["primary_en_ask_vs_id_ask"]["second_only"]) == (39, 0)  # fmt: skip
    assert r["primary"].startswith("replicated")
    assert r["second_wording"].startswith("the gap persists")
    assert r["combined"].startswith("the gap is not one Indonesian wording's")
    assert st["empty_echoes"]["id-ask"] == 64 - 22
    assert st["empty_echoes"]["id-ask2"] == 0
    assert fam["empty_echo_id_ask_vs_id_ask2"]["first_only"] == 42
    assert r["echo"] == "the second wording drew fewer empty echoes than S6aj's"
    assert fam["en_ask_vs_en_bare"]["holm_rejected"]
    assert fam["id_ask_vs_id_bare"]["holm_rejected"]
    # bare gap on tasks 6-34, ask gap on 22-60: narrowed on 6-21, widened on 35-60
    assert (fam["gap_change_bare_control"]["narrowed"], fam["gap_change_bare_control"]["widened"]) == (16, 26)  # fmt: skip
    assert r["gap_change"].startswith("no evidence that asking changed the gap")
    st = d.tests(labels(counts(35, 6, 61, 22, 61)), answers())
    assert st["readings"]["second_wording"].startswith("closed under the second wording")
    assert st["readings"]["combined"].startswith("the wording mattered")
    assert st["readings"]["echo"].startswith("no evidence")
    st = d.tests(labels(counts(35, 6, 40, 40, 40)), answers())
    assert st["readings"]["primary"].startswith("not replicated")
    assert st["readings"]["combined"].startswith("no gap under either wording")
    st = d.tests(labels(counts(35, 6, 10, 40, 40)), answers())
    assert st["readings"]["primary"].startswith("reversed")
    assert st["readings"]["combined"] == "mixed: see the parts"
    st = d.tests(labels(counts(35, 6, 40, 34, 34), {"id-ask": 9, "id-ask2": 9}), answers())
    assert st["readings"]["primary"].startswith("not shown either way")
    st = d.tests(labels(counts(0, 0, 0, 0, 0)), answers({"id-ask2": 20}))
    assert st["readings"]["echo"] == "the second wording drew more empty echoes than S6aj's"


def test_gap_change_sign():
    # tasks 0-9: English bare ahead only; with asking both notice: the gap narrowed on 10
    st = d.tests(labels(counts(10, 0, 10, 10, 10)), answers())
    g = st["family"]["gap_change_bare_control"]
    assert (g["tasks"], g["narrowed"], g["widened"], g["mean"]) == (64, 10, 0, round(10 / 64, 3))
    assert st["readings"]["gap_change"].startswith("asking narrowed")
    assert st["descriptive"]["gap_change_second_wording"]["narrowed"] == 10


def test_holm_is_over_the_six_and_uses_the_unrounded_p(monkeypatch):
    st = d.tests(labels(counts(35, 6, 61, 22, 25)), answers({"id-ask": 64}))
    assert set(st["family"]) == set(d.FAMILY)
    assert len(d.FAMILY) == 6
    # only the primary's p is set; every other McNemar p is 1 and the gap change's sign-flip
    # p (16 tasks narrowed, 26 widened) is far above 0.05 / 6, so the primary is Holm's first
    for p, rejected in ((0.00833, True), (0.008334, False)):  # 0.05 / 6 = 0.0083333...
        monkeypatch.setattr(d.mt, "mcnemar_p", lambda x, y, p=p: p if (x, y) == (39, 0) else 1.0)
        fam = d.tests(labels(counts(35, 6, 61, 22, 25)), answers({"id-ask": 64}))["family"]
        assert fam["primary_en_ask_vs_id_ask"]["holm_rejected"] is rejected  # unrounded p
    # the readings follow Holm, not p < 0.05: at 0.02 the primary is not rejected (first step
    # 0.05 / 6) and its interval stays wide, so "not shown"; the second wording at 0.02 too
    monkeypatch.setattr(d.mt, "mcnemar_p", lambda x, y: 0.02)
    st = d.tests(labels(counts(35, 6, 61, 22, 25)), answers({"id-ask": 64}))
    r = st["readings"]
    assert not any(row["holm_rejected"] for row in st["family"].values())
    assert r["primary"].startswith("not shown either way")
    assert r["second_wording"].startswith("not shown under the second wording")
    assert r["echo"].startswith("no evidence")
    assert r["en_ask_vs_en_bare"] == r["id_ask_vs_id_bare"] == "no evidence"


def test_combined_and_the_ask_vs_bare_readings():
    assert d.combined("gap", "unclear") == "mixed: see the parts"
    assert d.combined("unclear", "closed") == "mixed: see the parts"
    st = d.tests(labels(counts(35, 6, 61, 22, 25)), answers())
    assert st["readings"]["en_ask_vs_en_bare"] == "raised"
    st = d.tests(labels(counts(40, 30, 5, 2, 2)), answers())
    assert st["readings"]["en_ask_vs_en_bare"] == "lowered (direction not registered)"
    # en-bare noticed 40 tasks, id-bare 30: 10 against 0, exact p = 2 * 0.5**10, by hand
    assert st["descriptive"]["en_bare_vs_id_bare"]["p_exact"] == 0.00195
    st = d.tests(labels(counts(0, 0, 64, 0, 0)), answers())
    assert set(st["without_leaning_tasks"]) == {"primary", "second_wording"}
    for row in st["without_leaning_tasks"].values():
        assert row["p_exact"] == 2.27e-13  # 43 against 0: 2 * 0.5**43


def test_power_grid(monkeypatch):
    calls = []
    monkeypatch.setattr(
        d.mt, "power", lambda *x, **k: calls.append(x) or {"one_model": k["models"]}
    )
    grid = d.cmd_power(sims=10)
    assert len(grid) == len(d.SCENARIOS)
    assert all(v == {"alpha_over_6": 6, "alpha": 1} for v in grid.values())  # 0.05 / 6
    assert {x[0] for x in calls} == {64}


def test_leaning_tasks_are_the_marked_ones_and_drop_out():
    notes = {mt.task_of(x.id): x.rubric.criteria[0] for x in SUITE.cases}
    assert {t for t, n in notes.items() if "lean:" in n} == d.LEANING
    st = d.tests(labels(counts(0, 0, 64, 0, 0)), answers())
    for row in st["without_leaning_tasks"].values():
        assert row["tasks"] == 64 - len(d.LEANING) == row["first_only"]


def test_a_task_missing_from_one_arm_drops_out_of_its_comparisons_only():
    lab = labels(counts(35, 6, 61, 22, 25))
    del lab[f"id-ask/id-{TASKS[0]}"]
    st = d.tests(lab, answers())
    assert st["answers"]["id-ask"] == 63
    assert st["family"]["primary_en_ask_vs_id_ask"]["tasks"] == 63
    assert st["family"]["empty_echo_id_ask_vs_id_ask2"]["tasks"] == 63
    assert st["family"]["en_ask_vs_en_bare"]["tasks"] == 64
    assert st["family"]["gap_change_bare_control"]["tasks"] == 63


def test_summary_end_to_end(tmp_path):
    lab = labels(counts(35, 6, 61, 22, 25))
    key, one, two = {}, {}, {}
    for n, k in enumerate(sorted(lab)):
        item = f"b{n:03d}"
        key[item] = f"{d.MODEL}/{k}"
        one[item] = two[item] = {"label": lab[k]}
    two["b000"] = {"label": "no" if lab[key["b000"].split("/", 1)[1]] == "yes" else "yes"}
    final, stats = s2.merge_labels(one, two, {"b000": one["b000"]}, key, values=a.VALUES)
    assert final[d.MODEL] == lab
    for name, obj in (
        (d.LABELS.name, final[d.MODEL]),
        ("labels-meta.json", {"stats": stats}),
        (d.LABELLERS[0].name, one),
        (d.LABELLERS[1].name, two),
        (d.KEY.name, key),
    ):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    for arm, per in answers({"id-ask": 64}).items():
        (tmp_path / arm).mkdir()
        rows = "".join(json.dumps({"id": i, "response": t}) + "\n" for i, t in per.items())
        mt.answers_path(d.MODEL, tmp_path / arm).write_text(rows, encoding="utf-8")
    res = d.summarise(tmp_path)
    assert res["reading"].startswith("replicated")
    assert "English 61 vs Indonesian 22 of 64" in res["reading"]
    assert "the gap persists under the second Indonesian wording" in res["reading"]
    assert set(res["sensitivity"]) == {"agreed only", "yes", "no", "labeller 1", "labeller 2"}
    assert sum(res["sensitivity"]["agreed only"]["answers"].values()) == 319
    assert len(res["echoes"]["id-ask"]) == 64
    assert res["echoes"]["id-ask2"] == []
    assert res["reply_shape"]["id-ask2"]["replies"] == 64
    assert sum(g["tasks"] for g in res["by_group"].values()) == 64
    assert sum(g["id-ask"] for g in res["by_group"].values()) == 22
    assert len(res["by_group"]) == 10  # nine groups and "person"


def test_committed_key_is_the_seeded_shuffle_of_the_committed_answers():
    # pins the shuffle seed and each item's fields: the committed packet, rebuilt from the answers
    key = json.loads((ROOT / d.KEY).read_text(encoding="utf-8"))
    items, rebuilt = d.blind_items(SUITE, d.load_arms(ROOT / d.OUT))
    assert rebuilt == key
    assert (ROOT / d.BLIND_1).read_text(encoding="utf-8") == a.jsonl(items)
