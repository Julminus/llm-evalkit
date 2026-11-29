"""The audit measurement's files: what ``save`` writes, ``load`` gives back."""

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
