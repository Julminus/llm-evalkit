"""The audit measurement's files: what ``save`` writes, ``load`` gives back."""

import copy
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_audit
finally:
    sys.path.remove(str(ROOT / "scripts"))


def sample() -> dict[str, object]:
    record = {
        "id": "a",
        "sample": 0,
        "rationale": "one" + chr(0x2028) + "two",
        "replies": ["raw"],
        "scores": {},
    }
    return {
        "meta": {"date": "2026-11-30"},
        "generated": {"m": {"records": []}},
        "consistency": {"m1": [record, {**record, "id": "b"}], "m2": [{**record, "id": "c"}]},
    }


def test_what_load_gives_back_is_what_save_got(tmp_path: Path) -> None:
    out = tmp_path / "audit.json"
    data = sample()
    measure_audit.save(data, out)
    assert measure_audit.repeats_path(out) == tmp_path / "audit-repeats.jsonl"
    loaded = measure_audit.load(out)
    without_replies = {
        m: [{**r, "replies": []} for r in rs]
        for m, rs in sample()["consistency"].items()  # type: ignore[attr-defined]
    }
    assert loaded == {**data, "consistency": without_replies}
    assert data == sample()  # save doesn't change what it was given


def test_the_repeats_file_is_written_before_the_main_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "audit.json"
    real = measure_audit.write_text_atomic

    def fail_on_the_main_file(path: Path, text: str) -> None:
        if path == out:
            raise OSError("disk full")
        real(path, text)

    monkeypatch.setattr(measure_audit, "write_text_atomic", fail_on_the_main_file)
    with pytest.raises(OSError, match="disk full"):
        measure_audit.save(sample(), out)
    repeats = measure_audit.repeats_path(out)
    assert len([json.loads(line) for line in repeats.read_text("utf-8").split("\n") if line]) == 3
    assert not out.exists()


def test_the_committed_files_hold_every_sample() -> None:
    data = measure_audit.load(ROOT / "docs" / "results" / "audit-s32.json")
    for records in data["consistency"].values():
        assert len(records) == 54 * 5
        assert {r["sample"] for r in records} == set(range(5))
        assert set(Counter(r["id"] for r in records).values()) == {5}


def test_compare_counts_what_changed_between_two_files() -> None:
    a = measure_audit.load(ROOT / "docs" / "results" / "audit-s32.json")
    b = copy.deepcopy(a)
    record = next(
        r
        for r in b["judged"]["llama3.1:8b"]["records"]
        if min(r["scores"].values()) > 3  # an unflagged one
    )
    record["scores"] = {**record["scores"], "helpfulness": 1}
    b["consistency"]["qwen2.5:7b"][0] |= {"error": "x", "scores": {}}  # unusable
    rows = {row["set"]: row for row in measure_audit.compare(a, b)}
    assert list(rows) == [
        "judged qwen2.5:7b",
        "judged llama3.1:8b",
        "known good",
        "known planted",
        "repeats qwen2.5:7b",
        "repeats llama3.1:8b",
    ]
    changed = rows["judged llama3.1:8b"]
    assert (changed["judgments"], changed["same_replies"], changed["same_scores"]) == (54, 54, 53)
    assert changed["flag_changed"] == [record["id"]]
    assert changed["flagged"][1] == changed["flagged"][0] + 1
    assert changed["unusable"] == [0, 0]
    assert rows["judged qwen2.5:7b"]["flag_changed"] == []
    repeats = rows["repeats qwen2.5:7b"]
    assert repeats["same_replies"] is None
    assert repeats["unusable"] == [0, 1]
    # left out of the comparison, not counted as a changed score or flag
    assert (repeats["compared"], repeats["same_scores"], repeats["same_flag"]) == (269,) * 3
    assert repeats["flag_changed"] == []


def test_compare_refuses_files_that_judged_different_cases() -> None:
    a = measure_audit.load(ROOT / "docs" / "results" / "audit-s32.json")
    b = copy.deepcopy(a)
    b["known"]["good"].pop()
    with pytest.raises(ValueError, match="known good"):
        measure_audit.compare(a, b)


@pytest.mark.parametrize(
    ("name", "digest"),
    [("audit-s6j", "e621671532f6eead"), ("audit-s6j-old-suite", measure_audit.S32_DIGEST)],
)
def test_the_rejudged_files_are_s32s_answers_judged_isolated(name: str, digest: str) -> None:
    results = ROOT / "docs" / "results"
    s32 = measure_audit.load(results / "audit-s32.json")
    data = measure_audit.load(results / f"{name}.json")
    assert data["generated"] == s32["generated"]
    assert data["known_answers"] == s32["known_answers"]
    assert data["meta"]["isolate"] is True
    assert data["meta"]["suite_digest"] == digest
    assert data["meta"]["answers_from"]["date"] == s32["meta"]["date"]
    # S32 recorded no digests: only the judge's weights digest is this run's to record
    assert data["meta"]["digests"].keys() == {measure_audit.JUDGE}
    assert "digests" not in s32["meta"]
    assert ("suite_rebuilt_by" in data["meta"]) is (name == "audit-s6j-old-suite")
    suite = measure_audit.load_suite(ROOT / measure_audit.SUITE)
    if name == "audit-s6j":
        assert measure_audit.suite_digest(suite) == digest  # today's suite
    else:
        assert measure_audit.suite_digest(measure_audit.s32_suite(suite)) == digest
    for model in measure_audit.MODELS:
        run = results / name / f"judged-{model.replace(':', '-')}"
        manifest = json.loads((run / "manifest.json").read_text("utf-8"))
        assert manifest["isolate"] is True
        assert manifest["concurrency"] == 1
        assert manifest["judge"]["host"] == "http://127.0.0.1:11435"  # the private server
        assert manifest["judge"]["server"]["version"] == data["meta"]["ollama_version"]
        assert manifest["suite"]["digest"] == digest
        lines = (run / "judgments.jsonl").read_text("utf-8").splitlines()
        assert [json.loads(line) for line in lines] == data["judged"][model]["records"]


@pytest.mark.parametrize("old_suite", [False, True])
def test_rejudge_meta_keeps_only_the_judges_digest(old_suite: bool) -> None:
    suite = measure_audit.load_suite(ROOT / measure_audit.SUITE)
    if old_suite:
        suite = measure_audit.s32_suite(suite)
    s32 = measure_audit.load(ROOT / "docs" / "results" / "audit-s32.json")
    run = {
        "suite": measure_audit.SUITE.as_posix(),
        "digests": {"qwen2.5:7b": "a", "llama3.1:8b": "b", measure_audit.JUDGE: "c"},
    }
    meta = measure_audit.rejudge_meta(run, suite, s32["meta"], old_suite=old_suite)
    assert meta["digests"] == {measure_audit.JUDGE: "c"}
    assert meta["isolate"] is True
    assert meta["answers_from"] == {k: s32["meta"][k] for k in ("date", "ollama_version")}
    if old_suite:
        assert meta["suite_digest"] == measure_audit.S32_DIGEST
        assert meta["suite_rebuilt_by"] == measure_audit.SUITE_REBUILT
    else:
        assert meta["suite_digest"] == measure_audit.suite_digest(suite)
        assert "suite_rebuilt_by" not in meta
