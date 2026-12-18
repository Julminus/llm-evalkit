"""scripts/traps_id_check.py and make_traps_id_check.py (S6ag): the strict sheet reader, the
published scores reproduced before any filtering, the registered readings, and a page that
carries the suite but nothing about any model. Every sheet here is synthetic."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import make_traps_id_check as page
    import measure_traps as mt
    import measure_traps_3_models as m3m
    import traps_id_check as s
finally:
    sys.path.remove(str(ROOT / "scripts"))

SUITE = load_suite(ROOT / s.SUITE)
TASKS = s.task_ids(SUITE)
PLANTED = s.controls(SUITE)
REAL = [t for t in TASKS if t not in PLANTED]


@pytest.fixture(autouse=True)
def _repo_cwd(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)  # the answers' paths are relative to the repo, as in the scripts


def write(
    path: Path, rows: list[list[str]], header: list[str] = s.HEADER, bom: bool = True
) -> Path:
    with path.open("w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        csv.writer(f, lineterminator="\r\n").writerows([header, *rows])
    return path


def rows(verdicts: dict[str, str] | None = None, default: str = "ok") -> list[list[str]]:
    v = dict.fromkeys(PLANTED, "differs") | (verdicts or {})  # the controls caught
    return [[t, v.get(t, default), "", s.SUITE_SHA256] for t in TASKS]


def test_registered_suite_and_models() -> None:
    assert s.SUITE == m3m.SUITE
    assert m3m.prompts_sha256(SUITE) == s.SUITE_SHA256
    assert len(TASKS) == len(set(TASKS)) == 120
    assert s.MODELS == ["llama3.1:8b", *m3m.MODELS] == list(s.PUBLISHED)
    assert s.HEADER == ["task_id", "verdict", "note", "suite_sha256"]


def test_published_scores_reproduced() -> None:
    correct = s.scores(SUITE)  # raises unless all five match S6x's and S6af's counts
    assert sorted(correct) == sorted(s.MODELS)
    assert all(len(c) == 120 for c in correct.values())
    published = json.loads((ROOT / "docs/results/traps-3-models.json").read_text("utf-8"))
    for m, row in published["lenient"]["per_model"].items():
        want = tuple(row[k] for k in ("en_right", "id_right", "en_only", "id_only"))
        assert s.PUBLISHED[m] == want
    bare = json.loads((ROOT / "docs/results/traps-3.json").read_text("utf-8"))["lenient"][
        "gap_bare"
    ]
    assert s.PUBLISHED["llama3.1:8b"] == (
        bare["en_right"],
        bare["id_right"],
        bare["en_only"],
        bare["id_only"],
    )
    t = TASKS[0]
    correct["mistral:7b"][t]["id"] = not correct["mistral:7b"][t]["id"]
    with pytest.raises(SystemExit, match="mistral:7b"):
        s.check_published(correct)
    assert set(s.ANSWERS_SHA256) == set(s.MODELS)
    assert s.answers_sha256({"a": "1"}) != s.answers_sha256({"a": "2"})


def test_controls() -> None:
    assert (
        PLANTED
        == s.PLANTED
        == [  # what seed 11 draws, pinned in the script
            "trap-avg-misread-entry",
            "trap-geo-garden-path",
            "trap-geo-ladder-slide",
            "trap-pct-profit-squeeze",
            "trap-pigeon-draw-blue",
            "trap-rows-chairs-total",
            "trap-units-coin-bag",
            "trap-units-jar-weight",
        ]
    )
    assert len(set(PLANTED)) == s.CONTROLS == 8
    assert set(PLANTED) <= set(TASKS)
    assert s.plant("ada 6 kelereng dan 9 bola") == "ada 12 kelereng dan 9 bola"
    assert s.plant("Rp 100.000.000") == "Rp 200.000.000"
    assert s.plant("Rp 500.000 dan 3") == "Rp 1.000.000 dan 3"
    assert s.plant("beratnya 900 gram") == "beratnya 1.800 gram"
    assert s.plant("pukul 06.30") == "pukul 12.30"
    assert s.plant("pukul 0.30") == "pukul 1.30"
    with pytest.raises(ValueError, match="no number"):
        s.plant("tanpa angka")


def test_valid_sheet_read(tmp_path: Path) -> None:
    r = rows({TASKS[0]: "differs", TASKS[1]: "awkward"})
    r[0][2] = 'kata "lain", dan\nbaris baru'
    sheet = s.read_sheet(write(tmp_path / "a.csv", r), SUITE)
    assert len(sheet) == 120
    assert sheet[TASKS[0]] == {"verdict": "differs", "note": 'kata "lain", dan\nbaris baru'}
    assert sheet[TASKS[1]]["verdict"] == "awkward"
    assert len(s.read_sheet(write(tmp_path / "b.csv", rows(), bom=False), SUITE)) == 120


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda r: r[:-1], "1 task(s) missing"),
        (lambda r: [*r, r[5]], "appears again"),
        (lambda r: [["trap-nope", "ok", "", s.SUITE_SHA256], *r[1:]], "not a task of this suite"),
        (lambda r: [[r[0][0], "", "", s.SUITE_SHA256], *r[1:]], "verdict ''"),
        (lambda r: [[r[0][0], "OK", "", s.SUITE_SHA256], *r[1:]], "verdict 'OK'"),
        (lambda r: [[r[0][0], "ok ", "", s.SUITE_SHA256], *r[1:]], "verdict 'ok '"),
        (lambda r: [[r[0][0], "ok", "", "0" * 64], *r[1:]], "not this suite's"),
        (lambda r: [[r[0][0], "ok", ""], *r[1:]], "3 fields, not 4"),
        (lambda r: [[*r[0], "extra"], *r[1:]], "5 fields, not 4"),
        (lambda r: [], "120 task(s) missing"),
    ],
)
def test_sheet_refused(tmp_path: Path, change, message: str) -> None:
    with pytest.raises(s.SheetError, match=message.replace("(", r"\(").replace(")", r"\)")):
        s.read_sheet(write(tmp_path / "x.csv", change(rows())), SUITE)


def test_sheet_refused_whole_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(s.SheetError, match="first line"):
        s.read_sheet(
            write(tmp_path / "h.csv", rows(), header=["task", "verdict", "note", "sha"]), SUITE
        )
    (tmp_path / "e.csv").write_bytes(b"")
    with pytest.raises(s.SheetError, match="first line"):
        s.read_sheet(tmp_path / "e.csv", SUITE)
    (tmp_path / "bin.csv").write_bytes(b"task_id,verdict,note,suite_sha256\r\n\xff\xfe,ok\r\n")
    with pytest.raises(s.SheetError, match="UTF-8"):
        s.read_sheet(tmp_path / "bin.csv", SUITE)
    (tmp_path / "q.csv").write_text('task_id,verdict,note,suite_sha256\r\n"a"b,ok,,x\r\n', "utf-8")
    with pytest.raises(s.SheetError, match="readable"):
        s.read_sheet(tmp_path / "q.csv", SUITE)
    monkeypatch.setattr(s, "SUITE_SHA256", "f" * 64)  # the suite on disk is another version
    with pytest.raises(s.SheetError, match="suite on disk"):
        s.read_sheet(write(tmp_path / "ok.csv", rows()), SUITE)


# ------------------------------------------------------------- the registered tests, made-up data

GAP = [(True, False)] * 20 + [(True, True)] * 40  # 20 vs 0 of 60: rejected at 0.05 / 5
FLAT = [(True, True)] * 60
REV = [(False, True)] * 20 + [(True, True)] * 40


def five(*patterns: list[tuple[bool, bool]]) -> mt.Correct:
    return {
        m: {f"t{i}": {"en": e, "id": d} for i, (e, d) in enumerate(p)}
        for m, p in zip(s.MODELS, patterns, strict=True)
    }


ALL = {f"t{i}" for i in range(60)}


@pytest.mark.parametrize(
    ("patterns", "reading", "k"),
    [
        ((GAP, GAP, GAP, FLAT, FLAT), "gap persists: 3 of 5", 3),
        (
            (GAP, FLAT, FLAT, FLAT, GAP),
            "gap persists in 2 of 5 models only: llama3.1:8b, phi4-mini:3.8b",
            2,
        ),
        ((FLAT,) * 5, "not shown", 0),
        (
            (REV, FLAT, FLAT, FLAT, FLAT),
            "not shown: no model's gap survives Holm on these pairs (see the power); reversed in llama3.1:8b",
            0,
        ),
    ],
)
def test_gap_test_readings(patterns: tuple, reading: str, k: int) -> None:
    res = s.gap_test(five(*patterns), ALL)
    assert res["reading"].startswith(reading)
    assert len(res["models_with_gap"]) == k
    assert res["tasks"] == 60


def test_gap_test_minimum_and_holm() -> None:
    few = s.gap_test(five(*(GAP,) * 5), {f"t{i}" for i in range(s.N_MIN - 1)})
    assert few["reading"].startswith("too few pairs")
    assert "per_model" not in few
    assert s.gap_test(five(*(GAP,) * 5), {f"t{i}" for i in range(s.N_MIN)})["models_with_gap"]
    # 7 vs 0: p = 0.0156, under 0.05 alone but not at Holm's first step of five (0.01)
    seven = [(True, False)] * 7 + [(True, True)] * 53
    res = s.gap_test(five(seven, FLAT, FLAT, FLAT, FLAT), ALL)
    assert res["per_model"]["llama3.1:8b"]["p_mcnemar"] < mt.ALPHA
    assert res["per_model"]["llama3.1:8b"]["holm_rejected"] is False


def test_suite_effect() -> None:
    # every model loses t0-t19 in Indonesian and nothing else: those carry the whole gap
    c = five(*(GAP,) * 5)
    flagged, clean = {f"t{i}" for i in range(20)}, {f"t{i}" for i in range(20, 60)}
    more = s.suite_effect(c, flagged, clean)
    assert more["reading"].startswith("more")
    assert more["difference"] == 1.0
    assert s.suite_effect(c, clean, flagged)["reading"].startswith("less")
    half = {f"t{i}" for i in range(0, 60, 2)}  # every other task: the same mix in both groups
    assert s.suite_effect(c, half, ALL - half)["reading"].startswith("no difference")
    small = s.suite_effect(c, {f"t{i}" for i in range(s.MIN_GROUP - 1)}, clean)
    assert small["reading"].startswith("not computed")
    assert "p_permutation" not in small
    assert more["p_permutation"] < 0.001
    assert more["flagged_harder_in_english"] is False  # English all right in both groups
    # flagged pairs also wrong in English for every model: harder, flagged in the result
    hard = five(*([(False, False)] * 10 + [(True, False)] * 10 + [(True, True)] * 40,) * 5)
    harder = s.suite_effect(hard, {f"t{i}" for i in range(20)}, clean)
    assert harder["reading"].startswith("more")
    assert harder["flagged_harder_in_english"] is True


def test_permutation_p_extremes() -> None:
    assert s.welch_t([1.0, 1.0], [0.0, 0.0]) == float("inf")
    assert s.welch_t([0.0, 0.0], [0.0, 0.0]) == 0.0
    # same values in both groups: p = 1; one extreme split of 10 vs 10: p small
    assert s.permutation_p([0.0] * 10, [0.0] * 10) == 1.0
    assert s.permutation_p([1.0] * 10, [0.0] * 10) < 0.001


def test_overall_readings() -> None:
    def test(gap: list[str], rev: list[str] | None = None) -> dict:
        return {"per_model": {}, "models_with_gap": gap, "models_reversed": rev or []}

    persists, some, none = test(s.MODELS[:3]), test(["mistral:7b"]), test([])
    few = {"tasks": 10, "reading": "too few"}
    more = {"reading": "more: ...", "flagged_harder_in_english": False}
    harder = more | {"flagged_harder_in_english": True}
    flat = {"reading": "no difference shown"}
    none_computed = {"reading": "not computed: fewer than 10 pairs in a group"}
    assert s.overall(none, none, [none_computed, flat]) == (
        "unclear: no gap shown; the suite effect was not computed"
    )
    assert s.overall(persists, none, [flat, flat]) == (
        "gap persists on pairs a native speaker passed: 3 of 5"
    )
    assert s.overall(persists, none, [more, flat]).endswith("carry more of the gap")
    assert s.overall(some, none, [flat, flat]) == "gap persists in some models only: mistral:7b"
    assert s.overall(none, persists, [more, flat]) == (
        "consistent with the suite explaining it: no gap shown, and the flagged pairs carry "
        "more of it"
    )
    assert s.overall(none, none, [harder, flat]).endswith("so difficulty may explain it")
    assert s.overall(none, persists, [flat, more]).startswith("unclear:")
    assert s.overall(test([], ["aya-expanse:8b"]), none, [flat, flat]).endswith(
        "; reversed in aya-expanse:8b"
    )
    assert s.overall(few, persists, [flat, flat]).startswith(
        "gap persists on pairs a native speaker passed (ok + awkward"
    )
    assert s.overall(few, none, [flat, more]).startswith(
        "consistent with the suite explaining it (ok + awkward"
    )
    assert s.overall(few, few, [more, more]).startswith("the suite can't carry the claim")


def test_lock_then_analyse(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    copy, out = tmp_path / "copy" / "sheet.csv", tmp_path / "res.json"
    monkeypatch.setattr(s, "SHEET_COPY", copy)
    with pytest.raises(s.SheetError):  # a bad sheet is refused before anything is written
        s.cmd_lock(write(tmp_path / "bad.csv", rows()[:-1]))
    assert not copy.exists()
    marks = dict.fromkeys(REAL[:12], "differs") | dict.fromkeys(REAL[12:20], "awkward")
    sheet = write(tmp_path / "sheet.csv", rows(marks))
    s.cmd_lock(sheet)
    assert copy.read_bytes() == sheet.read_bytes()
    with pytest.raises(SystemExit, match="first complete sheet"):
        s.cmd_lock(sheet)
    monkeypatch.setattr(s, "locked_commit", lambda: "c0ffee")
    with pytest.raises(SystemExit, match="code changed"):  # no such commit to compare with
        s.cmd_analyse(out)
    monkeypatch.setattr(s, "code_unchanged", lambda since: None)
    s.cmd_analyse(out)
    res = json.loads(out.read_text("utf-8"))
    assert res["controls"]["caught"] == 8
    assert res["counts"] == {"ok": 92, "awkward": 8, "differs": 12}  # controls left out
    assert res["primary_ok"]["tasks"] == 92
    assert res["secondary_ok_awkward"]["tasks"] == 100
    assert set(res["primary_ok"]["per_model"]) == set(s.MODELS)
    assert res["suite_effect_differs_vs_ok"]["flagged"] == 12
    assert len(res["flagged"]) == 20
    assert not set(res["flagged"]) & set(PLANTED)
    assert res["sheet"]["commit"] == "c0ffee"
    assert res["all_120"]["granite3.3:8b"]["en_only"] == 70
    with pytest.raises(SystemExit, match="runs once"):
        s.cmd_analyse(out)


def test_missed_controls_make_the_check_invalid(tmp_path: Path) -> None:
    sheet = s.read_sheet(write(tmp_path / "x.csv", rows(dict.fromkeys(PLANTED[:2], "ok"))), SUITE)
    res = s.summarise(SUITE, sheet, s.scores(SUITE))
    assert res["controls"]["caught"] == 6
    assert res["reading"].startswith("invalid check: 6 of 8")
    assert "primary_ok" not in res
    assert sum(res["counts"].values()) == 112  # recorded even when invalid
    one_missed = s.read_sheet(write(tmp_path / "y.csv", rows({PLANTED[0]: "awkward"})), SUITE)
    assert "primary_ok" in s.summarise(SUITE, one_missed, s.scores(SUITE))


def run(cwd: Path, *args: str) -> None:
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


def test_locked_commit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote, repo = tmp_path / "remote.git", tmp_path / "repo"
    run(tmp_path, "git", "init", "-q", "--bare", "-b", "main", str(remote))
    run(tmp_path, "git", "init", "-q", "-b", "main", str(repo))
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        run(repo, "git", "config", k, v)
    run(repo, "git", "remote", "add", "origin", str(remote))
    monkeypatch.chdir(repo)
    with pytest.raises(SystemExit, match="no origin/main"):
        s.locked_commit(Path("sheet.csv"))
    run(repo, "git", "commit", "-q", "--allow-empty", "-m", "start")
    run(repo, "git", "push", "-q", "origin", "main")
    sheet = Path("sheet.csv")
    sheet.write_text("a\n", "utf-8")
    with pytest.raises(SystemExit, match="not committed"):
        s.locked_commit(sheet)
    run(repo, "git", "add", "sheet.csv")
    with pytest.raises(SystemExit, match="not committed"):  # staged only
        s.locked_commit(sheet)
    run(repo, "git", "commit", "-q", "-m", "sheet")
    other = Path("other.txt")
    other.write_text("x\n", "utf-8")
    with pytest.raises(SystemExit, match="not pushed"):
        s.locked_commit(sheet)
    run(repo, "git", "push", "-q", "origin", "main")
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    assert s.locked_commit(sheet) == head.strip()
    # a merge that only carries the sheet's commit along (a pull, a --no-ff merge) is fine
    run(repo, "git", "checkout", "-q", "-b", "side", "HEAD~1")
    run(repo, "git", "add", "other.txt")
    run(repo, "git", "commit", "-q", "-m", "other")
    run(repo, "git", "checkout", "-q", "main")
    run(repo, "git", "merge", "-q", "--no-ff", "-m", "merge", "side")
    run(repo, "git", "push", "-q", "origin", "main")
    assert s.locked_commit(sheet) == head.strip()
    sheet.write_text("b\n", "utf-8")
    with pytest.raises(SystemExit, match="differs from its committed"):
        s.locked_commit(sheet)
    run(repo, "git", "commit", "-q", "-am", "changed")
    with pytest.raises(SystemExit, match="committed 2 times"):
        s.locked_commit(sheet)
    run(repo, "git", "push", "-q", "origin", "main")
    shallow = tmp_path / "shallow"
    run(tmp_path, "git", "clone", "-q", "--depth", "1", remote.as_uri(), str(shallow))
    monkeypatch.chdir(shallow)
    with pytest.raises(SystemExit, match="shallow"):
        s.locked_commit(sheet)


def test_sheet_commit_must_be_alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote, repo = tmp_path / "remote.git", tmp_path / "repo"
    run(tmp_path, "git", "init", "-q", "--bare", "-b", "main", str(remote))
    run(tmp_path, "git", "init", "-q", "-b", "main", str(repo))
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        run(repo, "git", "config", k, v)
    run(repo, "git", "remote", "add", "origin", str(remote))
    monkeypatch.chdir(repo)
    # not the root commit: git diff-tree lists no files for a root commit without --root
    run(repo, "git", "commit", "-q", "--allow-empty", "-m", "start")
    Path("sheet.csv").write_text("a\n", "utf-8")
    Path("code.py").write_text("x = 1\n", "utf-8")
    run(repo, "git", "add", ".")
    run(repo, "git", "commit", "-q", "-m", "sheet and code")
    run(repo, "git", "push", "-q", "origin", "main")
    with pytest.raises(SystemExit, match=r"also changes \['code.py', 'sheet.csv'\]"):
        s.locked_commit(Path("sheet.csv"))


def test_analysis_code_frozen_at_the_sheets_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    run(tmp_path, "git", "init", "-q", "-b", "main", str(repo))
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        run(repo, "git", "config", k, v)
    monkeypatch.chdir(repo)
    monkeypatch.setattr(s, "CODE", ["code.py"])
    Path("code.py").write_text("x = 1\n", "utf-8")
    run(repo, "git", "add", "code.py")
    run(repo, "git", "commit", "-q", "-m", "sheet")
    since = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    s.code_unchanged(since.strip())
    Path("code.py").write_text("x = 2\n", "utf-8")
    with pytest.raises(SystemExit, match="code changed"):  # on disk
        s.code_unchanged(since.strip())
    run(repo, "git", "commit", "-q", "-am", "later")
    with pytest.raises(SystemExit, match="code changed"):  # committed after the sheet
        s.code_unchanged(since.strip())


def test_a_merge_that_changes_the_sheet_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    remote, repo = tmp_path / "remote.git", tmp_path / "repo"
    run(tmp_path, "git", "init", "-q", "--bare", "-b", "main", str(remote))
    run(tmp_path, "git", "init", "-q", "-b", "main", str(repo))
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        run(repo, "git", "config", k, v)
    run(repo, "git", "remote", "add", "origin", str(remote))
    monkeypatch.chdir(repo)
    run(repo, "git", "commit", "-q", "--allow-empty", "-m", "start")
    run(repo, "git", "checkout", "-q", "-b", "side")
    run(repo, "git", "commit", "-q", "--allow-empty", "-m", "side")
    run(repo, "git", "checkout", "-q", "main")
    Path("sheet.csv").write_text("a\n", "utf-8")
    run(repo, "git", "add", "sheet.csv")
    run(repo, "git", "commit", "-q", "-m", "sheet")
    # --no-merges skips the merge commit, so only the diff since the sheet's commit sees this
    run(repo, "git", "merge", "-q", "--no-ff", "--no-commit", "side")
    Path("sheet.csv").write_text("b\n", "utf-8")
    run(repo, "git", "commit", "-q", "-am", "merge that edits the sheet")
    run(repo, "git", "push", "-q", "origin", "main")
    with pytest.raises(SystemExit, match="changed after its commit"):
        s.locked_commit(Path("sheet.csv"))


def test_sheet_kept_byte_for_byte() -> None:
    # read the rule, not `git check-attr`: verify_staged.sh runs the tests outside a git tree
    rules = (ROOT / ".gitattributes").read_text("utf-8").splitlines()
    assert "docs/results/traps-3-id-check/*.csv -text" in rules
    assert s.SHEET_COPY.parent.as_posix() == "docs/results/traps-3-id-check"
    assert s.SHEET_COPY.suffix == ".csv"


def test_changed_answers_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(s.ANSWERS_SHA256, "mistral:7b", "0" * 64)
    with pytest.raises(SystemExit, match="mistral:7b: the saved answers"):
        s.scores(SUITE)
    monkeypatch.undo()
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(s, "SCORES_SHA256", "0" * 64)
    with pytest.raises(SystemExit, match="per-task scores"):
        s.scores(SUITE)


def test_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["traps_id_check.py", "lock"])
    with pytest.raises(SystemExit) as e:
        s.main()
    assert e.value.code == 2  # lock needs a sheet
    monkeypatch.setattr(sys, "argv", ["traps_id_check.py", "lock", "no-such-sheet.csv"])
    with pytest.raises(SystemExit, match="refused"):
        s.main()


def test_power_k() -> None:
    null = s.power_k(60, scale=0.0, sims=200)
    assert null["k>=1"] <= 0.05
    full = s.power_k(120, scale=1.0, sims=200)
    assert full["k>=3"] > 0.9


# ------------------------------------------------------------- the page


def test_page_carries_the_suite_and_nothing_about_models() -> None:
    data = page.page_data(SUITE)
    assert data["suite_sha256"] == s.SUITE_SHA256
    assert data["header"] == s.HEADER
    assert [t["task_id"] for t in data["tasks"]] == TASKS
    assert all(
        set(t) == {"task_id", "tags", "en", "id", "reference", "criteria"} for t in data["tasks"]
    )
    by_id = {c.id: c for c in SUITE.cases}
    for t in data["tasks"]:
        real = by_id[f"id-{t['task_id']}"].prompt
        assert (t["id"] != real) == (t["task_id"] in PLANTED)  # only the controls changed
        assert t["en"] == by_id[f"en-{t['task_id']}"].prompt
    first = data["tasks"][0]
    assert first["en"].startswith("Train A")
    assert first["id"].startswith("Kereta A")
    assert first["reference"] == "30"
    html = page.render(data)
    assert s.SUITE_SHA256 in html
    assert "__DATA__" not in html
    lowered = html.lower()
    for name in (
        "llama",
        "aya-expanse",
        "mistral",
        "granite",
        "phi4",
        "qwen",
        "gemma",
        "benchmark-traps-3-",
    ):
        assert name not in lowered  # no model, and no path to their answers
    assert "http://" not in html
    assert "https://" not in html
    assert "src=" not in html


def test_page_json_cannot_close_its_script() -> None:
    html = page.render({"tasks": [], "x": "</script><script>alert(1)</script> & <!--"})
    assert "</script><script>alert" not in html
    assert "<!--" not in html
    start = html.index('type="application/json">') + len('type="application/json">')
    blob = html[start : html.index("</script>", start)]
    assert json.loads(blob)["x"] == "</script><script>alert(1)</script> & <!--"
