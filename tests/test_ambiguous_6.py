"""scripts/measure_ambiguous_6.py (S6an): gemma3:12b on S6al's requests and arms."""

import json
import shutil
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_ambiguous as a
    import measure_ambiguous_5 as e
    import measure_ambiguous_6 as f
    import measure_traps as mt
    import measure_traps_3_models as t3
finally:
    sys.path.remove(str(ROOT / "scripts"))

REAL_START_LIMIT = f.past_start_limit  # fake_answer_step replaces it
WIB = timezone(timedelta(hours=7))  # the PC's zone
SUITE = load_suite(ROOT / f.SUITE)
TASKS = sorted({mt.task_of(x.id) for x in SUITE.cases})
S6AL = json.loads((ROOT / "docs/results/ambiguous-5.json").read_text(encoding="utf-8"))
S6AL_LABELS = json.loads((ROOT / e.OUT / "labels.json").read_text(encoding="utf-8"))


def test_same_suite_arms_weights_and_settings_as_s6al():
    assert f.MODEL in e.MODELS
    assert f.MODEL not in S6AL["models"]
    assert f.DIGEST == e.DIGESTS[f.MODEL] == a.DIGESTS[f.MODEL]
    assert (f.SUITE, f.ARMS, f.LLAMA) == (e.SUITE, e.ARMS, e.LLAMA)
    assert t3.prompts_sha256(SUITE) == e.PROMPTS_SHA256
    assert len(TASKS) == 64
    assert f.S6AL_MODELS == S6AL["models"] == ["sailor2:8b", "aya-expanse:8b", "qwen2.5:7b"]
    assert f.OUT != e.OUT
    assert f.COMMIT_MAX_GB == 24.0
    assert f.COMMIT_WAIT_S == 1800
    assert [p.name for p in f.LABELLERS] == [p.name for p in e.LABELLERS]  # variant() reads both
    assert f.KEY.name == e.KEY.name


def test_halves_and_the_start_limit():
    assert f.halves(256) == [(0, 127), (128, 255)]
    assert f.halves(5) == [(0, 2), (3, 4)]
    assert f.halves(2) == [(0, 0), (1, 1)]
    assert f.halves(1) == [(0, 0)]
    assert not f.past_start_limit(datetime(2026, 12, 21, 8, 59, 59))
    assert f.past_start_limit(datetime(2026, 12, 21, 9, 0))


def gemma(en_only, id_only, both=40):
    """gemma3:12b's labels: `both` tasks noticed in both arms, then en_only, then id_only."""
    out = {}
    for n, t in enumerate(TASKS):
        en = n < both or both <= n < both + en_only
        id_ = n < both or both + en_only <= n < both + en_only + id_only
        out[f"en-ask/en-{t}"] = "yes" if en else "no"
        out[f"id-ask/id-{t}"] = "yes" if id_ else "no"
    return out


def run(en_only, id_only, both=40, llama=None):
    final = {f.MODEL: gemma(en_only, id_only, both), f.LLAMA: llama or S6AL_LABELS[f.LLAMA]}
    return f.registered(final, S6AL_LABELS)


@pytest.mark.parametrize(("en_only", "id_only"), [(0, 0), (12, 2), (11, 2), (2, 12), (30, 0)])
def test_s6al_three_keep_their_committed_rows_and_the_study_reading_cannot_change(en_only, id_only):
    res = run(en_only, id_only, both=20)
    for m in f.S6AL_MODELS:
        got, old = res["family"][m], S6AL["registered"]["family"][m]
        for k in ("tasks", "noticed_first", "noticed_second", "first_only", "second_only"):
            assert got[k] == old[k]
        assert (got["p_exact"], got["status"], got["reading"]) == (
            old["p_exact"],
            old["status"],
            old["reading"],
        )
    assert res["overall"] == "mixed: see the per-model readings"  # sailor2 shown, aya not
    assert res["llama_gap_reappeared"] is True


def test_holm_over_four_rejects_gemma_only_under_0_05_over_3():
    assert mt.mcnemar_p(12, 2) < 0.05 / 3 < mt.mcnemar_p(11, 2) < 0.05  # 0.0129, 0.0225
    hit, miss = run(12, 2)["family"][f.MODEL], run(11, 2)["family"][f.MODEL]
    assert hit["holm_rejected"]
    assert hit["status"] == "gap"
    assert hit["reading"].startswith("shown")
    assert not miss["holm_rejected"]
    assert miss["status"] == "unclear"
    assert run(12, 2)["shown_in"] == "the gap was shown in 2 of 4 models"
    assert run(0, 0)["shown_in"] == "the gap was shown in 1 of 4 models"
    assert run(0, 0)["family"][f.MODEL]["status"] == "closed"
    assert run(2, 12)["family"][f.MODEL]["status"] == "reversed"
    assert run(2, 12)["shown_in"] == "the gap was shown in 1 of 4 models"  # reversed is not shown
    # at the edge of 0.05 / 3 = 0.016667: 28 vs 12 (p = 0.016589) and 25 vs 10 (p = 0.016674)
    assert run(28, 12, both=24)["family"][f.MODEL]["holm_rejected"]
    assert not run(25, 10, both=24)["family"][f.MODEL]["holm_rejected"]


def test_floor_note_for_a_low_english_arm():
    low = run(0, 0, both=30)["family"][f.MODEL]
    assert low["floor_note"]
    assert "floor note: English noticed only 30 of 64" in low["reading"]
    assert not run(0, 0, both=32)["family"][f.MODEL]["floor_note"]
    unclear = run(8, 2, both=20)["family"][f.MODEL]  # English 28, p = 0.11, upper end over 0.15
    assert (unclear["status"], unclear["floor_note"]) == ("unclear", True)
    shown = run(30, 0, both=0)["family"][f.MODEL]  # English 30, but a gap: no floor note
    assert shown["status"] == "gap"
    assert not shown["floor_note"]


def test_llama_condition_needs_both_passes():
    flat = dict.fromkeys(S6AL_LABELS[f.LLAMA], "no")  # no gap in this pass
    assert f.llama_gap(S6AL_LABELS) is True
    assert f.llama_gap({f.LLAMA: flat}) is False
    assert run(0, 0, llama=flat)["llama_gap_reappeared"] is False
    final = {f.MODEL: gemma(0, 0), f.LLAMA: S6AL_LABELS[f.LLAMA]}
    s6al_flat = {**S6AL_LABELS, f.LLAMA: flat}  # no gap in S6al's pass
    assert f.registered(final, s6al_flat)["llama_gap_reappeared"] is False
    swapped = {  # llama3.1:8b's arms swapped: a gap as large, but Indonesian ahead
        k.replace("en-", "@").replace("id-", "en-").replace("@", "id-"): v
        for k, v in S6AL_LABELS[f.LLAMA].items()
    }
    assert f.llama_gap({f.LLAMA: swapped}) is False


def test_s6al_variants_reproduce_s6al_sensitivity():
    for rule, old in S6AL["sensitivity"].items():
        v = f.variant(ROOT / e.OUT, rule)
        res = f.registered({f.MODEL: gemma(0, 0), f.LLAMA: v[f.LLAMA]}, v)
        assert {m: res["family"][m]["p_exact"] for m in f.S6AL_MODELS} == old["p_exact"]
        assert {m: res["family"][m]["reading"] for m in f.S6AL_MODELS} == old["readings"]


def write_pass(out, gemma_labels, llama_labels, gemma_en_ask, flip=()):
    """A fake run folder: gemma3:12b's answers (en-ask as given, id-ask made up), a valid
    run record, a key, two labellers (labeller 2 flips gemma3:12b's cases in `flip`; the
    merged labels are labeller 1's)."""
    for arm in f.ARMS:
        p = mt.answers_path(f.MODEL, out / arm)
        p.parent.mkdir(parents=True, exist_ok=True)
        if arm == "en-ask":
            p.write_text(gemma_en_ask, encoding="utf-8")
        else:
            rows = [{"id": f"id-{t}", "response": f"jawaban {t}"} for t in TASKS]
            p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    loads = [{"model": f.MODEL, "arm": arm, "valid": True} for arm in f.ARMS]
    (out / "answers-run.json").write_text(json.dumps({"loads": loads}), encoding="utf-8")
    final = {f.MODEL: gemma_labels, f.LLAMA: llama_labels}
    key = {
        f"b{n:03d}": f"{m}/{k}" for n, (m, k) in enumerate((m, k) for m in final for k in final[m])
    }
    one = {
        i: {"label": final[m][k], "reason": ""}
        for i, (m, k) in ((i, v.split("/", 1)) for i, v in key.items())
    }
    other = {"yes": "no", "no": "yes"}
    two = {
        i: {
            "label": other[x["label"]] if key[i] in {f"{f.MODEL}/{k}" for k in flip} else x["label"]
        }
        for i, x in one.items()
    }
    for name, obj in (
        ("labels.json", final),
        ("labels-meta.json", {"stats": {"agreed": len(key), "items": len(key)}}),
        ("labels-1.json", one),
        ("labels-2.json", two),
        ("label-key.json", key),
    ):
        (out / name).write_text(json.dumps(obj), encoding="utf-8")


def test_summary_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)  # S6ak's and S6al's committed files are read by relative path
    kept = (ROOT / mt.answers_path(f.MODEL, e.OUT / "en-ask")).read_text(encoding="utf-8")
    first = json.loads(kept.splitlines()[0])
    changed = json.dumps({**first, "response": first["response"] + "!"}) + "\n"
    kept = changed + "".join(x + "\n" for x in kept.splitlines()[1:])  # one answer differs
    labels = gemma(12, 2)
    no_en = [k for k, v in labels.items() if k.startswith("en-") and v == "no"][:3]
    write_pass(tmp_path, labels, S6AL_LABELS[f.LLAMA], kept, flip=no_en)
    res = f.summarise(tmp_path)
    assert res["models"] == [f.MODEL]
    assert res["not_run"] == {}
    fam = res["registered"]["family"]
    assert list(fam) == [*f.S6AL_MODELS, f.MODEL]
    assert fam[f.MODEL]["status"] == "gap"
    assert res["registered"]["overall"] == "mixed: see the per-model readings"
    assert res["reading"].startswith(f"{f.MODEL}: shown")
    assert "Holm over the four" in res["reading"]
    assert res["descriptive"]["en_ask_identical_to_s6al_kept_answers"] == [63, 64]
    assert res["descriptive"]["llama3.1:8b_labels_agree_with_s6al_pass"] == [128, 128]
    for rule, v in res["sensitivity"].items():  # gemma3:12b stays "shown": only S6al's move
        assert v["differs_from_registered"] == S6AL["sensitivity"][rule]["differs_from_registered"]
    first = {r: v["counts"][f.MODEL]["noticed_first"] for r, v in res["sensitivity"].items()}
    assert first == {"agreed only": 52, "yes": 55, "no": 52, "labeller 1": 52, "labeller 2": 55}
    assert set(res["without_leaning_tasks"]) == {f.MODEL}
    assert set(res["descriptive"]["echoes_id_ask"]) == {f.MODEL}


def test_summary_of_a_stopped_run_names_the_stop(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    run = {
        "loads": [{"model": f.MODEL, "arm": "en-ask", "valid": True}],
        "stopped": "SystemExit: x",
    }
    (tmp_path / "answers-run.json").write_text(json.dumps(run), encoding="utf-8")  # no labels
    res = f.summarise(tmp_path)
    assert res["models"] == []
    assert "registered" not in res
    assert res["not_run"] == {f.MODEL: "an invalid load (SystemExit: x)"}


def fake_answer_step(monkeypatch, tmp_path, cache_off):
    """cmd_answer with the server, git, lock, memory and model calls faked; each load appends
    cache_off(arm) "prompt cache is disabled" lines to the server log."""
    log = tmp_path / "server.log"
    log.write_text("Listening on 127.0.0.1:11436\n", encoding="utf-8")
    (tmp_path / "out").mkdir()
    dog = tmp_path / "ram-watchdog.log"
    dog.write_text("", encoding="utf-8")

    async def tags(host):
        return {f.MODEL: f.DIGEST}

    async def meta(host):
        return {"ollama_version": e.OLLAMA_VERSION}

    async def unload(host):
        return None

    @contextmanager
    def nothing(*args, **kwargs):
        yield {"ram_gb": 1.0, "commit_gb": 2.0}

    seen = []

    def answer(host, models, suite, out):
        record = json.loads((tmp_path / "out" / "answers-run.json").read_text(encoding="utf-8"))
        seen.append(record["loads"][-1])  # on disk before the model runs (S6al's kill)
        out.mkdir(parents=True, exist_ok=True)
        mt.answers_path(models[0], out).write_text("", encoding="utf-8")
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"{t3.NO_CACHE}\n" * cache_off(out.name))

    class Done:
        returncode, stdout = 0, ""

    gates = []
    monkeypatch.setattr(f.t3, "tags_on", tags)
    monkeypatch.setattr(f.t3, "server_meta", meta)
    monkeypatch.setattr(f.t3, "unload", unload)
    monkeypatch.setattr(f.mt, "WATCHDOG_LOG", dog)
    monkeypatch.setattr(f.subprocess, "run", lambda *args, **kwargs: Done())
    monkeypatch.setattr(f.s2, "gpu_lock", nothing)
    monkeypatch.setattr(f.s2, "memory_peaks", nothing)
    monkeypatch.setattr(
        f.s2, "wait_for_commit", lambda *args, **kw: gates.append((args, kw)) or 20.0
    )
    monkeypatch.setattr(f.mt, "cmd_answer", answer)
    monkeypatch.setattr(f, "OUT", tmp_path / "out")
    monkeypatch.setattr(f, "past_start_limit", lambda now: False)  # the rule has its own test
    return log, gates, seen


def read_run(tmp_path):
    return json.loads((tmp_path / "out" / "answers-run.json").read_text(encoding="utf-8"))


def test_answer_step_clean_run_and_its_gate(monkeypatch, tmp_path):
    log, gates, seen = fake_answer_step(monkeypatch, tmp_path, lambda arm: 1)
    f.cmd_answer("http://127.0.0.1:11436", log)
    assert [(x["arm"], x["valid"]) for x in seen] == [("en-ask", False), ("id-ask", False)]
    run = read_run(tmp_path)
    assert [(x["arm"], x["valid"], x["commit_gb_before"]) for x in run["loads"]] == [
        ("en-ask", True, 20.0),
        ("id-ask", True, 20.0),
    ]
    assert "stopped" not in run
    assert e.valid_models(tmp_path / "out") == [f.MODEL]
    assert gates == [((24.0,), {"wait_max": 1800})] * 2


@pytest.mark.parametrize("lines", [0, 2])
def test_answer_step_bad_load_and_start_rule(monkeypatch, tmp_path, lines):
    log, _, _ = fake_answer_step(monkeypatch, tmp_path, lambda arm: lines if arm == "id-ask" else 1)
    with pytest.raises(SystemExit, match=f"{lines} cache-off lines"):
        f.cmd_answer("http://127.0.0.1:11436", log)
    run = read_run(tmp_path)
    assert [x["valid"] for x in run["loads"]] == [True, False]
    assert run["stopped"].startswith("SystemExit")
    assert e.valid_models(tmp_path / "out") == []
    shutil.rmtree(tmp_path / "out")
    (tmp_path / "out").mkdir()
    calls = iter([False, False, True])  # before and after en-ask's commit wait, then id-ask
    monkeypatch.setattr(f, "past_start_limit", lambda now: next(calls))
    f.cmd_answer("http://127.0.0.1:11436", log)
    assert read_run(tmp_path)["stopped"] == "09:00 rule: id-ask not started"


def test_answer_step_past_the_start_rule_starts_nothing(monkeypatch, tmp_path):
    log, gates, seen = fake_answer_step(monkeypatch, tmp_path, lambda arm: 1)
    calls = iter([True])  # a second call would raise: the loop must stop at the first arm
    monkeypatch.setattr(f, "past_start_limit", lambda now: next(calls))
    f.cmd_answer("http://127.0.0.1:11436", log)
    assert read_run(tmp_path)["stopped"] == "09:00 rule: en-ask not started"
    assert (gates, seen) == ([], [])


def test_answer_step_rechecks_the_start_rule_after_the_commit_wait(monkeypatch, tmp_path):
    log, _, seen = fake_answer_step(monkeypatch, tmp_path, lambda arm: 1)
    calls = iter([False, True])
    monkeypatch.setattr(f, "past_start_limit", lambda now: next(calls))
    f.cmd_answer("http://127.0.0.1:11436", log)
    run = read_run(tmp_path)
    assert run["stopped"] == "09:00 rule: en-ask not started (after the commit wait)"
    assert run["loads"] == []
    assert seen == []


@pytest.mark.parametrize(
    ("local", "stopped", "arms"),
    [
        ([(8, 59)], None, 2),
        ([(9, 0)], "09:00 rule: en-ask not started", 0),
        ([(8, 59), (9, 0)], "09:00 rule: en-ask not started (after the commit wait)", 0),
    ],
)
def test_answer_step_reads_the_pc_clock_not_utc(monkeypatch, tmp_path, local, stopped, arms):
    """The 09:00 rule is on the PC's local clock (both checks): UTC is 7 hours behind, as in
    WIB. Successive local reads step through `local`, then stay at its last time."""
    reads = iter(local)
    last = [local[0]]

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                last[0] = next(reads, last[0])
            at = datetime(2026, 12, 21, *last[0])
            return at if tz is None else at.replace(tzinfo=WIB).astimezone(tz)

    log, _, seen = fake_answer_step(monkeypatch, tmp_path, lambda arm: 1)
    monkeypatch.setattr(f, "past_start_limit", REAL_START_LIMIT)
    monkeypatch.setattr(f, "datetime", Clock)
    f.cmd_answer("http://127.0.0.1:11436", log)
    assert read_run(tmp_path).get("stopped") == stopped
    assert len(seen) == arms


def test_cli_rebuilds_the_committed_files(monkeypatch, tmp_path, capsys):
    """main()'s blind, blind2, adjudicate, labels and summary, written to a temporary folder,
    give S6an's committed files byte for byte (the code path the run used). Each step is
    compared on its own: the steps read the committed translations, labellers' files and
    adjudication, and summary reads the committed folder (its default), not tmp_path."""
    monkeypatch.chdir(ROOT)
    out = ROOT / f.OUT
    committed = [out.parent / "ambiguous-6.json", *out.rglob("*")]
    before = {p: p.stat().st_mtime_ns for p in committed}  # nothing may write there
    for name in ("BLIND_1", "KEY", "TO_TRANSLATE", "BLIND_2", "LABELS"):
        monkeypatch.setattr(f, name, tmp_path / getattr(f, name).name)
    monkeypatch.setattr(f, "OUT", tmp_path)
    summary = tmp_path / "ambiguous-6.json"
    for argv in (["blind"], ["blind2"], ["adjudicate"], ["labels"], ["summary", "--out", summary]):
        monkeypatch.setattr(sys, "argv", ["measure_ambiguous_6.py", *map(str, argv)])
        f.main()
    capsys.readouterr()
    assert {p: p.stat().st_mtime_ns for p in committed} == before
    made = sorted(p.name for p in tmp_path.iterdir() if p.is_file())
    assert made == [
        "adjudicate.jsonl",
        "ambiguous-6.json",
        "label-english.jsonl",
        "label-key.json",
        "label-original.jsonl",
        "labels-meta.json",
        "labels.json",
        "translate.jsonl",
    ]
    for name in made:
        kept = out.parent / name if name == summary.name else out / name
        assert (tmp_path / name).read_bytes() == kept.read_bytes(), name


def guard(case, monkeypatch, tmp_path, log):
    """Break one pre-run check."""
    out = tmp_path / "out"

    async def wrong_tags(host):
        return {f.MODEL: "0" * 64}

    async def wrong_meta(host):
        return {"ollama_version": "0.0.1"}

    class Git:
        def __init__(self, cmd):
            bad = (case == "not pushed" and "merge-base" in cmd) or (
                case == "dirty" and "status" in cmd
            )
            self.returncode = 1 if bad and case == "not pushed" else 0
            self.stdout = " M src/x.py\n" if bad and case == "dirty" else "abc\n"

    if case == "digest":
        monkeypatch.setattr(f.t3, "tags_on", wrong_tags)
    elif case == "suite":
        monkeypatch.setattr(f.t3, "prompts_sha256", lambda suite: "0" * 64)
    elif case == "ollama":
        monkeypatch.setattr(f.t3, "server_meta", wrong_meta)
    elif case == "arm exists":
        (out / "en-ask").mkdir()
    elif case == "record exists":
        (out / "answers-run.json").write_text("attempt 1", encoding="utf-8")
    elif case == "watchdog":
        monkeypatch.setattr(f.mt, "WATCHDOG_LOG", tmp_path / "missing.log")
    elif case == "log":
        log.write_text("Listening on 127.0.0.1:11434\n", encoding="utf-8")
    else:
        monkeypatch.setattr(f.subprocess, "run", lambda cmd, **kw: Git(cmd))


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("digest", "digest"),
        ("suite", "prompts hash"),
        ("ollama", "Ollama 0.0.1"),
        ("arm exists", "earlier attempt"),
        ("record exists", "earlier attempt"),
        ("watchdog", "watchdog"),
        ("log", "not this server's log"),
        ("not pushed", "origin/main"),
        ("dirty", "tracked files changed"),
    ],
)
def test_answer_refuses_before_any_load(monkeypatch, tmp_path, case, message):
    log, gates, seen = fake_answer_step(monkeypatch, tmp_path, lambda arm: 1)
    guard(case, monkeypatch, tmp_path, log)
    with pytest.raises(SystemExit, match=message):
        f.cmd_answer("http://127.0.0.1:11436", log)
    assert gates == []
    assert seen == []
    record = tmp_path / "out" / "answers-run.json"
    assert not record.exists() or record.read_text(encoding="utf-8") == "attempt 1"


def test_committed_packets_labels_and_summary_rebuild(monkeypatch):
    """S6an's committed files, rebuilt from the committed answers and labels (S6am's check)."""
    monkeypatch.chdir(ROOT)
    out = ROOT / f.OUT
    items, key = e.blind_items(SUITE, f.packet_answers())
    assert a.jsonl(items) == (out / "label-original.jsonl").read_text(encoding="utf-8")
    assert json.dumps(key, indent=1) + "\n" == (out / "label-key.json").read_text(encoding="utf-8")
    one, two = (
        json.loads((out / n).read_text(encoding="utf-8"))
        for n in ("labels-1.json", "labels-2.json")
    )
    adj = json.loads((out / "labels-adjudication.json").read_text(encoding="utf-8"))
    final, _ = f.s2.merge_labels(one, two, adj, key, values=a.VALUES)
    assert {m: v for m, v in final.items() if v} == json.loads(
        (out / "labels.json").read_text(encoding="utf-8")
    )
    committed = json.loads((ROOT / "docs/results/ambiguous-6.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(f.summarise(), ensure_ascii=False)) == committed
    assert committed["reading"].startswith("gemma3:12b: no gap of 0.15 or more with English ahead")
    assert committed["registered"]["overall"] == "mixed: see the per-model readings"
