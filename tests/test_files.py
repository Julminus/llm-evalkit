import errno
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from evalkit import files


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    waits: list[float] = []
    monkeypatch.setattr(files.time, "sleep", waits.append)
    return waits


def flaky_replace(monkeypatch: pytest.MonkeyPatch, failures: int) -> list[int]:
    calls: list[int] = []
    real = files.os.replace

    def replace(src: Any, dst: Any) -> None:
        calls.append(1)
        if len(calls) <= failures:
            raise PermissionError(13, "The process cannot access the file")
        real(src, dst)

    monkeypatch.setattr(files.os, "replace", replace)
    return calls


def test_replace_file_retries_a_brief_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    src, dst = tmp_path / "a.tmp", tmp_path / "a"
    src.write_text("new", encoding="utf-8")
    calls = flaky_replace(monkeypatch, failures=2)
    files.replace_file(src, dst)
    assert dst.read_text(encoding="utf-8") == "new"
    assert len(calls) == 3
    assert no_sleep == [0.02, 0.04]


def test_replace_file_gives_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    src = tmp_path / "a.tmp"
    src.write_text("new", encoding="utf-8")
    flaky_replace(monkeypatch, failures=99)
    with pytest.raises(PermissionError):
        files.replace_file(src, tmp_path / "a")
    assert sum(no_sleep) == pytest.approx(0.3)  # bounded: this blocks the event loop


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file modes")
def test_atomic_write_uses_the_normal_file_mode(tmp_path: Path) -> None:
    # mkstemp creates 0600; run logs and manifests must stay readable to
    # other users (e.g. a host user reading a Docker bind mount).
    files.write_text_atomic(tmp_path / "manifest.json", "{}\n")
    plain = tmp_path / "plain.txt"
    plain.write_text("x", encoding="utf-8")
    mode = (tmp_path / "manifest.json").stat().st_mode & 0o777
    assert mode == plain.stat().st_mode & 0o777
    # The umask is read at write time, not once at import.
    old = os.umask(0o027)
    try:
        files.write_text_atomic(tmp_path / "strict.json", "{}\n")
    finally:
        os.umask(old)
    assert (tmp_path / "strict.json").stat().st_mode & 0o777 == 0o640


def test_temp_name_is_shorter_than_a_cache_entry_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # On Windows without long paths, a longer temp name than the target's
    # could fail where the target itself fits.
    seen: list[str] = []
    real = files.replace_file
    monkeypatch.setattr(files, "replace_file", lambda s, d: (seen.append(Path(s).name), real(s, d)))
    target = tmp_path / ("ab" * 32 + ".json")  # a cache entry name
    files.write_text_atomic(target, "{}")
    assert len(seen[0]) < len(target.name)


def test_an_existing_temp_name_is_not_deleted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # If the exclusive create fails, the file that is already there belongs
    # to someone else and must survive.
    monkeypatch.setattr(files.uuid, "uuid4", lambda: type("U", (), {"hex": "0" * 32})())
    other = tmp_path / ".tmp-000000000000"
    other.write_text("not mine", encoding="utf-8")
    with pytest.raises(FileExistsError):
        files.write_text_atomic(tmp_path / "x.json", "{}")
    assert other.read_text(encoding="utf-8") == "not mine"


def test_atomic_write_round_trip(tmp_path: Path) -> None:
    target = tmp_path / "x.json"
    files.write_text_atomic(target, "satu\ndua\n")
    files.write_text_atomic(target, "tiga\n")
    assert target.read_bytes() == b"tiga\n"
    assert [p.name for p in tmp_path.iterdir()] == ["x.json"]


def test_read_utf8_strips_a_bom(tmp_path: Path) -> None:
    path = tmp_path / "x.txt"
    path.write_bytes(b"\xef\xbb\xbfhalo")
    assert files.read_utf8(path) == "halo"


def test_atomic_write_fsyncs_the_data_before_the_rename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # S6r: without the fsync a power cut can leave the new name pointing at an
    # empty file (a manifest, a cache entry), since the rename can reach the disk first.
    events: list[str] = []
    real_fsync, real_replace = files.os.fsync, files.replace_file

    def fsync(fd: int) -> None:
        events.append(f"fsync:{os.fstat(fd).st_size}")  # the bytes are written, not buffered
        real_fsync(fd)

    monkeypatch.setattr(files.os, "fsync", fsync)
    monkeypatch.setattr(
        files, "replace_file", lambda s, d: (events.append("replace"), real_replace(s, d))
    )
    monkeypatch.setattr(files, "_fsync_dir", lambda d: events.append(f"dir:{Path(d).name}"))
    files.write_text_atomic(tmp_path / "x.json", "satu\n")
    assert events == ["fsync:5", "replace", f"dir:{tmp_path.name}"]


def test_a_failed_fsync_leaves_the_old_file_and_no_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "x.json"
    target.write_text("old", encoding="utf-8")

    def fsync(fd: int) -> None:
        raise OSError(5, "I/O error")

    monkeypatch.setattr(files.os, "fsync", fsync)
    with pytest.raises(OSError, match="I/O error"):
        files.write_text_atomic(target, "new")
    assert target.read_text(encoding="utf-8") == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["x.json"]


class FakeDirOs:
    """Stands in for the directory calls, so both platforms test the POSIX path."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, *, open_fails: bool, fsync_fails: bool):
        self.calls: list[str] = []
        self.open_fails, self.fsync_fails = open_fails, fsync_fails
        monkeypatch.setattr(files.os, "O_DIRECTORY", 0x10000, raising=False)
        monkeypatch.setattr(files.os, "open", self.open)
        monkeypatch.setattr(files.os, "fsync", self.fsync)
        monkeypatch.setattr(files.os, "close", lambda fd: self.calls.append(f"close:{fd}"))

    def open(self, path: Any, flags: int) -> int:
        self.calls.append(f"open:{flags & 0x10000 != 0}")
        if self.open_fails:
            raise PermissionError(13, "denied")
        return 7

    def fsync(self, fd: int) -> None:
        self.calls.append(f"fsync:{fd}")
        if self.fsync_fails:
            raise OSError(22, "Invalid argument")


@pytest.mark.parametrize(
    ("open_fails", "fsync_fails", "calls"),
    [
        (False, False, ["open:True", "fsync:7", "close:7"]),
        (False, True, ["open:True", "fsync:7", "close:7"]),  # refused: still closed, no error
        (True, False, ["open:True"]),
    ],
)
def test_the_directory_fsync_is_best_effort(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    open_fails: bool,
    fsync_fails: bool,
    calls: list[str],
) -> None:
    fake = FakeDirOs(monkeypatch, open_fails=open_fails, fsync_fails=fsync_fails)
    files._fsync_dir(tmp_path)
    assert fake.calls == calls


def test_no_directory_fsync_without_o_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Windows: os.open can't open a directory, so it isn't tried.
    monkeypatch.delattr(files.os, "O_DIRECTORY", raising=False)
    monkeypatch.setattr(files.os, "open", lambda *a: pytest.fail("os.open called"))
    files._fsync_dir(tmp_path)


@pytest.mark.parametrize("code", [errno.EINVAL, errno.ENOTSUP])
def test_a_mount_without_fsync_still_gets_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    def fsync(fd: int) -> None:
        raise OSError(code, "not supported")

    monkeypatch.setattr(files.os, "fsync", fsync)
    files.write_text_atomic(tmp_path / "x.json", "new")
    assert (tmp_path / "x.json").read_text(encoding="utf-8") == "new"
