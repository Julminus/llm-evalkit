"""scripts/measure_belebele.py (S6ap): the EN/ID gap on a benchmark translated by people. The
dataset is not in the repository, so its loading is tested on made-up rows."""

import hashlib
import json
import random
import sys
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_belebele as b
    import measure_traps as mt
finally:
    sys.path.remove(str(ROOT / "scripts"))


def row(link, n, gold=1, words="", dup=False):
    return {
        "link": link,
        "question_number": n,
        "flores_passage": f"{words}passage {link} ",
        "question": f"{words}question {n}?",
        "mc_answer1": "alpha",
        "mc_answer2": "beta",
        "mc_answer3": "gamma",
        "mc_answer4": "Beta" if dup else "delta",
        "correct_answer_num": str(gold),
    }


def dataset(passages=30):
    """`passages` passages, two questions each but the last (one); the first has a question
    with the same choice twice. The Indonesian rows come in another order."""
    keys = [(f"w/{p}", n) for p in range(passages) for n in (1, 2)][:-1]
    en = {k: row(*k, gold=1 + i % 4, dup=k == ("w/0", 2)) for i, k in enumerate(keys)}
    idn = {k: row(*k, gold=1 + i % 4, words="id ") for i, k in enumerate(keys)}
    return {"en": en, "id": dict(reversed(idn.items()))}


ITEMS = b.pair(dataset())


# ---------------------------------------------------------------- the items


def test_questions_are_paired_by_key_not_by_order():
    assert len(ITEMS) == 59
    assert list(ITEMS)[:2] == ["q001", "q002"]
    for i in ITEMS.values():
        assert i["id"]["passage"] == f"id passage {i['passage']}"  # outer spaces stripped
        assert i["en"]["passage"] == f"passage {i['passage']}"
    assert [ITEMS[q]["gold"] for q in ("q001", "q002", "q003", "q004", "q005")] == list("ABCDA")


def test_files_that_disagree_are_refused():
    rows = dataset()
    rows["id"]["w/3", 1]["correct_answer_num"] = "4"
    with pytest.raises(SystemExit, match="different right answers"):
        b.pair(rows)
    rows = dataset()
    del rows["id"]["w/3", 1]
    with pytest.raises(SystemExit, match="same questions"):
        b.pair(rows)


def test_only_the_pinned_files_are_read(tmp_path, monkeypatch):
    rows = dataset()
    pinned = {}
    for lang, (name, _) in b.FILES.items():
        raw = "".join(json.dumps(r) + "\n" for r in rows[lang].values()).encode()
        (tmp_path / name).write_bytes(raw)
        pinned[lang] = (name, hashlib.sha256(raw).hexdigest())
    with pytest.raises(SystemExit, match="not the pinned"):
        b.load_items(tmp_path)
    monkeypatch.setattr(b, "FILES", pinned)
    assert b.load_items(tmp_path) == ITEMS


def test_the_smoke_questions_are_whole_passages_and_hold_every_flawed_one():
    ids = b.smoke_ids(ITEMS)
    passages = {ITEMS[q]["passage"] for q in ids}
    assert len(passages) == b.SMOKE_PASSAGES == 12
    assert "w/0" in passages
    assert ids == [q for q in ITEMS if ITEMS[q]["passage"] in passages]
    assert ids == b.smoke_ids(ITEMS)


@pytest.mark.parametrize("frame", b.FRAMES)
def test_both_languages_get_the_same_frame(frame):
    en, idn = b.suite_of(ITEMS, ["q003"], frame).cases
    assert (en.id, en.language, idn.id, idn.language) == ("en-q003", "en", "id-q003", "id")
    assert idn.prompt.replace("id ", "") == en.prompt  # only the item differs
    for text in ("passage w/1", "question 1?", "alpha", "beta", "gamma", "delta"):
        assert text in en.prompt
    assert "{" not in en.prompt
    assert (en.system, en.context) == (None, None)


def test_the_frames_are_the_dataset_authors_own():
    # sample_zero_shot_instructions.md and the README's template at facebookresearch/belebele
    text = {"passage": "P1", "question": "Q1", "choices": ["w", "x", "y", "z"]}
    items = {"q001": {"en": text, "id": text}}
    prompts = [b.suite_of(items, ["q001"], f).cases[1].prompt for f in ("instruction", "minimal")]
    assert prompts == [
        "Given the following passage, query, and answer choices, output the letter corresponding "
        "to the correct answer.\n###\nPassage:\nP1\n###\nQuery:\nQ1\n###\nChoices:\n(A) w\n(B) x\n"
        "(C) y\n(D) z\n###\nAnswer:\n",
        "P: P1\nQ: Q1\nA: w\nB: x\nC: y\nD: z\nAnswer:",
    ]


def test_the_registered_settings():
    assert (b.PRIMARY, *b.FRAMES) == ("instruction", "instruction", "minimal")
    assert (b.MARGIN, b.FLOOR, b.MAX_FAILED, b.MAX_TRIES) == (0.05, 0.40, 9, 3)
    assert (b.CHECK, b.CHECK_MIN, b.COMMIT_MAX_GB, b.GPU_MAX_MIB) == (60, 0.95, 24.0, 5000)
    assert (mt.RESAMPLES, mt.SEED, mt.ALPHA) == (10_000, 11, 0.05)


def test_the_models_are_those_of_s6x_and_s6af():
    s6af = json.loads((ROOT / "docs/results/traps-3-models.json").read_text(encoding="utf-8"))
    s6x = json.loads((ROOT / "docs/results/traps-3.json").read_text(encoding="utf-8"))
    assert [s6x["model"], *s6af["models"]] == b.MODELS
    meta = ROOT / "docs/results/benchmark-traps-3/answers-meta.json"
    digests = json.loads(meta.read_text(encoding="utf-8"))["digests"]
    assert b.DIGESTS["llama3.1:8b"] == digests["llama3.1:8b"]
    assert {m: b.DIGESTS[m] for m in s6af["models"]} == s6af["run"]["digests"]


# ---------------------------------------------------------------- reading a reply

CHOICES = ["Gas", "Hot stones", "A small fire", "More speed"]


@pytest.mark.parametrize(
    ("reply", "letter"),
    [
        ("B", "B"),
        (" (B) Hot stones", "B"),
        ("**(D)** because (A) is wrong", "D"),
        ("C: A small fire\n\nThe answer is not B.", "C"),
        ("B\n\nExplanation: ...", "B"),
        ("D More speed", "D"),
        ("The correct answer is **(D) More speed**.\n\n(A) is wrong", "D"),
        ("The correct answer is:\n\n(B) Hot stones", "B"),
        ("Jawaban yang benar adalah **A: Gas**.", "A"),
        ("Jawaban: C", "C"),
        ("jawabannya adalah **B**", "B"),
        ("Pilihan yang tidak disebut adalah D) More speed. Teks", "D"),
        # a list first, the answer after it
        ("Tempatnya adalah:\n* (A) Gas\n* (B) Hot stones\n\nJadi, jawabannya adalah (C).", "C"),
        ("Jawaban yang benar adalah **D: X**. Pilihan jawaban lain salah:\n\n* **A: Gas**", "D"),
        # "A:" as "Answer:" gives way to a stated answer, but stands without one
        ("A: The text says so. The best answer is D.", "D"),
        ("A: Gas", "A"),
        ("A: Gas is not mentioned.", "A"),
        ("maka pernyataan C salah.", "C"),
        ("The passage does not mention (B) hot stones", "B"),
        ("Hot stones.", "B"),
        ("A small fire", "C"),  # the article is not the letter
        # none
        ("", None),
        ("A traveller would use a fire", None),
        ("(A) and (B) are both possible", None),
        # the choices listed again are not an answer
        (
            "Let's look at each option:\n(A) Gas: no.\n(B) Hot: yes.\n(C) No.\nSo the correct choice is (B).",
            "B",
        ),
        (
            "Mari kita lihat:\n* (A) Gas\n* (B) Batu\n* (C) Api\n\nJadi pilihan yang benar adalah (B).",
            "B",
        ),
        ("jawaban yang benar adalah:\n\nA: 4 (salah)\nB: 2 (benar)\nC: 5 (salah)", None),
        # an answer A keeps its letter when the others are explained
        ("A: Gas\n\nThe other options are mentioned:\n* B: Hot stones", "A"),
        ("**A: Gas**\n\nPenjelasan: x. Pilihan yang salah adalah B, C, dan D.", "A"),
        ("A: Gas (salah). Pilihan lain: B, C", "A"),
        ("A: The text says so, so (D) is correct. (A) is incorrect.", "D"),
        ("A: Choice (C) is correct.", "C"),
        ("A: A is correct. B is incorrect.", "A"),
        ("The correct answer is B because it says so", "B"),
        ("Jawabannya adalah A karena begitu", "A"),
        ("The answer is option B. Option A is wrong", "B"),
        ("Jawaban yang benar adalah pilihan B. Pilihan A salah", "B"),
        ("B - Hot stones", "B"),
        ("B is the correct answer", "B"),
        ("Jawabannya B.", "B"),
        ("Jawaban yang benar B.", "B"),
        ("The answer is not A. The answer is B.", "B"),
        ("Jawaban yang benar adalah B. Jawaban lain, yaitu A, C, dan D, salah.", "B"),
        ("The answer is B. The other answers, A, C and D, are wrong", "B"),
        # a remark about another choice after the answer changes nothing
        ("Jawaban yang benar adalah B. Jawaban C salah karena begitu.", "B"),
        ("Jawaban yang benar adalah (B). Jawaban (C) salah. Jawaban (D) salah.", "B"),
        ("Pilihan B benar karena begitu. Pilihan C salah.", "B"),
        ("Pilihan B adalah yang benar. Pilihan C salah.", "B"),
        ("Option B is correct because it says so. Option C is wrong.", "B"),
        ("Pilihan yang tidak disebut adalah (B). Pilihan C disebutkan dalam teks.", "B"),
        ("The option not mentioned is (B). Option C is mentioned in the passage.", "B"),
        ("The correct option is (B): Hot stones. Note that option D is mentioned.", "B"),
        ("The correct answer is (B). (A) is correct by the passage, so not the answer.", "B"),
        ("(A) Gas\n\n(B) Hot stones is mentioned in the passage.", "A"),
        ("The correct answer is:\n\n(A) Gas\n\n(B) Hot stones is mentioned.", "A"),
        ("The answer is B. Wait, the answer is C.", "B"),  # a known limit, both languages
        ("The answer is a traveller", None),
        ("Either (A) or (B)", None),
        ("Bukan (B), tetapi (C)", "C"),
        ("Dua orang meninggal.", None),
        ("b", None),  # lower case is not read
    ],
)
def test_read_letter(reply, letter):
    assert b.read_letter(reply, CHOICES) == letter


def test_a_curly_apostrophe_is_the_same_as_a_straight_one():
    choices = ["It’s banned", "x", "y", "z"]  # curly in many English choices, few Indonesian
    assert b.read_letter("It's banned", choices) == "A"
    assert b.read_letter("A: It's banned\n\nNot so: option C is right.", choices) == "A"
    assert b.plain("(A) It's banned", choices)


def test_a_text_that_two_choices_share_is_not_read():
    assert b.read_letter("Gas", ["Gas", "gas", "x", "y"]) is None


# ---------------------------------------------------------------- the tests


def rows_of(pattern):
    """[(en right, id right), ...] -> one model's rows; wrong replies say B, right ones A."""
    return {
        f"q{n:03d}": {"en": ["A" if e else "B", bool(e)], "id": ["A" if i else "B", bool(i)]}
        for n, (e, i) in enumerate(pattern, 1)
    }


def test_one_question_per_passage_is_the_mcnemar_test():
    rows = rows_of([(1, 0)] * 12 + [(0, 1)] * 3 + [(1, 1)] * 20 + [(0, 0)] * 5)
    got = b.model_test(rows, {q: n for n, q in enumerate(rows)})
    assert (got["questions"], got["passages"]) == (40, 40)
    assert (got["en_right"], got["id_right"], got["en_only"], got["id_only"]) == (32, 23, 12, 3)
    assert got["gap_en_minus_id"] == pytest.approx(9 / 40)
    assert got["p_sign_flip"] == pytest.approx(mt.mcnemar_p(12, 3))
    assert got["p_mcnemar_questions"] == mt.mcnemar_p(12, 3)
    assert 0 < got["ci95"][0] < 9 / 40 < got["ci95"][1]


def test_two_questions_on_a_passage_count_as_one_draw():
    rows = rows_of([(1, 0)] * 8 + [(1, 1)] * 2)
    got = b.model_test(rows, {q: n // 2 for n, q in enumerate(rows)})
    assert got["passages"] == 5
    assert got["p_sign_flip"] == pytest.approx(2 / 2**4)  # four passages at +2, not eight at +1
    assert got["p_mcnemar_questions"] == pytest.approx(2 / 2**8)


def test_a_missing_reply_drops_the_question_and_an_unreadable_one_is_wrong():
    rows = rows_of([(1, 1)] * 4)
    del rows["q001"]["id"]
    rows["q002"]["id"] = [None, False]
    got = b.model_test(rows, dict.fromkeys(rows, 1) | {"q003": 2})
    assert (got["questions"], got["en_right"], got["id_right"]) == (3, 3, 2)
    assert got["unreadable"] == {"en": 0, "id": 1}
    assert set(b.readable_only({"m": rows})["m"]) == {"q001", "q003", "q004"}
    rows["q003"]["en"] = [None, False]
    worst = b.against_the_gap({"m": rows})["m"]
    assert (worst["q002"]["id"], worst["q003"]["en"]) == ([None, True], [None, False])
    assert worst["q004"] == rows["q004"]


@pytest.mark.parametrize(
    ("gap", "hi", "rejected", "expected"),
    [
        (0.09, 0.12, True, "gap"),
        (0.03, 0.049, True, "small"),
        (0.03, 0.05, True, "gap"),
        (-0.09, -0.05, True, "reversed"),
        (0.01, 0.049, False, "closed"),
        (0.02, 0.05, False, "unclear"),
    ],
)
def test_status(gap, hi, rejected, expected):
    assert b.status({"gap_en_minus_id": gap, "ci95": [-1, hi]}, rejected) == expected


def test_family_holm_floor_and_missing_models():
    gap = rows_of([(1, 0)] * 40 + [(1, 1)] * 160)
    even = rows_of([(1, 0), (0, 1)] * 2 + [(1, 1)] * 196)
    low = rows_of([(1, 0), (0, 1)] * 2 + [(1, 1)] * 70 + [(0, 0)] * 126)
    passage = {q: n for n, q in enumerate(gap)}
    m = b.MODELS
    res = b.family({m[0]: gap, m[1]: even, m[2]: low}, passage)
    rows = res["per_model"]
    assert [rows[x]["status"] for x in m[:3]] == ["gap", "closed", "closed"]
    assert [rows[x]["floor_note"] for x in m[:3]] == [False, False, True]
    assert res["overall"].startswith(f"shown in 1 of 5 models: {m[0]} (no result: ")
    # 10 against 1, p = 0.012: under 0.05, but not under 0.05 / 5
    edge = rows_of([(1, 0)] * 10 + [(0, 1)] + [(1, 1)] * 189)
    assert 0.01 < mt.mcnemar_p(10, 1) < 0.05
    assert not b.family({m[0]: edge}, passage)["per_model"][m[0]]["holm_rejected"]


@pytest.mark.parametrize(
    ("statuses", "floor", "expected"),
    [
        ("closed closed closed closed closed", None, "no gap of 5 points or more"),
        ("closed reversed closed closed closed", None, "no gap of 5 points or more"),
        ("closed closed closed closed closed", 2, "not shown"),
        ("closed closed closed unclear closed", None, "not shown"),
        ("closed closed closed closed", None, "not shown"),  # a model with no result
        ("closed small closed unclear closed", None, "shown in 1 of 5 models: aya-expanse:8b"),
        ("gap small gap gap gap", None, "shown in 5 of 5 models"),
    ],
)
def test_overall(statuses, floor, expected):
    named = zip(b.MODELS, statuses.split(), strict=False)
    rows = {m: {"status": s, "floor_note": n == floor} for n, (m, s) in enumerate(named)}
    assert b.overall(rows).startswith(expected)
    assert ("no result" in b.overall(rows)) is (len(rows) < 5)


# ---------------------------------------------------------------- power


def test_flip_p_is_the_exact_test():
    rng = random.Random(1)
    for _ in range(20):
        sums = [rng.choice([-2, -1, 1, 2]) for _ in range(rng.randint(1, 12))]
        size = [abs(x) for x in sums]
        got = b.flip_p(size.count(1), size.count(2), abs(sum(sums)))
        assert got == pytest.approx(mt.sign_flip_p(sums))


def test_power_goes_the_right_way():
    none, big = (b.power(100, 20, 0.3, g, copy=0.2, sims=60) for g in (0.0, 0.25))
    assert none["alpha_over_5"] <= none["alpha"] < 0.2 < 0.9 < big["alpha_over_5"]
    assert big["upper_end_under_margin"] == 0


# ---------------------------------------------------------------- the answer step, faked


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """The answer step with no model and no git: `calls` lists the loads that ran."""
    log = tmp_path / "server.log"
    log.write_text("Listening on 127.0.0.1:11436\n", encoding="utf-8")
    dog = tmp_path / "dog.log"
    dog.write_text("", encoding="utf-8")
    state = SimpleNamespace(
        calls=[], log=log, out=tmp_path / "out", lines=1, failed={}, gpu=100, pushed=0, dirty="",
        version=b.t3.OLLAMA_VERSION, tags=dict(b.DIGESTS), now=datetime(2026, 12, 22, 0, 30),
    )  # fmt: skip

    async def meta(host):
        return {"ollama_version": state.version}

    async def tags(host):
        return state.tags

    async def unload(host):
        return None

    def answer(host, models, suite, out):
        state.calls.append((out.name, *models, len(suite.cases)))
        with log.open("a", encoding="utf-8") as f:
            f.write((b.t3.NO_CACHE + "\n") * state.lines)
        out.mkdir(parents=True, exist_ok=True)
        replies = [{"id": c.id, "response": "(A)"} for c in suite.cases]
        mt.answers_path(models[0], out).write_text(
            "".join(json.dumps(r) + "\n" for r in replies), encoding="utf-8"
        )
        info = {"answers": {models[0]: {"failed": state.failed}}}
        (out / "answers-meta.json").write_text(json.dumps(info), encoding="utf-8")

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return state.now if tz is None else datetime(2026, 12, 21, 17, 30, tzinfo=tz)

    monkeypatch.setattr(b.t3, "server_meta", meta)
    monkeypatch.setattr(b.t3, "tags_on", tags)
    monkeypatch.setattr(b.t3, "unload", unload)
    monkeypatch.setattr(b.s2, "gpu_lock", lambda **k: nullcontext())
    monkeypatch.setattr(b.s2, "memory_peaks", lambda *a, **k: nullcontext({"commit_gb": 1.0}))
    monkeypatch.setattr(b.s2, "wait_for_commit", lambda limit: 20.0)
    monkeypatch.setattr(b.mt, "WATCHDOG_LOG", dog)
    monkeypatch.setattr(b.mt, "cmd_answer", answer)
    monkeypatch.setattr(b, "gpu_used_mib", lambda: state.gpu)
    monkeypatch.setattr(b, "git", lambda *a: state.dirty if a[0] == "status" else "abc")
    monkeypatch.setattr(
        b,
        "subprocess",
        SimpleNamespace(run=lambda *a, **k: SimpleNamespace(returncode=state.pushed)),
    )
    monkeypatch.setattr(b, "datetime", Clock)
    state.run = lambda: b.cmd_answer(ITEMS, "http://127.0.0.1:11436", log, state.out)
    state.record = lambda: json.loads((state.out / "answers-run.json").read_text("utf-8"))
    return state


def test_every_load_runs_once_primary_frame_first(fake):
    fake.run()
    n = 2 * (len(ITEMS) - len(b.smoke_ids(ITEMS)))
    assert fake.calls == [(f, m, n) for f in ("instruction", "minimal") for m in b.MODELS]
    record = fake.record()
    assert all(x["valid"] for x in record["loads"])
    assert record["starts"] == [{"utc": "2026-12-21T17:30:00+00:00", "git_head": "abc"}]
    fake.run()  # nothing left to do
    assert len(fake.calls) == 10


def test_a_stopped_run_goes_on_where_it_stopped(fake):
    fake.gpu = b.GPU_MAX_MIB + 1
    with pytest.raises(SystemExit, match="in use by others"):
        fake.run()
    assert fake.calls == []
    fake.gpu, fake.lines = 100, 2  # a reload in the middle of the first load
    with pytest.raises(SystemExit, match="invalid load"):
        fake.run()
    fake.lines = 1
    fake.run()
    assert [c[1] for c in fake.calls[:3]] == [b.MODELS[0], b.MODELS[0], b.MODELS[1]]
    assert [x["valid"] for x in fake.record()["loads"]] == [False] + [True] * 10
    assert len(fake.record()["starts"]) == 2  # the first stop was before any record
    kept = {p.name for p in (fake.out / "instruction").glob("*.jsonl")}
    assert "instruction-llama3.1-8b.set-aside-1.jsonl" in kept  # the invalid load's answers
    assert len(kept) == 6


def test_a_model_without_a_valid_load_is_given_up_after_three(fake):
    fake.lines = 0
    for _ in range(3):
        with pytest.raises(SystemExit, match="invalid load"):
            fake.run()
    fake.lines = 1
    with pytest.raises(SystemExit, match="not finished"):
        b.score(ITEMS, fake.out)  # the others have not run
    fake.run()
    assert [c[1] for c in fake.calls[:4]] == [b.MODELS[0]] * 3 + [b.MODELS[1]]
    scores = b.score(ITEMS, fake.out)["scores"]
    assert list(scores["instruction"]) == b.MODELS[1:]  # its three answer files are not used
    assert list(scores["minimal"]) == b.MODELS


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"version": "0.40.19"}, "Ollama 0.40.19"),
        ({"tags": {}}, "digests"),
        ({"tags": dict(b.DIGESTS) | {"mistral:7b": "0"}}, "digests"),
        ({"lines": 0}, "invalid load"),
        ({"pushed": 1}, "not on origin/main"),
        ({"dirty": " M x"}, "tracked files changed"),
        ({"now": datetime(2026, 12, 22, 4, 0)}, "04:00 rule"),
        ({"failed": {str(n): "x" for n in range(b.MAX_FAILED + 1)}}, "invalid load"),
    ],
)
def test_the_guards_stop_the_run(fake, change, message):
    vars(fake).update(change)
    with pytest.raises(SystemExit, match=message):
        fake.run()


def test_nine_failed_requests_are_allowed(fake):
    fake.failed = {str(n): "x" for n in range(9)}
    fake.run()
    assert len(fake.calls) == 10


def test_the_start_limit():
    limits = [(23, 0, False), (3, 59, False), (4, 0, True), (11, 59, True), (12, 0, False)]
    for hour, minute, past in limits:
        assert b.past_start_limit(datetime(2026, 12, 22, hour, minute)) is past


def test_score_then_summary(fake, monkeypatch):
    fake.run()
    saved = b.score(ITEMS, fake.out)
    skip = set(b.smoke_ids(ITEMS))
    assert list(saved["passage"]) == [q for q in ITEMS if q not in skip]
    assert len(set(saved["passage"].values())) == 30 - b.SMOKE_PASSAGES
    one = saved["scores"]["instruction"][b.MODELS[0]]
    assert all(r["en"] == r["id"] == ["A", ITEMS[q]["gold"] == "A"] for q, r in one.items())
    (fake.out / "scores.json").write_text(json.dumps(saved), encoding="utf-8")
    monkeypatch.setattr(b, "traps_beside", lambda results: {})
    res = b.summarise(fake.out)
    cell = res["post_hoc"]["letter_only"]["minimal"]["mistral:7b"]["id"]
    assert (cell["letter_only"], cell["others"]) == (len(saved["passage"]), 0)
    assert cell["letter_only_right"] == sum(r["id"][1] for r in one.values())
    assert {r["status"] for r in res["instruction"]["per_model"].values()} == {"closed"}
    assert all(res["same_status_in_both_frames"].values())
    n = len(saved["passage"])
    assert res["minimal"]["letters_given"]["phi4-mini:3.8b"] == {"en": {"A": n}, "id": {"A": n}}


def test_the_blind_reader_gets_replies_without_the_answer(fake, monkeypatch):
    fake.run()
    path = mt.answers_path(b.MODELS[0], fake.out / b.PRIMARY)
    rows = [json.loads(x) for x in path.read_text("utf-8").splitlines()]
    for n, r in enumerate(rows):
        r["response"] = "no idea" if n < 10 else "The answer is (C) gamma"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    saved = b.score(ITEMS, fake.out)
    (fake.out / "scores.json").write_text(json.dumps(saved), encoding="utf-8")
    monkeypatch.setattr(b, "CHECK", 6)
    packet = b.check_packet(ITEMS, fake.out)
    assert len(packet) == 12  # 6 a language; the other models' "(A)" leaves nothing to judge
    assert set(packet[0]) == {"item", "key", "choices", "reply"}
    assert sum(r["reply"] == "no idea" for r in packet) == 6  # half of each language
    key = {r["item"]: r["key"] for r in packet}
    letters = {r["item"]: None if r["reply"] == "no idea" else "C" for r in packet}
    read = b.join_reader(letters, key)
    res = b.check_result(read, saved["scores"])
    assert set(res) == {"instruction"}
    assert [res["instruction"][lg]["agree"] for lg in ("en", "id")] == [6, 6]
    assert res["instruction"]["reliable"]
    wrong = next(k for k, x in read.items() if "/id-" in k and x)
    res = b.check_result(read | {wrong: "D"}, saved["scores"])["instruction"]
    assert res["id"]["disagreements"] == {wrong.split("/", 1)[1]: ["C", "D"]}
    assert (res["id"]["misread"], res["en"]["misread"]) == (1, 0)
    assert not res["reliable"]  # 5 of 6 in Indonesian
    with pytest.raises(SystemExit, match="every item"):
        b.join_reader(dict(list(letters.items())[1:]), key)
    # the summary carries it, and the readable-only variant drops the ten replies' questions
    (fake.out / "reader.json").write_text(json.dumps(read), encoding="utf-8")
    monkeypatch.setattr(b, "traps_beside", lambda results: {})
    res = b.summarise(fake.out)
    assert res["reader_check"]["instruction"]["reliable"]
    one, readable = (
        x["per_model"][b.MODELS[0]]
        for x in (res["instruction"], res["instruction"]["readable_only"])
    )
    assert (one["questions"] - readable["questions"], one["unreadable"]) == (5, {"en": 5, "id": 5})


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("(A)", True),
        (" B: Hot stones.", True),
        ("**B**", True),
        ("B: Gas", False),
        ("B, no: C", False),
        ("b", False),
    ],
)
def test_plain(reply, expected):
    assert b.plain(reply, CHOICES) is expected


SAVED = json.loads((ROOT / b.OUT / "scores.json").read_text(encoding="utf-8"))
SUMMARY = json.loads((ROOT / "docs/results/belebele.json").read_text(encoding="utf-8"))


def test_the_published_primary_result_is_rebuilt_from_the_scores():
    got = b.family(SAVED["scores"][b.PRIMARY], SAVED["passage"])
    assert got == {k: SUMMARY[b.PRIMARY][k] for k in got}


def test_the_rest_of_the_summary_is_rebuilt_too(monkeypatch):
    """All of it but the intervals (slow; the primary ones are rebuilt above)."""
    monkeypatch.setattr(b, "bootstrap_ci", lambda *a, **k: (0.0, 1.0))
    monkeypatch.chdir(ROOT)

    def without_intervals(x):
        if isinstance(x, dict):
            return {k: without_intervals(v) for k, v in x.items() if k != "ci95"}
        return x

    assert without_intervals(b.summarise()) == without_intervals(SUMMARY)


def test_the_committed_scores_are_the_replies_read_by_the_rule(monkeypatch):
    """The key isn't committed, so: right or wrong follows from the letter in both languages, the
    letters follow from the replies wherever the rule needs no choices' text."""
    monkeypatch.chdir(ROOT)
    assert (len(SAVED["passage"]), len(set(SAVED["passage"].values()))) == (877, 476)
    gold: dict[str, set[str]] = {}
    marks, needs_the_choices = [], 0
    for frame in b.FRAMES:
        replies = mt.load_answers(b.MODELS, b.OUT / frame)
        for m, rows in SAVED["scores"][frame].items():
            assert len(replies[m]) == 2 * len(rows) == 1754
            for q, row in rows.items():
                for lg, (letter, right) in row.items():
                    marks.append((q, letter, right))
                    if right:
                        gold.setdefault(q, set()).add(letter)
                    read = b.read_letter(replies[m][f"{lg}-{q}"])
                    needs_the_choices += read != letter
    assert needs_the_choices == 10  # of 17,540; without the choices the rule reads none
    assert all(len(x) == 1 for x in gold.values())
    assert all(right == (letter in gold.get(q, ())) for q, letter, right in marks)


def test_the_trap_gaps_shown_beside_are_the_published_ones():
    beside = b.traps_beside(ROOT / "docs/results")
    assert {m: r["gap_en_minus_id"] for m, r in beside.items()} == {
        "llama3.1:8b": 0.275,
        "aya-expanse:8b": 0.117,
        "mistral:7b": 0.158,
        "granite3.3:8b": 0.575,
        "phi4-mini:3.8b": 0.575,
    }
