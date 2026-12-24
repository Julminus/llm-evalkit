"""scripts/measure_belebele_forced.py (S6aq): S6ap's questions with the answer forced to a
letter. The tests, names and loader it shares with S6ap are tested in test_belebele.py."""

import asyncio
import json
import sys
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from evalkit.providers.base import GenerationParams, Prompt
from tests.test_belebele import ITEMS, rows_of

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_belebele as b
    import measure_belebele_forced as f
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))


def test_the_registered_settings():
    assert f.SCHEMA == {"type": "string", "enum": ["A", "B", "C", "D"]}
    assert (f.PRIMARY, f.ORDERS) == ("original", {"original": 0, "shifted": 2})
    assert (f.MAX_INVALID, datetime(2026, 12, 22, 4, 45)) == (9, f.DEADLINE)
    assert list(b.DIGESTS.items()) == list(f.DIGESTS.items())[:5]  # S6ap's five, first
    assert [*b.MODELS, *f.NEW] == f.MODELS
    assert len(f.MODELS) == len(set(f.DIGESTS.values())) == 12


def test_every_chat_request_carries_the_schema_and_nothing_else_changes():
    sent = {}

    def handler(request):
        sent.setdefault(request.url.path, []).append(json.loads(request.content or b"{}"))
        return httpx.Response(200, json={"message": {"content": '"B"'}, "done_reason": "stop"})

    async def ask(cls):
        async with cls(
            "m", host="http://x.test:1", transport=httpx.MockTransport(handler)
        ) as provider:
            await provider._client.post("/api/show", json={"model": "m"})
            await provider.generate(Prompt(user="Hi"), GenerationParams(temperature=0))
            return await provider.generate(Prompt(user="Q"), GenerationParams(temperature=0))

    assert asyncio.run(ask(f.Forced)).text == '"B"'
    asyncio.run(ask(f.OllamaProvider))
    chats = sent["/api/chat"]
    assert chats[:2] == [plain | {"format": f.SCHEMA} for plain in chats[2:]]
    assert sent["/api/show"] == [{"model": "m"}] * 2


@pytest.mark.parametrize(
    ("reply", "letter"),
    [('"A"', "A"), ('"D"\n', "D"), ("B", None), ("(B)", None), ('"E"', None), ('"b"', None),
     ("", None), ('"A', None), ('["A"]', None), ("1", None), ('"A" "B"', None), ('"AB"', None)],
)  # fmt: skip
def test_only_the_four_json_strings_are_a_letter(reply, letter):
    assert f.letter_of(reply) == letter


def test_shifting_moves_every_choice_and_the_key_together():
    moved = f.shifted(ITEMS, 2)
    for q, i in ITEMS.items():
        for lg in b.FILES:
            old, new = i[lg]["choices"], moved[q][lg]["choices"]
            assert new == [*old[2:], *old[:2]]
            gold_text = old["ABCD".index(i["gold"])]
            assert new["ABCD".index(moved[q]["gold"])] == gold_text
            assert moved[q][lg]["question"] == i[lg]["question"]
        assert moved[q]["gold"] != i["gold"]
    assert f.shifted(ITEMS, 0) == ITEMS


# ---------------------------------------------------------------- the answer step, faked


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """The answer step with no model and no git: `calls` lists the loads that ran."""
    log = tmp_path / "server.log"
    log.write_text("", encoding="utf-8")
    state = SimpleNamespace(
        calls=[], out=tmp_path / "out", lines=1, failed=0, reply='"A"', bad=0, remote="origin/x",
        dirty="", now=datetime(2026, 12, 22, 3, 0), checked=[], gpu=100, limits=[],
        lock=tmp_path / "gpu.lock",
    )  # fmt: skip

    async def unload(host):
        return None

    def answer(host, models, suite, out, provider_cls):
        assert provider_cls is f.Forced
        state.calls.append((out.name, *models, len(suite.cases)))
        state.prompt = suite.cases[0].prompt
        with log.open("a", encoding="utf-8") as file:
            file.write((b.t3.NO_CACHE + "\n") * state.lines)
        out.mkdir(parents=True, exist_ok=True)
        replies = [
            {"id": c.id, "response": "(A)" if n < state.bad else state.reply}
            for n, c in enumerate(suite.cases)
        ]
        mt.answers_path(models[0], out).write_text(
            "".join(json.dumps(r) + "\n" for r in replies), encoding="utf-8"
        )
        info = {"answers": {models[0]: {"failed": dict.fromkeys(range(state.failed), "x")}}}
        (out / "answers-meta.json").write_text(json.dumps(info), encoding="utf-8")

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return state.now if tz is None else datetime(2026, 12, 21, 20, 0, tzinfo=tz)

    def git(*args):
        return {"branch": state.remote, "status": state.dirty}.get(args[0], "abc")

    def checks(host, log, digests):
        state.checked.append(digests)
        return "0.40.18"

    monkeypatch.setattr(b, "server_checks", checks)
    monkeypatch.setattr(b, "gpu_used_mib", lambda: state.gpu)
    monkeypatch.setattr(f.s2, "LOCK", state.lock)
    monkeypatch.setattr(b, "git", git)
    monkeypatch.setattr(f.t3, "unload", unload)
    monkeypatch.setattr(f.s2, "gpu_lock", lambda **k: nullcontext())
    monkeypatch.setattr(f.s2, "memory_peaks", lambda *a, **k: nullcontext({"commit_gb": 1.0}))
    monkeypatch.setattr(f.s2, "wait_for_commit", lambda limit: state.limits.append(limit) or 20.0)
    monkeypatch.setattr(f.mt, "cmd_answer", answer)
    monkeypatch.setattr(f, "datetime", Clock)
    monkeypatch.setattr(f, "DEADLINE", datetime(2026, 12, 22, 4, 45))
    state.run = lambda: f.cmd_answer(ITEMS, "http://h", log, state.out)
    state.record = lambda: json.loads((state.out / "answers-run.json").read_text("utf-8"))
    return state


def test_every_load_runs_once_original_order_first(fake):
    fake.run()
    n = 2 * (len(ITEMS) - len(b.smoke_ids(ITEMS)))
    assert fake.calls == [(o, m, n) for o in ("original", "shifted") for m in f.MODELS]
    assert "(A) gamma\n(B) delta\n(C) alpha\n(D) beta" in fake.prompt  # the shifted order's
    assert fake.checked == [f.DIGESTS]
    assert set(fake.limits) == {24.0}
    assert all(x["valid"] and x["invalid_replies"] == 0 for x in fake.record()["loads"])
    fake.run()  # nothing left to do
    assert len(fake.calls) == 24


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"remote": ""}, "no remote branch"),
        ({"dirty": " M x"}, "tracked files changed"),
        ({"now": datetime(2026, 12, 22, 4, 45)}, "original llama3.1:8b not started"),
        ({"gpu": 5001}, "in use by others"),
        ({"lines": 2}, "invalid load"),
        ({"failed": 10}, "invalid load"),
        ({"bad": 10}, "invalid load"),
    ],
)
def test_the_guards_stop_the_run(fake, change, message):
    vars(fake).update(change)
    with pytest.raises(SystemExit, match=message):
        fake.run()


def test_nine_failed_and_nine_invalid_are_allowed_and_an_invalid_reply_is_wrong(fake):
    fake.bad = fake.failed = 9
    fake.run()
    rows = f.score(ITEMS, fake.out)["scores"]["original"]["mistral:7b"]
    assert sum(x == [None, False] for r in rows.values() for x in r.values()) == 9


def test_a_model_is_given_up_after_three_starts_and_an_unfinished_run_waits_for_the_deadline(fake):
    fake.lines = 0
    for _ in range(3):
        with pytest.raises(SystemExit, match="invalid load"):
            fake.run()
    kept = {p.name for p in (fake.out / "original").glob("*.set-aside-*")}
    assert kept == {f"original-llama3.1-8b.set-aside-{n}.jsonl" for n in (1, 2)}
    with pytest.raises(SystemExit, match="not finished"):
        f.score(ITEMS, fake.out)
    fake.lines = 1
    fake.run()
    assert fake.calls[3][:2] == ("original", "aya-expanse:8b")
    scores = f.score(ITEMS, fake.out)["scores"]
    assert list(scores["original"]) == f.MODELS[1:]
    assert list(scores["shifted"]) == f.MODELS


def test_after_the_deadline_the_missing_loads_have_no_result(fake):
    fake.failed = 10
    with pytest.raises(SystemExit):
        fake.run()
    fake.now = f.DEADLINE
    fake.lock.write_text("evalkit S6aq", encoding="utf-8")  # a load may still be running
    with pytest.raises(SystemExit, match="not finished"):
        f.score(ITEMS, fake.out)
    fake.lock.unlink()
    assert f.score(ITEMS, fake.out)["scores"] == {"original": {}, "shifted": {}}


def test_score_marks_the_shifted_order_by_its_own_key(fake):
    fake.run()
    saved = f.score(ITEMS, fake.out)
    assert list(saved["passage"]) == b.sample_ids(ITEMS)
    for order, right in (("original", "A"), ("shifted", "C")):  # a C moved two on is an A
        for q, r in saved["scores"][order]["gemma3:4b"].items():
            assert r["en"] == r["id"] == ["A", ITEMS[q]["gold"] == right]


# ---------------------------------------------------------------- the readings


def test_each_group_is_answered_by_its_own_models_with_holm_over_all_twelve():
    gap = rows_of([(1, 0)] * 40 + [(1, 1)] * 160)
    even = rows_of([(1, 0), (0, 1)] * 2 + [(1, 1)] * 196)
    edge = rows_of([(1, 0)] * 11 + [(0, 1)] + [(1, 1)] * 188)
    assert 0.05 / 12 < mt.mcnemar_p(11, 1) < 0.05 / 4
    passage = {q: n for n, q in enumerate(gap)}
    res = f.one_order(
        dict.fromkeys(f.MODELS, even) | {"gemma3:4b": gap, "mistral:7b": edge}, passage
    )
    rows = res["per_model"]
    assert rows["gemma3:4b"]["status"] == "gap"
    assert not rows["mistral:7b"]["holm_rejected"]
    assert not rows["mistral:7b"]["mcnemar_holm_rejected"]
    said = "shown in 1 of 7 models that were not picked for a gap: gemma3:4b"
    assert res["answers"]["B"] == said
    assert res["answers"]["A"].startswith(
        "not shown: with the answer forced, no model with a result"
    )
    assert rows["gemma3:4b"]["letters_given"]["id"] == {"A": 160, "B": 40}
    part = f.one_order({"gemma3:4b": gap, "mistral:7b": edge}, passage)
    assert part["answers"]["B"].startswith(
        f"{said} (no result: llama3.2:3b, qwen2.5:3b, qwen2.5:7b"
    )
    assert not part["per_model"]["mistral:7b"]["holm_rejected"]  # the absent count as p = 1


ROWS = {s: {"status": s, "reading": b.STATUS[s], "floor_note": False} for s in b.STATUS}


def test_the_words_for_a():
    def said(*statuses):
        return f.answer_a({m: ROWS[s] for m, s in zip(b.MODELS, statuses, strict=False)})

    stands = "S6ap's gap stands with no reading rule involved"
    assert said("gap", "gap", "small", "gap", "gap") == (
        f"{stands}, in all five models: llama3.1:8b, aya-expanse:8b, mistral:7b (under 5 points), "
        "granite3.3:8b, phi4-mini:3.8b"
    )
    some = said("gap", "closed", "unclear", "small")
    assert some.startswith(
        f"{stands} in 2 of 5 models: llama3.1:8b, granite3.3:8b (under 5 points); not"
    )
    assert f"aya-expanse:8b ({b.STATUS['closed']}), mistral:7b ({b.STATUS['unclear']})" in some
    assert some.endswith(" (no result: phi4-mini:3.8b)")
    assert said("gap") == f"{stands} in 1 of 5 models: llama3.1:8b (no result: " + (
        "aya-expanse:8b, mistral:7b, granite3.3:8b, phi4-mini:3.8b)"
    )
    assert said("reversed").startswith("not shown: with the answer forced, no model with a result")
    assert said().startswith("not answered (no result: llama3.1:8b")


def test_the_words_for_b():
    def said(rows):
        return f.answer_b(dict(zip(f.NEW, rows, strict=False)))

    closed = [ROWS["closed"]] * 6
    none = "no gap of 5 points or more with English ahead in any of the seven new models"
    assert said([*closed, ROWS["reversed"]]) == none
    unsure = "not shown in the seven new models, and not ruled out in every one of them"
    assert said([*closed, ROWS["unclear"]]) == unsure
    assert said([*closed, ROWS["closed"] | {"floor_note": True}]) == unsure
    assert said(closed) == f"{unsure} (no result: qwen2.5:14b)"
    assert said([*closed, ROWS["small"]]) == (
        "shown in 1 of 7 models that were not picked for a gap: qwen2.5:14b (under 5 points)"
    )
    assert said([]).startswith("not answered (no result: llama3.2:3b")


def test_the_order_note():
    assert f.order_note(ROWS["gap"], ROWS["gap"]) == "same row in both orders"
    assert f.order_note(ROWS["gap"], ROWS["small"]) == "depends on the order of the choices"
    assert "not checked" in f.order_note(ROWS["gap"], None)


def test_same_choice_follows_the_choice_not_the_letter():
    first = {"m": {"q1": {"en": ["A", True], "id": ["B", False]}, "q2": {"en": ["D", True]}}}
    second = {"m": {"q1": {"en": ["C", True], "id": ["B", False]}, "q2": {"en": [None, False]}}}
    assert f.same_choice(first, second) == {"m": {"en": 0.5, "id": 0.0}}


def test_the_change_against_the_free_replies():
    free = rows_of([(1, 1)] * 60 + [(1, 0)] * 40)
    forced = rows_of([(1, 0)] * 30 + [(1, 1)] * 30 + [(1, 0)] * 40)
    passage = {q: n for n, q in enumerate(free)}
    res = f.against_free(forced, free, passage)
    assert (res["questions"], res["gap_change"], res["reading"]) == (100, 0.3, f.SIZE["larger"])
    assert res["free_right"] == {"en": 100, "id": 60}
    assert res["forced_right"] == {"en": 100, "id": 30}
    assert res["same_letter"] == {"en": 100, "id": 70}
    assert f.against_free(free, forced, passage)["reading"] == f.SIZE["smaller"]
    assert f.against_free(free, free, passage)["reading"] == f.SIZE["same"]
    little = rows_of([(1, 0)] * 2 + [(1, 1)] * 58 + [(1, 0)] * 40)  # +2 points, 0 inside
    res = f.against_free(little, free, passage)
    assert (res["gap_change"], res["reading"]) == (0.02, f.SIZE["same"])
    free["q001"]["id"] = [None, False]
    del forced["q002"]["en"]
    assert f.against_free(forced, free, passage)["questions"] == 98


def test_summary_of_a_whole_run(fake, monkeypatch):
    fake.run()
    saved = f.score(ITEMS, fake.out)
    del saved["scores"]["shifted"]["gemma3:12b"]
    (fake.out / "scores.json").write_text(b.dump_scores(saved), encoding="utf-8")
    s6ap = fake.out / "s6ap"
    s6ap.mkdir()
    free = {"passage": saved["passage"], "scores": {b.PRIMARY: saved["scores"]["original"]}}
    (s6ap / "scores.json").write_text(json.dumps(free), encoding="utf-8")
    res = f.summarise(fake.out, s6ap)
    notes = res["order_notes"]
    assert "not checked" in notes.pop("gemma3:12b")
    assert notes == {m: "same row in both orders" for m in f.MODELS if m != "gemma3:12b"}
    assert (
        res["shifted"]["per_model"]["mistral:7b"]["en_right"]
        != (res["original"]["per_model"]["mistral:7b"]["en_right"])
    )
    assert res["same_choice_in_both_orders"]["qwen2.5:14b"] == {"en": 0.0, "id": 0.0}  # always "A"
    against = res["against_s6ap_free_replies"]
    assert list(against) == b.MODELS
    assert all(r["free_right"] == r["forced_right"] for r in against.values())  # the original order
    assert res["original"]["per_model"]["mistral:7b"]["invalid"] == {"en": 0, "id": 0}
    (s6ap / "scores.json").write_text(json.dumps(free | {"passage": {}}), encoding="utf-8")
    with pytest.raises(SystemExit, match="not S6ap's questions"):
        f.summarise(fake.out, s6ap)


SAVED = json.loads((ROOT / f.OUT / "scores.json").read_text(encoding="utf-8"))
SUMMARY = json.loads((ROOT / "docs/results/belebele-forced.json").read_text(encoding="utf-8"))


def test_the_published_primary_result_is_rebuilt_from_the_scores():
    got = f.one_order(SAVED["scores"][f.PRIMARY], SAVED["passage"])
    assert got == SUMMARY[f.PRIMARY]


def test_the_rest_of_the_summary_is_rebuilt_too(monkeypatch):
    """All of it but the intervals and the words that follow from them (slow; the primary ones
    and those against the free replies are rebuilt in their own tests)."""
    monkeypatch.setattr(f, "bootstrap_ci", lambda *a, **k: (0.0, 1.0))
    monkeypatch.setattr(b, "bootstrap_ci", lambda *a, **k: (0.0, 1.0))
    monkeypatch.chdir(ROOT)

    def without_intervals(x):
        if isinstance(x, dict):
            return {k: without_intervals(v) for k, v in x.items() if k not in ("ci95", "reading")}
        return x

    assert without_intervals(f.summarise()) == without_intervals(SUMMARY)


def test_the_change_against_s6aps_free_replies_is_rebuilt(monkeypatch):
    monkeypatch.chdir(ROOT)
    free = json.loads((b.OUT / "scores.json").read_text(encoding="utf-8"))["scores"][b.PRIMARY]
    got = {
        m: f.against_free(SAVED["scores"][f.PRIMARY][m], free[m], SAVED["passage"])
        for m in b.MODELS
    }
    assert got == SUMMARY["against_s6ap_free_replies"]


def test_the_committed_scores_are_the_committed_replies(monkeypatch):
    """The key isn't committed, so: every letter is letter_of the reply, and right or wrong
    follows from the letter, with the key moved two places in the shifted order."""
    monkeypatch.chdir(ROOT)
    run = json.loads((f.OUT / "answers-run.json").read_text(encoding="utf-8"))
    valid = {(x["order"], x["model"]) for x in run["loads"] if x["valid"]}
    assert len(valid) == 23
    assert ("shifted", "qwen2.5:14b") not in valid  # the PC went off during it
    gold: dict[str, set[str]] = {}
    marks = []
    for order, by in f.ORDERS.items():
        ran = [m for m in f.MODELS if (order, m) in valid]
        assert list(SAVED["scores"][order]) == ran
        replies = mt.load_answers(ran, f.OUT / order)
        for m, rows in SAVED["scores"][order].items():
            assert len(replies[m]) == 2 * len(rows) == 1754
            for q, row in rows.items():
                for lg, (letter, right) in row.items():
                    assert letter == f.letter_of(replies[m][f"{lg}-{q}"]) is not None
                    original = b.LETTERS[(b.LETTERS.index(letter) - by) % 4]
                    marks.append((q, original, right))
                    if right:
                        gold.setdefault(q, set()).add(original)
    assert all(len(x) == 1 for x in gold.values())
    assert all(right == (letter in gold.get(q, ())) for q, letter, right in marks)
