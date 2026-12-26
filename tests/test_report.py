import json
import random
import re
import shutil
from dataclasses import replace
from datetime import UTC, datetime
from html import unescape
from pathlib import Path

import pytest
from markdown_it import MarkdownIt
from typer.testing import CliRunner

from evalkit.checks import Status
from evalkit.cli import app
from evalkit.judge import JudgeRecord
from evalkit.report import (
    CaseView,
    Cell,
    Review,
    ReviewError,
    RunError,
    RunView,
    Table,
    _md_quote,
    answer_id,
    build_report,
    default_name,
    diff_runs,
    failure_tables,
    is_flagged,
    load_review,
    load_run,
    load_runs,
    render_html,
    render_markdown,
    review_template,
)
from evalkit.schema import Dimension, _parse_yaml, load_suite
from evalkit.taxonomy import FailureMode

ROOT = Path(__file__).resolve().parents[1]
SMOKE_SUITE = ROOT / "examples" / "suites" / "smoke.yaml"
SMOKE_RESPONSES = ROOT / "examples" / "responses" / "smoke.jsonl"
SMOKE_B = ROOT / "examples" / "responses" / "smoke-b.jsonl"
SMOKE_JUDGMENTS = ROOT / "examples" / "judgments" / "smoke.jsonl"
SUITE = load_suite(SMOKE_SUITE)
IF, HE = Dimension.INSTRUCTION_FOLLOWING, Dimension.HELPFULNESS
CV, FE, HA = FailureMode.CONSTRAINT_VIOLATION, FailureMode.FORMAT_ERROR, FailureMode.HALLUCINATION
NOW = datetime(2026, 11, 19, tzinfo=UTC)

cli = CliRunner()


def case(
    case_id: str,
    status: str = "pass",
    modes: tuple[FailureMode, ...] = (),
    *,
    scores: dict[Dimension, int] | None = None,
    judge_modes: tuple[FailureMode, ...] = (),
    error: str | None = None,
    response: str | None = None,
) -> CaseView:
    record = None
    if scores is not None or error is not None:
        record = JudgeRecord(
            id=case_id,
            language="en",
            judge="mock:default",
            scores=scores or {},
            rationale=None if error else "fine",
            error=error,
            judge_failure_modes=list(judge_modes),
            check_status=Status(status),
            check_failure_modes=list(modes),
        )
    return CaseView(case_id, "en", Status(status), modes, None, response, record)


def run(name: str, *cases: CaseView) -> RunView:
    judged = any(c.record is not None for c in cases)
    return RunView(name, f"{name}.jsonl", "judgments" if judged else "responses", list(cases))


@pytest.fixture
def judged_run(tmp_path: Path) -> Path:
    """A generation run of the smoke responses and a mock-judge run of it."""
    dirs = ["--out", str(tmp_path / "runs"), "--cache-dir", str(tmp_path / "cache")]
    gen = ["run", str(SMOKE_SUITE), "-p", "mock", "--mock-responses", str(SMOKE_RESPONSES)]
    assert cli.invoke(app, [*gen, *dirs, "--run-id", "gen"]).exit_code == 0
    judge = [
        "judge",
        str(SMOKE_SUITE),
        str(tmp_path / "runs" / "gen" / "responses.jsonl"),
        "-j",
        "mock",
        "--mock-judgments",
        str(SMOKE_JUDGMENTS),
    ]
    assert cli.invoke(app, [*judge, *dirs, "--run-id", "judged"]).exit_code == 0
    return tmp_path / "runs" / "judged"


# ---------------------------------------------------------------- reading runs


def test_responses_file_gives_the_check_results_of_evalkit_check() -> None:
    view = load_run(SMOKE_RESPONSES, SUITE)
    assert (view.name, view.kind, view.model, view.judge) == ("smoke", "responses", None, None)
    # The same numbers `evalkit check` prints for this file.
    assert view.pass_rate() == (6, 10)
    assert view.pass_rate("en") == (4, 5)
    assert view.pass_rate("id") == (2, 5)
    assert view.mode_counts() == {FE: 3, FailureMode.LANGUAGE_MISMATCH: 1}
    assert view.summary() is None
    failing = [c for c in view.cases if c.status is Status.FAIL]
    assert all(c.failed_checks for c in failing)
    assert all(c.response is not None for c in view.cases)


def test_judge_run_reads_the_judged_responses_and_their_model(judged_run: Path) -> None:
    view = load_run(judged_run, SUITE)
    assert view.kind == "judgments"
    assert (view.name, view.model, view.judge) == ("mock:default", "mock:default", "mock:default")
    assert view.judge_prompt_version == "1"
    assert view.notes == []
    summary = view.summary()
    assert summary is not None
    # The numbers `evalkit judge` prints for the same judgments.
    assert summary.mean_scores()[IF] == 4.1
    assert summary.mean_scores()[HE] == 4.429
    assert view.pass_rate() == (6, 10)
    assert all(c.response is not None and c.failed_checks is not None for c in view.cases)
    assert load_run(judged_run / "judgments.jsonl", SUITE).name == "mock:default"


def test_judge_run_without_its_responses_still_loads(judged_run: Path, tmp_path: Path) -> None:
    (tmp_path / "runs" / "gen" / "responses.jsonl").unlink()
    view = load_run(judged_run, SUITE)
    assert view.pass_rate() == (6, 10)
    assert all(c.response is None and c.failed_checks is None for c in view.cases)
    assert "can't be read from here" in view.notes[0]
    assert "no response text" in view.notes[1]


def test_judge_run_whose_responses_changed(judged_run: Path, tmp_path: Path) -> None:
    log = tmp_path / "runs" / "gen" / "responses.jsonl"
    first, *rest = log.read_text(encoding="utf-8").splitlines()
    edited = json.dumps({**json.loads(first), "response": "edited"})
    log.write_text("\n".join([edited, *rest]) + "\n", encoding="utf-8")
    view = load_run(judged_run, SUITE)
    assert "changed after they were judged" in view.notes[0]
    assert all(c.response is None for c in view.cases)


def test_judgments_file_on_its_own(judged_run: Path, tmp_path: Path) -> None:
    alone = tmp_path / "alone" / "qwen.jsonl"
    alone.parent.mkdir()
    shutil.copy(judged_run / "judgments.jsonl", alone)
    view = load_run(alone, SUITE)
    assert (view.name, view.model, view.judge, view.notes) == ("qwen", None, "mock:default", [])


def test_several_samples_use_the_first(judged_run: Path, tmp_path: Path) -> None:
    lines = (judged_run / "judgments.jsonl").read_text(encoding="utf-8").splitlines()
    second = [json.dumps({**json.loads(line), "sample": 1, "scores": {}}) for line in lines]
    path = tmp_path / "samples.jsonl"
    path.write_text("\n".join(second + lines) + "\n", encoding="utf-8")
    view = load_run(path, SUITE)
    assert view.notes == ["2 samples per case; this report uses sample 0"]
    summary = view.summary()
    assert summary is not None
    assert summary.mean_scores()[IF] == 4.1


def test_suite_digest_mismatch_is_noted(tmp_path: Path) -> None:
    shutil.copy(SMOKE_RESPONSES, tmp_path / "responses.jsonl")
    manifest = {"suite": {"digest": "0000"}, "provider": {"spec": "ollama:x"}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    view = load_run(tmp_path, SUITE)
    assert view.name == "ollama:x"
    assert view.notes == ["made with a different version of the suite (its digest differs)"]


def test_judge_run_of_an_older_suite_keeps_its_own_verdicts(
    judged_run: Path, tmp_path: Path
) -> None:
    text = SMOKE_SUITE.read_text(encoding="utf-8").replace("max: 40", "max: 3", 1)
    assert text != SMOKE_SUITE.read_text(encoding="utf-8")
    (tmp_path / "changed.yaml").write_text(text, encoding="utf-8")
    view = load_run(judged_run, load_suite(tmp_path / "changed.yaml"))
    assert view.pass_rate() == (6, 10)  # what the judge saw
    assert all(c.failed_checks is None and c.response is not None for c in view.cases)
    assert view.notes == [
        "made with a different version of the suite (its digest differs)",
        "its check verdicts are that version's, so their messages are left out",
    ]
    # With the suite it was made with, the messages are there.
    assert any(c.failed_checks for c in load_run(judged_run, SUITE).cases)


def test_unreadable_manifest_is_ignored(tmp_path: Path) -> None:
    shutil.copy(SMOKE_RESPONSES, tmp_path / "responses.jsonl")
    (tmp_path / "manifest.json").write_text("[1, 2", encoding="utf-8")
    assert load_run(tmp_path, SUITE).name == tmp_path.name
    (tmp_path / "manifest.json").write_text("[1, 2]", encoding="utf-8")
    assert load_run(tmp_path, SUITE).name == tmp_path.name
    (tmp_path / "manifest.json").write_text("[" * 100_000, encoding="utf-8")  # RecursionError
    assert load_run(tmp_path, SUITE).name == tmp_path.name


def test_missing_and_unknown_cases(tmp_path: Path) -> None:
    path = tmp_path / "part.jsonl"
    rows = [{"id": "en-math-001", "response": "42"}, {"id": "nope", "response": "x"}]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    view = load_run(path, SUITE)
    assert [c.id for c in view.cases] == ["en-math-001"]
    assert len(view.missing) == 9
    assert view.unknown == ["nope"]
    assert view.notes == ["1 id(s) match no case of the suite: nope"]


def test_a_run_of_another_suite_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "other.jsonl"
    rows = [{"id": f"x{i}", "response": "y"} for i in range(7)]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    with pytest.raises(
        RunError, match=r"no case of suite 'smoke' in it \(it has x0, .*x4 and 2 more\)"
    ):
        load_run(path, SUITE)
    # With one case of the suite it loads, and the note names every other id.
    rows.append({"id": "en-math-001", "response": "42"})
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert load_run(path, SUITE).notes == [
        "7 id(s) match no case of the suite: x0, x1, x2, x3, x4, x5, x6"
    ]


@pytest.mark.parametrize("name", ["responses.jsonl", "judgments.jsonl"])
def test_runs_without_a_response_are_runs_with_every_case_missing(
    tmp_path: Path, name: str
) -> None:
    # Every generation failed (the runner logs them as errors), or the file is empty.
    failed = "".join(
        json.dumps({"id": c.id, "response": None, "error": "boom"}) + "\n" for c in SUITE.cases
    )
    for content in (failed, ""):
        (tmp_path / "responses.jsonl").write_text(content, encoding="utf-8")
        view = load_run(tmp_path / "responses.jsonl", SUITE)
        assert (view.cases, len(view.missing), view.pass_rate()) == ([], 10, (0, 0))
    md = render_markdown(build_report(SUITE, [view], now=NOW))
    assert "| responses.jsonl" not in md  # named after its directory
    # A responses file that happens to be called judgments.jsonl is still responses.
    (tmp_path / name).write_bytes(SMOKE_RESPONSES.read_bytes())
    assert load_run(tmp_path / name, SUITE).kind == "responses"


def test_an_empty_judgments_file_is_a_judgments_file(tmp_path: Path) -> None:
    (tmp_path / "judgments.jsonl").write_text("\n", encoding="utf-8")
    with pytest.raises(RunError, match="no judge records"):
        load_run(tmp_path, SUITE)


@pytest.mark.parametrize("where", ["a\u0000b", "CON"])  # CON: Windows would read the console
def test_a_judged_path_no_os_accepts_is_a_note(judged_run: Path, where: str) -> None:
    manifest = json.loads((judged_run / "manifest.json").read_text(encoding="utf-8"))
    manifest["responses"]["path"] = where
    (judged_run / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    view = load_run(judged_run, SUITE)
    assert "can't be read from here" in view.notes[0]


def test_a_judged_path_the_os_refuses_to_look_at_is_a_note(
    judged_run: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Path.is_file() raises PermissionError on 3.11-3.13 for e.g. a Windows system file.
    real_is_file = Path.is_file

    def denied(self: Path) -> bool:
        if self.parent.name == "gen":  # the judged answers, runs/gen/responses.jsonl
            raise PermissionError(13, "Access is denied")
        return real_is_file(self)

    monkeypatch.setattr(Path, "is_file", denied)
    view = load_run(judged_run, SUITE)
    assert "can't be read from here" in view.notes[0]


def test_a_run_directory_you_cannot_list_is_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def denied(self: Path) -> bool:
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(Path, "is_file", denied)
    with pytest.raises(RunError, match="Access is denied"):
        load_run(tmp_path, SUITE)


def test_a_manifest_with_a_huge_number_is_ignored(tmp_path: Path) -> None:
    shutil.copy(SMOKE_RESPONSES, tmp_path / "responses.jsonl")
    (tmp_path / "manifest.json").write_text('{"n": ' + "9" * 5000 + "}", encoding="utf-8")
    assert load_run(tmp_path, SUITE).name == tmp_path.name


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b'{"id": "a", "response": "x"}\n{oops\n', "invalid JSON"),
        # the first line decides the kind of file; these used to escape as tracebacks
        (b"[" * 100_000, "nested too deeply"),
        (b'{"id": "a", "response": ' + b"9" * 5000 + b"}", "more than 4,300 digits"),
        (b"\xff\xfe{\x00", "UTF-16"),
        (b'{"id": "a", "check_status": "pass"}\n', "not a judge record"),
    ],
)
def test_unreadable_files(tmp_path: Path, content: bytes, message: str) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_bytes(content)
    with pytest.raises(RunError, match=message):
        load_run(path, SUITE)


def test_directory_without_a_log(tmp_path: Path) -> None:
    with pytest.raises(RunError, match=r"no judgments\.jsonl or responses\.jsonl"):
        load_run(tmp_path, SUITE)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(RunError, match=r"nope\.jsonl"):
        load_run(tmp_path / "nope.jsonl", SUITE)


def test_names_and_duplicates() -> None:
    runs = load_runs([SMOKE_RESPONSES, SMOKE_RESPONSES, SMOKE_B], SUITE, ["base"])
    assert [r.name for r in runs] == ["base", "smoke", "smoke-b"]
    runs = load_runs([SMOKE_RESPONSES, SMOKE_RESPONSES, SMOKE_RESPONSES], SUITE)
    assert [r.name for r in runs] == ["smoke", "smoke (2)", "smoke (3)"]
    runs = load_runs([SMOKE_RESPONSES] * 3, SUITE, ["x", "x", "x (2)"])
    assert [r.name for r in runs] == ["x", "x (2)", "x (2) (2)"]
    with pytest.raises(RunError, match="2 names for 1 runs"):
        load_runs([SMOKE_RESPONSES], SUITE, ["a", "b"])


def test_a_log_named_from_its_own_folder_gets_the_folders_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "r1" / "sub").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "r1")
    assert default_name(Path("responses.jsonl")) == "r1"
    monkeypatch.chdir(tmp_path / "r1" / "sub")
    assert default_name(Path("../responses.jsonl")) == "r1"


@pytest.mark.parametrize("status", ["running", "interrupted", "crashed", "complete"])
def test_a_run_that_did_not_finish_is_noted(tmp_path: Path, status: str) -> None:
    # A killed run keeps "running": its pass rate covers only the cases it reached.
    shutil.copy(SMOKE_RESPONSES, tmp_path / "responses.jsonl")
    (tmp_path / "manifest.json").write_text(json.dumps({"status": status}), "utf-8")
    noted = any("didn't finish" in note for note in load_run(tmp_path, SUITE).notes)
    assert noted is (status != "complete")


def test_default_name() -> None:
    assert default_name(Path("runs/r1/responses.jsonl")) == "r1"
    assert default_name(Path("runs/r1/judgments.jsonl")) == "r1"
    assert default_name(Path("out/qwen.jsonl")) == "qwen"


# ---------------------------------------------------------------- diffs


def test_check_regressions_and_fixes() -> None:
    base = run("base", case("a"), case("b", "fail", (FE,)), case("c"), case("d", "skip"))
    new = run("new", case("a", "fail", (CV,)), case("b"), case("c"), case("d", "fail", (CV,)))
    diff = diff_runs(base, new)
    assert diff.shared == ["a", "b", "c", "d"]
    assert [c.id for c in diff.changes] == ["a", "b", "d"]
    assert [c.id for c in diff.worse] == ["a", "d"]  # skip -> fail is worse too
    assert [c.id for c in diff.better] == ["b"]
    a = diff.changes[0]
    assert (a.status, a.added, a.removed) == ((Status.PASS, Status.FAIL), (CV,), ())
    assert diff.pass_rates() == ((2, 3), (2, 4))
    assert diff.mode_counts() == {CV: (0, 2), FE: (1, 0)}
    assert diff.text_changed is None


def test_status_moves_that_are_neither_worse_nor_better() -> None:
    diff = diff_runs(run("b", case("a")), run("n", case("a", "skip")))
    [change] = diff.changes
    assert not change.worse
    assert not change.better


def test_score_changes_and_min_change() -> None:
    base = run("b", case("a", scores={IF: 5, HE: 3}), case("b", scores={IF: 4}))
    new = run("n", case("a", scores={IF: 4, HE: 4}), case("b", scores={IF: 2}))
    diff = diff_runs(base, new)
    a, b = diff.changes
    assert a.scores == {IF: (5, 4), HE: (3, 4)}
    assert (a.worse, a.better) == (True, True)
    assert (b.worse, b.better) == (True, False)
    assert diff.mean_scores() == {IF: (4.5, 3.0, 2), HE: (3.0, 4.0, 1)}
    strict = diff_runs(base, new, min_change=2)
    assert [c.id for c in strict.changes] == ["b"]
    assert strict.changes[0].scores == {IF: (4, 2)}
    with pytest.raises(ValueError, match="min_change"):
        diff_runs(base, new, min_change=0)


def test_judge_modes_count_only_where_both_runs_judged() -> None:
    base = run("b", case("a", scores={IF: 4}), case("b", scores={IF: 4}, judge_modes=(HA,)))
    new = run("n", case("a", scores={IF: 4}, judge_modes=(HA, CV)), case("b", error="bad reply"))
    diff = diff_runs(base, new)
    # a: the judge's hallucination tag counts, its constraint_violation tag doesn't.
    # b: judged in the base run only, so its lost hallucination tag isn't a change.
    assert [(c.id, c.added) for c in diff.changes] == [("a", (HA,))]
    assert diff.unjudged == ["b"]


def test_judge_run_against_a_responses_run_compares_the_checks() -> None:
    base = run("b", case("a", scores={IF: 4}, judge_modes=(HA,)))
    new = run("n", case("a"))
    diff = diff_runs(base, new)
    assert diff.changes == []
    assert diff.unjudged == []
    assert diff.mean_scores() == {}


def test_mode_counts_follow_the_same_rule_as_the_cases() -> None:
    judged = run("j", case("a", scores={IF: 4}, judge_modes=(HA,)), case("b", "fail", (FE,)))
    plain = run("p", case("a"), case("b", "fail", (FE,)))
    # One side has no judge: its hallucination tag is no change, in the table too.
    assert diff_runs(plain, judged).mode_counts() == {FE: (1, 1)}
    errored = run("e", case("a", error="bad reply"), case("b", "fail", (FE,), scores={IF: 2}))
    assert diff_runs(judged, errored).mode_counts() == {FE: (1, 1)}
    # Both judged: the judge's tag counts, as before.
    both = run("b", case("a", scores={IF: 4}), case("b", "fail", (FE,), scores={IF: 2}))
    assert diff_runs(both, judged).mode_counts() == {HA: (0, 1), FE: (1, 1)}


def test_lost_gained_and_text() -> None:
    base = run("b", case("a", response="x"), case("b", response="y"), case("c", response="z"))
    new = run("n", case("a", response="x"), case("b", response="Y"), case("d", response="w"))
    diff = diff_runs(base, new)
    assert (diff.lost, diff.gained, diff.text_changed) == (["c"], ["d"], 1)
    payload = diff.to_dict()
    assert payload["lost"] == ["c"]
    assert payload["text_changed"] == 1
    assert payload["pass_rate"] == {"base": [2, 2], "new": [2, 2]}


def test_to_dict() -> None:
    base = run("b", case("a", scores={IF: 5}))
    new = run("n", case("a", "fail", (CV,), scores={IF: 3}))
    payload = diff_runs(base, new).to_dict()
    assert payload["worse"] == ["a"]
    assert payload["mean_scores"] == {"instruction_following": {"base": 5, "new": 3, "cases": 1}}
    assert payload["failure_modes"] == {"constraint_violation": {"base": 0, "new": 1}}
    assert payload["changes"] == [
        {
            "id": "a",
            "language": "en",
            "checks": ["pass", "fail"],
            "scores": {"instruction_following": [5, 3]},
            "added": ["constraint_violation"],
            "removed": [],
        }
    ]


# ---------------------------------------------------------------- the report


def test_markdown_report_of_two_runs() -> None:
    runs = load_runs([SMOKE_RESPONSES, SMOKE_B], SUITE)
    md = render_markdown(build_report(SUITE, runs, now=NOW))
    assert md.startswith("# Evaluation report: smoke\n\n- Suite smoke v1: 10 cases (5 en, 5 id)")
    assert "on 2026-11-19 00:00 UTC." in md
    assert "| smoke | 60.0% (6/10) | 80.0% (4/5) | 40.0% (2/5) |\n" in md
    assert "| smoke-b | 80.0% (8/10) | 60.0% (3/5) | 100.0% (5/5) |\n" in md
    assert "## Changes: smoke → smoke-b\n\n10 cases in both runs: 2 worse, 4 better;" in md
    assert "| en-bullets-001 | en | pass → fail | +format_error |\n" in md
    assert "Judge scores" not in md  # no judge run, no judge tables
    assert md.endswith("\n")
    assert "\n\n\n" not in md


def test_markdown_report_with_a_judge_run(judged_run: Path) -> None:
    md = render_markdown(build_report(SUITE, load_runs([judged_run], SUITE), now=NOW))
    assert (
        "| mock:default | 60.0% (6/10) | 80.0% (4/5) | 40.0% (2/5) | 10/10 | 4.10 | 5.00 | 5.00 | 4.43 |"
        in md
    )
    assert "| mock:default | instruction_following | 0 | 1 | 3 | 0 | 6 | 4.10 |" in md
    assert "### Judge tags that don't count" in md
    assert "Changes" not in md


def test_runs_table_shows_model_and_judge_only_when_known(judged_run: Path) -> None:
    def header(*paths: Path) -> str:
        md = render_markdown(build_report(SUITE, load_runs(list(paths), SUITE), now=NOW))
        return md.split("## Runs\n\n")[1].split("\n")[0]

    assert header(SMOKE_RESPONSES) == "| Run | Source | Cases | Missing |"
    both = "| Run | Model | Judge | Source | Cases | Missing |"
    assert header(judged_run, SMOKE_RESPONSES) == both
    md = render_markdown(build_report(SUITE, load_runs([judged_run, SMOKE_B], SUITE), now=NOW))
    assert "| smoke-b | - | - | examples/responses/smoke-b.jsonl" in md.replace(
        str(ROOT.as_posix()) + "/", ""
    )


def test_a_check_retagged_with_fails_as_counts_under_its_new_mode(tmp_path: Path) -> None:
    text = SMOKE_SUITE.read_text(encoding="utf-8").replace(
        "{type: word_count, max: 40}", "{type: word_count, max: 3, fails_as: hallucination}", 1
    )
    (tmp_path / "s.yaml").write_text(text, encoding="utf-8")
    suite = load_suite(tmp_path / "s.yaml")
    md = render_markdown(build_report(suite, load_runs([SMOKE_RESPONSES], suite), now=NOW))
    assert "| hallucination | judge | 1 |" in md
    assert "a check re-tagged with fails_as in the suite counts under its new mode" in md


def test_markdown_cells_are_escaped() -> None:
    runs = load_runs([SMOKE_RESPONSES], SUITE, ["a|b\nc<d>\\"])
    md = render_markdown(build_report(SUITE, runs, now=NOW))
    assert "| a\\|b c&lt;d>\\\\ |" in md


QUOTES = [
    "Ya, Bapak/Ibu.\nBiayanya Rp2.500 (BI-FAST).",
    "1. satu\n2. dua\n\n* tiga\n   - empat *lima* _enam_ ~~tujuh~~",
    "<b>x</b> | `y` ``z`` [l](u) ![i](u) # h\n> q\n&amp; &lt; &nbsp;\n---\n===",
    "http://mitra-verifikasi.example/login www.x.example a@b.example",
    "akhir baris\\\nlanjut \\* 50% ~ + = $x$ \"a\" 'b' {c: [1]}",
    "    empat spasi\n\tsatu tab\n satu spasi",
    "kolom a   kolom b\n\tx\ty",
    "satu\r\ndua\rtiga",
    "a\n\n\nb\n\n",
    "\n\nawal",
    "baris" + chr(0x2028) + "tetap" + chr(0x85) + "sama\vini\fitu",
    "x" * 5000,
    "",
]


def quoted_lines(quote: str) -> list[str]:
    """The lines a Markdown reader shows for a block quote, trailing spaces dropped (they
    can't be seen)."""
    html = MarkdownIt("commonmark").enable(["table", "strikethrough"]).render(quote)
    if not html.startswith("<blockquote>\n<p>"):
        return []
    inner = html.removeprefix("<blockquote>\n<p>").removesuffix("</p>\n</blockquote>\n")
    # Only hard breaks separate lines; a soft one would show as a space.
    assert "\n" not in inner.replace("<br />\n", "")
    inner = inner.replace("<br />\n", "\n")
    assert "<" not in inner  # nothing was read as formatting, and no second paragraph
    return [line.replace("\xa0", " ").rstrip() for line in unescape(inner).split("\n")]


def text_lines(text: str) -> list[str]:
    return [
        line.expandtabs(4).replace("\xa0", " ").rstrip() for line in re.split(r"\r\n|\r|\n", text)
    ]


@pytest.mark.parametrize("text", QUOTES)
def test_quotes_show_every_character_as_it_is(text: str) -> None:
    table = Table("Findings", [], [], intro="Intro.", notes=["Why."], quotes=[("Answer", text)])
    report = build_report(SUITE, load_runs([SMOKE_RESPONSES], SUITE), now=NOW)
    report.tables = [table]
    md = render_markdown(report)
    quote = md.split("Answer:\n\n")[1].split("\n\n- Why.")[0]
    # No address may be read as a link, also by renderers that link bare ones.
    assert not re.search(r"://|\bwww\.", quote)
    # Browsers collapse a run of plain spaces, so there may be none.
    assert not any("  " in line[2:] for line in quote.split("\n"))
    if not text:
        assert quote == ">"
        return
    assert quoted_lines(quote) == text_lines(text)
    assert "<li>Why.</li>" in MarkdownIt("commonmark").enable("table").render(md)
    # And in the HTML report, the text itself in a <pre>; a leading newline is kept by the one
    # the template puts first (a parser drops the first).
    assert f"<pre>\n{text}</pre>" in unescape(render_html(report))


NASTY = [
    "__kamu__",
    "_u_",
    "Isi: ____ dan ____.",
    "a_b_c",
    "~~lama~~",
    "*b* **bb**",
    "$x$",
    "`c` ``d``",
    "![x](http://evil.example/a.png)",
    "[l](http://evil.example/l)",
    "<img src=x onerror=1>",
    "http://evil.example/x www.evil.example _www.evil.example",
    "&amp; &lt; &nbsp;",
    "# judul",
    "###### judul",
    "> kutip",
    "1. satu",
    "12) dua belas",
    "- butir",
    "+ butir",
    "---",
    "--",
    "-- -",
    "--- ---",
    "-",
    "+",
    "- ",
    "+ empat",
    "-5 persen",
    "+0.20",
    "~~~",
    "WWW.BANK.ID dan www.bank.id",
    "#",
    "1.",
    "2)",
    "C#",
    "a #",
    "gue_lagi _gue",
    "a | b | c",
    "akhir \\",
    "   spasi   ",
]


@pytest.mark.parametrize("text", NASTY)
def test_text_in_cells_and_notes_is_not_markdown(text: str) -> None:
    report = build_report(SUITE, load_runs([SMOKE_RESPONSES], SUITE), now=NOW)
    report.tables = [Table("T", [text], [[Cell(text)]], notes=[text])]
    md = render_markdown(report)
    html = MarkdownIt("commonmark").enable(["table", "strikethrough"]).render(md)
    # Renderers that add math, or link bare addresses, see nothing to act on.
    body = md.split("## T\n")[1]
    assert not re.search(r"(?<!\\)\$|(?<!\\)://|(?<![^\W_\\])www\.", body, flags=re.I)
    cell, note = re.findall(r"<td>(.*?)</td>|<li>(.*?)</li>", html, flags=re.S)[-2:]
    header = re.search(r"<th>(.*?)</th>", html, flags=re.S)
    assert header is not None
    assert unescape(header[1]) == text.strip()
    shown = {"cell": cell[0], "note": note[1]}
    for where, fragment in shown.items():
        assert "<" not in fragment, (where, fragment)  # nothing was read as formatting
        assert unescape(fragment) == text.strip(), where


@pytest.mark.parametrize("text", NASTY)
def test_text_in_meta_intro_and_labels_is_not_markdown(text: str) -> None:
    report = build_report(SUITE, load_runs([SMOKE_RESPONSES], SUITE), now=NOW)
    report.meta = [text]
    report.title = text
    report.tables = [Table(text, [], [], intro=text, quotes=[(text, "q")])]
    html = (
        MarkdownIt("commonmark").enable(["table", "strikethrough"]).render(render_markdown(report))
    )
    titles = re.findall(r"<h([12])>(.*?)</h[12]>", html, flags=re.S)
    assert [unescape(t) for _, t in titles] == [text.strip()] * 2
    item = re.search(r"<li>(.*?)</li>", html, flags=re.S)
    assert item is not None
    assert unescape(item[1]) == text.strip()
    paragraphs = re.findall(r"<p>(.*?)</p>", html, flags=re.S)
    assert unescape(paragraphs[0]) == text.strip()  # the intro
    assert unescape(paragraphs[1]) == text.strip() + ":"  # the quote's label


def test_a_leading_line_break_in_a_response_survives(tmp_path: Path) -> None:
    path = tmp_path / "r.jsonl"
    path.write_text(json.dumps({"id": "en-math-001", "response": "\n\nawal"}) + "\n", "utf-8")
    html = render_html(build_report(SUITE, load_runs([path], SUITE), now=NOW))
    # A parser drops the first line break after <pre>; the template puts one there for it.
    assert "<pre>\n\n\nawal</pre>" in html


def test_html_escapes_everything_from_runs(tmp_path: Path) -> None:
    path = tmp_path / "evil.jsonl"
    rows = [{"id": "en-math-001", "response": "<script>alert(1)</script>"}]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    runs = load_runs([path], SUITE, ['<img src=x onerror="y">'])
    html = render_html(build_report(SUITE, runs, now=NOW))
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<img" not in html
    # Self-contained: nothing loaded from anywhere.
    assert "<link" not in html
    assert "src=" not in html.replace("&lt;img src=x", "")


def test_changed_cases_are_styled_by_direction() -> None:
    base = run("b", case("en-math-001"), case("id-json-001"), case("en-json-001", "fail", (FE,)))
    new = run(
        "n", case("en-math-001", "skip"), case("id-json-001", "fail", (CV,)), case("en-json-001")
    )
    html = render_html(build_report(SUITE, [base, new], now=NOW))
    # pass -> skip is neither worse nor better: no colour.
    assert '<td><a href="#case-en-math-001">' in html
    assert '<td class="worse"><a href="#case-id-json-001">' in html
    assert '<td class="better"><a href="#case-en-json-001">' in html

    def change(base: RunView, new: RunView) -> str:
        md = render_markdown(build_report(SUITE, [base, new], now=NOW))
        return next(line for line in md.splitlines() if line.startswith("| Checks passed |"))

    assert change(base, new) == "| Checks passed | 66.7% (2/3) | 50.0% (1/2) | -1 case |"
    assert change(new, base) == "| Checks passed | 50.0% (1/2) | 66.7% (2/3) | +1 case |"
    assert change(base, base) == "| Checks passed | 66.7% (2/3) | 66.7% (2/3) | 0 |"
    failing = run("f", case("a", "fail", (CV,)), case("b", "fail", (CV,)))
    assert change(failing, run("p", case("a"), case("b"))).endswith("| +2 cases |")


def test_html_report_shows_judge_details(judged_run: Path) -> None:
    runs = load_runs([judged_run, SMOKE_B], SUITE, ["judged", "b"])
    html = render_html(build_report(SUITE, runs, now=NOW))
    assert '<section class="case" id="case-en-bullets-001">' in html
    assert '<a href="#case-en-bullets-001">en-bullets-001</a>' in html
    assert "<b>Judge:</b>" in html
    assert "Only one of the two runs was judged" in html


def test_html_report_shows_judge_errors_and_overruled_tags(tmp_path: Path) -> None:
    good = case("en-math-001", scores={IF: 4}, judge_modes=(CV,))
    bad = case("id-json-001", error="unusable judge reply")
    html = render_html(build_report(SUITE, [run("j", good, bad)], now=NOW))
    assert "No judgment: unusable judge reply" in html
    assert "The judge also named constraint_violation, which no check found" in html


def test_diff_of_two_judge_runs_in_the_report() -> None:
    base = run(
        "base",
        case("en-math-001", scores={IF: 5}),
        case("id-json-001", scores={IF: 4}),
        case("en-json-001", scores={IF: 3}),
        case("id-summary-001", scores={IF: 3}),
    )
    new = run(
        "new",
        case("en-math-001", scores={IF: 2}),
        case("id-json-001", error="unusable"),
        case("en-json-001", scores={IF: 4}),
        case("en-bullets-001", scores={IF: 4}),
    )
    md = render_markdown(build_report(SUITE, [base, new], min_change=2, now=NOW))
    assert "| instruction_following (mean of 2) | 4.00 | 3.00 | -1.00 |" in md
    assert "- In base only: id-summary-001\n- In new only: en-bullets-001\n" in md
    assert "- Judged in one run only (scores and judge tags not compared): id-json-001" in md
    assert "Score moves under 2 points are ignored." in md
    # en-json-001 moved 1 point, under --min-change 2.
    assert "| Case | Language | Checks | IF | RQ | FA | HE | Failure modes |" in md
    assert "| en-math-001 | en | pass | 5 → 2 |  |  |  |  |" in md
    assert "en-json-001 | en" not in md


def test_first_line_that_is_not_json(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text("{oops\n", encoding="utf-8")
    with pytest.raises(RunError, match="invalid JSON"):
        load_run(path, SUITE)


def test_judgments_for_some_cases_only(judged_run: Path, tmp_path: Path) -> None:
    first = (judged_run / "judgments.jsonl").read_text(encoding="utf-8").splitlines()[0]
    path = tmp_path / "one.jsonl"
    path.write_text(first + "\n", encoding="utf-8")
    view = load_run(path, SUITE)
    assert [c.id for c in view.cases] == [json.loads(first)["id"]]
    assert len(view.missing) == 9


def test_report_needs_a_run() -> None:
    with pytest.raises(ValueError, match="at least one run"):
        build_report(SUITE, [])


def test_quotes_show_random_text_exactly() -> None:
    pieces = [*"ab01 .,;:!?*_`~#+-=|<>[](){}&\\/\"'$%^@", "\n", "\n\n", "  ", "\t", "    "]
    pieces += [chr(0xA0), chr(0x2028), chr(0x3000), "&nbsp;", "1. ", "- ", "> ", "```"]
    pieces += ["http://", "www.", "a@b.c", "&amp;", "\r\n", chr(0x200B), "é", "ا"]
    rng = random.Random(0)
    for _ in range(400):
        text = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 30)))
        shown = quoted_lines(_md_quote(text))
        assert shown == text_lines(text), ascii(text)


# ---------------------------------------------------------------- scorecard and review


def test_the_tag_scorecard_counts_each_tag_with_its_denominator() -> None:
    judged = run(
        "j",
        case("en-bullets-001", "fail", scores={IF: 2, HE: 4}, response="a"),
        case("id-bullets-001", scores={IF: 4, HE: 4}),
        case("en-math-001", error="no reply"),  # unusable: in "Failed a check", not the judge's
        case("en-summary-001", "skip", scores={IF: 5}),  # no check applied: not in the checks' n
        case("id-summary-001", "fail", scores={IF: 5}),
    )
    md = render_markdown(build_report(SUITE, [judged], now=NOW))
    assert "| Tag | Run | Failed a check | Judge scored ≤3 | IF | RQ | FA | HE |" in md
    assert "| format | j | 1/3 | 1/2 | 3.00 | - | - | 4.00 |" in md
    assert "| summarization | j | 1/1 | 0/2 | 5.00 | - | - | - |" in md
    assert "| reasoning | j | 0/1 | - | - | - | - | - |" in md
    assert "| json | j | - | - | - | - | - | - |" in md  # no answers to these cases
    assert "'Judge scored ≤3'" in md
    plain = render_markdown(build_report(SUITE, load_runs([SMOKE_RESPONSES], SUITE), now=NOW))
    assert "| Tag | Run | Failed a check |\n" in plain
    assert "| format | smoke | 2/3 |\n" in plain
    assert "Judge scored" not in plain  # no judged run: no judge columns or words


def test_no_tags_no_scorecard() -> None:
    suite = SUITE.model_copy(
        update={"cases": [c.model_copy(update={"tags": []}) for c in SUITE.cases]}
    )
    report = build_report(suite, load_runs([SMOKE_RESPONSES], suite), now=NOW)
    assert "Scorecard by tag" not in [t.heading for t in report.tables]


def test_is_flagged_needs_a_usable_low_score() -> None:
    assert is_flagged(case("a", scores={IF: 3}).record)
    assert not is_flagged(case("a", scores={IF: 4}).record)
    assert is_flagged(case("a", scores={IF: 4}).record, at_most=4)
    assert not is_flagged(case("a", error="x").record)
    assert not is_flagged(None)


def review_of(*entries: dict[str, str]) -> Review:
    return Review.model_validate({"reviewer": "Ahmad", "failures": list(entries)})


def rows(table: Table) -> list[list[str]]:
    return [[c.text for c in r] for r in table.rows]


def test_without_a_review_nothing_is_confirmed_and_every_flag_is_listed() -> None:
    runs = [
        run(
            "j",
            case("a", "fail", response="bad"),
            case("b", scores={IF: 3}),  # no text at hand: answer id "-"
            case("c", "fail", scores={IF: 1}, response="worse"),
            case("d", scores={IF: 5}, response="fine"),
            case("e", error="no reply", response="?"),
        )
    ]
    confirmed, unreviewed = failure_tables(runs, None)
    assert confirmed.rows == []
    assert confirmed.intro.startswith("None: no review file was given")
    assert rows(unreviewed) == [
        ["j", "a", answer_id("bad"), "checks"],
        ["j", "b", "-", "judge"],
        ["j", "c", answer_id("worse"), "checks, judge"],
    ]
    assert unreviewed.rows[0][1].anchor == "a"
    assert "a judge flag is a model's opinion" in unreviewed.intro
    assert "Rows with answer id '-' can't be reviewed until" in unreviewed.intro
    assert unreviewed.intro.endswith(
        "1 answer(s) have no usable judgment, so only the checks could flag them."
    )
    # With nothing flagged, "None." still says that some answers couldn't be judged.
    _, quiet = failure_tables([run("j", case("e", error="no reply"))], None)
    assert (
        quiet.intro
        == "None. 1 answer(s) have no usable judgment, so only the checks could flag them."
    )
    _, clean = failure_tables([run("j", case("a", response="x"))], None)
    assert clean.intro == "None."
    _, with_ids = failure_tables([run("j", case("a", "fail", response="x"))], None)
    assert "answer id '-'" not in with_ids.intro


def test_answer_ids_read_as_strings_in_yaml() -> None:
    ids = [answer_id(str(i)) for i in range(2000)]
    assert len(set(ids)) == 2000
    assert all(re.fullmatch("[a-z2-7]{10}", i) for i in ids)
    assert all(isinstance(_parse_yaml(f"answer: {i}")["answer"], str) for i in ids)  # type: ignore[index]


def test_a_review_needs_unique_run_names() -> None:
    twins = [run("m", case("a", "fail", response="1")), run("m", case("a", "fail", response="2"))]
    assert len(failure_tables(twins, None)[1].rows) == 2  # without a review, both are listed
    review = review_of({"run": "m", "case": "a", "answer": answer_id("2"), "verdict": "rejected"})
    with pytest.raises(ReviewError, match="two runs are named 'm'; name them apart with --name"):
        failure_tables(twins, review)


def test_only_verdicts_on_the_same_answer_count() -> None:
    runs = [
        run("x", case("a", "fail", response="bad"), case("b", "fail", response="also bad")),
        run(
            "y",
            case("a", scores={IF: 2}, response="meh"),
            case("b", scores={IF: 5}, response="fine"),
            case("c", "fail"),
        ),
    ]
    review = review_of(
        {"run": "x", "case": "a", "answer": answer_id("bad"), "verdict": "confirmed", "note": "n1"},
        {"run": "x", "case": "b", "answer": answer_id("old text"), "verdict": "confirmed"},
        {"run": "y", "case": "a", "answer": answer_id("meh"), "verdict": "rejected", "note": "ok"},
        {"run": "y", "case": "b", "answer": answer_id("fine"), "verdict": "confirmed"},
        {"run": "y", "case": "c", "answer": "-", "verdict": "confirmed"},  # text not at hand
        {"run": "y", "case": "d", "answer": "abc", "verdict": "confirmed"},  # no answer in y
    )
    runs[1].missing = ["d"]  # a suite case the redone run has no answer to
    confirmed, unreviewed = failure_tables(runs, review)
    assert rows(confirmed) == [["x", "a", "checks", "n1"], ["y", "b", "neither", ""]]
    assert confirmed.intro.startswith("2 answer(s) Ahmad read and confirmed as failures.")
    assert confirmed.notes == [
        "Reviewed and rejected as not a failure: y's a (ok).",
        "Not counted, as the answer differs from the one reviewed, its text isn't at hand "
        "or the run has no judged answer to that case: x's b, y's c, y's d.",
    ]
    # The stale verdicts' answers are still unreviewed; the rejected and confirmed ones aren't.
    assert [r[:2] for r in rows(unreviewed)] == [["x", "b"], ["y", "c"]]


def test_all_reviewed_leaves_no_unreviewed_table_rows() -> None:
    runs = [run("x", case("a", "fail", response="bad"))]
    review = review_of(
        {"run": "x", "case": "a", "answer": answer_id("bad"), "verdict": "confirmed"}
    )
    _, unreviewed = failure_tables(runs, review)
    assert unreviewed.rows == []
    assert unreviewed.intro == "None."


@pytest.mark.parametrize(
    ("entries", "message"),
    [
        ([{"run": "z", "case": "a"}], "no run named 'z' in this report \\(runs: 'x'\\)"),
        ([{"run": "x", "case": "q"}], "the suite has no case 'q' \\(run 'x'\\)"),
        ([{"run": "x", "case": "a"}, {"run": "x", "case": "a"}], "'x' 'a' has two verdicts"),
    ],
)
def test_a_verdict_on_nothing_is_an_error(entries: list[dict[str, str]], message: str) -> None:
    review = review_of(*({**e, "answer": "-", "verdict": "confirmed"} for e in entries))
    with pytest.raises(ReviewError, match=message):
        failure_tables([run("x", case("a", "fail"))], review)


def test_review_text_is_escaped_in_both_formats() -> None:
    evil = "<script>alert(1)</script> | **x** [l](http://e.com)"
    runs = load_runs([SMOKE_RESPONSES], SUITE, [evil])
    entries = [
        {"run": evil, "case": case_id, "answer": answer_id(runs[0].cases[i].response),
         "verdict": verdict, "note": evil}
        for i, (case_id, verdict) in enumerate(
            [("en-bullets-001", "confirmed"), ("id-bullets-001", "rejected")]
        )
    ]  # fmt: skip
    assert [c.id for c in runs[0].cases[:2]] == ["en-bullets-001", "id-bullets-001"]
    review = Review.model_validate({"reviewer": evil, "failures": entries})
    report = build_report(SUITE, runs, now=NOW, review=review)
    confirmed = next(t for t in report.tables if t.heading == "Confirmed failures")
    assert len(confirmed.rows) == 1  # one row and one note with the text: both are rendered
    assert confirmed.notes[0].startswith("Reviewed and rejected")
    html = render_html(report)
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    md = render_markdown(report)
    tokens = MarkdownIt("commonmark").enable("table").parse(md)
    assert not [t for t in tokens if t.type in {"html_inline", "html_block", "link_open"}]
    assert not [t for t in tokens if t.type == "strong_open"]


def test_load_review(tmp_path: Path) -> None:
    path = tmp_path / "review.yaml"
    path.write_text(
        "reviewer: ' Ahmad '\nfailures:\n"
        "  - {run: x, case: a, answer: abc, verdict: confirmed, note: wrong total}\n",
        encoding="utf-8",
    )
    review = load_review(path)
    assert review.reviewer == "Ahmad"
    assert review.failures[0].note == "wrong total"
    assert load_review(_write(tmp_path, "reviewer: A\n")).failures == []


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "r.yaml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("- a\n", "expected a mapping"),
        ("reviewer: [\n", r"r\.yaml: "),
        ("reviewer: A\nreviewer: B\n", "duplicate key"),
        ("reviewer: ' '\n", "reviewer: String should have at least 1 character"),
        ("reviewer: A\nfailures: [{run: x, case: a, answer: b, verdict: maybe}]\n", "verdict"),
        ("reviewer: A\nfailures: [{run: x, case: a, verdict: confirmed}]\n", "answer: Field req"),
        ("reviewer: A\nfailures: [{run: x, case: a, answer: b}]\n", "verdict: Field req"),
        ("reviewer: A\nsigned: yes\n", "signed: Extra inputs"),
        # a misspelt note must not vanish
        (
            "reviewer: A\nfailures: [{run: x, case: a, answer: b, verdict: rejected, notes: n}]\n",
            "notes: Extra inputs",
        ),
    ],
)
def test_a_bad_review_file_is_an_error(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(ReviewError, match=message):
        load_review(_write(tmp_path, text))


def test_an_unreadable_review_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ReviewError, match=r"missing\.yaml"):
        load_review(tmp_path / "missing.yaml")
    (tmp_path / "latin.yaml").write_bytes(b"reviewer: \xe9\n")
    with pytest.raises(ReviewError, match=r"latin\.yaml"):
        load_review(tmp_path / "latin.yaml")


# ---------------------------------------------------------------- review template

BLANK = "  verdict:  # confirmed or rejected"


def fill(template: str, *verdicts: str, reviewer: str = "Ahmad") -> str:
    """The template with a reviewer and the first verdicts filled in, in order."""
    text = template.replace("reviewer: ''", f"reviewer: {reviewer}", 1)
    for v in verdicts:
        text = text.replace(BLANK, f"  verdict: {v}", 1)
    return text


def test_a_filled_template_round_trips_through_load_review(tmp_path: Path) -> None:
    runs = [
        run(
            "x",
            replace(case("a", "fail", response="bad"), failed_checks=("regex: matched",)),
            case("b", scores={IF: 2, HE: 4}, judge_modes=(HA,), response="meh"),
            case("c", "fail"),  # text not at hand: left out
            case("d", scores={IF: 5}, response="fine"),  # not flagged
        ),
        run("y", case("a", "fail", scores={IF: 1}, response="worse")),
    ]
    template = review_template(runs)
    assert template.count(BLANK) == 3
    assert "# Left out: 1 flagged answer(s) whose text isn't at hand." in template
    assert "#   failed checks: regex: matched" in template
    assert "#   judge: IF 2, HE 4; tags: hallucination" in template
    assert "#   answer: meh" in template

    # Untouched, it has no reviewer and is rejected.
    with pytest.raises(ReviewError, match="reviewer: String should have at least 1 character"):
        load_review(_write(tmp_path, template))
    # With a name and no verdict, it confirms nothing and the report is as without it.
    blank = load_review(_write(tmp_path, fill(template)))
    assert [e.verdict for e in blank.failures] == [None, None, None]
    confirmed, unreviewed = failure_tables(runs, blank)
    assert confirmed.rows == []
    assert rows(unreviewed) == rows(failure_tables(runs, None)[1])
    # Blank entries are still checked against the report: a template for other runs is an error.
    with pytest.raises(ReviewError, match="no run named 'x'"):
        failure_tables([run("z", case("a"))], blank)

    review = load_review(_write(tmp_path, fill(template, "confirmed", "rejected")))
    confirmed, unreviewed = failure_tables(runs, review)
    assert rows(confirmed) == [["x", "a", "checks", ""]]
    assert confirmed.notes == ["Reviewed and rejected as not a failure: x's b."]
    assert [r[:2] for r in rows(unreviewed)] == [["x", "c"], ["y", "a"]]
    # Written again with that review, it keeps the reviewer and the two verdicts and lists
    # only what is still unreviewed, so it can replace the old file.
    again = review_template(runs, review)
    assert again.count(BLANK) == 1
    assert "- run: y\n  case: a\n" in again
    assert (
        "# Kept from the review file given: its reviewer, 2 verdict(s) and the notes on answers "
        "listed again.\n# Not kept, as the answer changed, isn't at hand, is gone, is no longer "
        "flagged or already has a verdict or note: 0 verdict(s) or note(s).\nreviewer: Ahmad\n"
        in again
    )
    kept = load_review(_write(tmp_path, again))
    assert kept.reviewer == "Ahmad"
    assert [(e.case, e.verdict) for e in kept.failures] == [
        ("a", "confirmed"), ("b", "rejected"), ("a", None)
    ]  # fmt: skip
    assert failure_tables(runs, kept)[0].rows == confirmed.rows
    # A verdict that no longer counts isn't kept but shown in a comment, and its answer listed
    # again.
    runs[0] = run("x", replace(runs[0].cases[0], response="changed"), *runs[0].cases[1:])
    redone = review_template(runs, review)
    assert redone.count(BLANK) == 2
    assert "verdict or note: 1 verdict(s) or note(s), each in a comment below" in redone
    assert f"\n#   not kept: x, a, {answer_id('bad')}, confirmed\n" in redone
    # Filled in, the new file loads and the report counts it with no "two verdicts" error.
    redone_review = load_review(_write(tmp_path, fill(redone, "confirmed", "confirmed")))
    confirmed, _ = failure_tables(runs, redone_review)
    assert [r[:2] for r in rows(confirmed)] == [["x", "a"], ["y", "a"]]
    assert confirmed.notes == ["Reviewed and rejected as not a failure: x's b."]


def test_a_template_keeps_notes_on_blank_entries_and_needs_unique_run_names() -> None:
    runs = [run("x", case("a", "fail", response="bad"))]
    review = review_of(
        {"run": "x", "case": "a", "answer": answer_id("bad"), "verdict": None, "note": "a: 'b'\n#c"}
    )
    raw = _parse_yaml(fill(review_template(runs, review), "rejected"))
    assert raw["failures"][0]["note"] == "a: 'b'\n#c"  # type: ignore[index]
    # A note written about another answer doesn't move to the new one; it is shown instead.
    changed = [run("x", case("a", "fail", response="new"))]
    moved = review_template(changed, review)
    assert _parse_yaml(fill(moved))["failures"][0]["note"] == ""  # type: ignore[index]
    assert f"\n#   not kept: x, a, {answer_id('bad')}, blank, a: 'b' #c\n" in moved
    assert "verdict or note: 1 verdict(s) or note(s), each in a comment below" in moved
    # Of two notes on one answer the first is kept and the second shown; so is a note on an
    # answer that already has a verdict.
    entries = [
        {"run": "x", "case": "a", "answer": answer_id("bad"), "verdict": None, "note": "first"},
        {"run": "x", "case": "a", "answer": answer_id("bad"), "verdict": None, "note": "second"},
    ]
    two = review_template(runs, review_of(*entries))
    assert _parse_yaml(fill(two))["failures"][0]["note"] == "first"  # type: ignore[index]
    assert f"\n#   not kept: x, a, {answer_id('bad')}, blank, second\n" in two
    decided = review_of({**entries[0], "verdict": "confirmed", "note": ""}, entries[1])
    done = review_template(runs, decided)
    assert f"\n#   not kept: x, a, {answer_id('bad')}, blank, second\n" in done
    assert _parse_yaml(fill(done))["failures"] == [  # type: ignore[index]
        {**entries[0], "verdict": "confirmed", "note": ""}
    ]
    twins = [*runs, run("x", case("a", "fail", response="2"))]
    with pytest.raises(ReviewError, match="two runs are named 'x'"):
        review_template(twins)


def test_an_empty_template() -> None:
    template = review_template([run("x", case("a", response="fine"))])
    assert "failures: []" in template
    assert _parse_yaml(template) == {"reviewer": "", "failures": []}


NASTY = [
    "a: b\n---\n- c\n... # d",
    "\u2028\u2029\x85\r\n\t\x0b\x0c end",
    "\x00\x07\x1b\x7f\x9f\ufeff\ufffe",  # a lone surrogate: see the random test
    "'\"`{[&*!|>%@ ",
    "null",
    "123",
    "\xe9 \xfc \u6f22\u5b57 \U0001f600 \u202e",
    "verdict: confirmed\n  verdict: confirmed",
]


@pytest.mark.parametrize("text", NASTY)
def test_template_text_from_runs_cannot_change_the_yaml(text: str) -> None:
    flagged = replace(
        case(text, "fail", scores={IF: 1}, response=text), failed_checks=(f"{text}: {text}",)
    )
    template = review_template([run(text, flagged)])
    template.encode("utf-8")  # no lone surrogate left
    raw = _parse_yaml(fill(template, "confirmed"))
    assert raw["failures"] == [  # type: ignore[index]
        {"run": text, "case": text, "answer": answer_id(text), "verdict": "confirmed", "note": ""}
    ]
    review = Review.model_validate(raw)
    assert rows(failure_tables([run(text, flagged)], review)[0])[0][:2] == [text, text]
    # Kept verdicts are YAML values too: the reviewer and the note go through safe_dump.
    entry = review.failures[0].model_copy(update={"note": text})
    review = review.model_copy(update={"reviewer": f"A{text}Z", "failures": [entry]})
    assert Review.model_validate(_parse_yaml(review_template([run(text, flagged)], review))) == (
        review
    )


def test_template_comments_are_one_line_of_printable_text() -> None:
    rng = random.Random(6)
    for _ in range(200):
        text = "".join(chr(rng.randrange(0x110000)) for _ in range(rng.randrange(1, 40)))
        template = review_template([run("r", case("a", "fail", response=text))])
        entry = {"run": "r", "case": "a", "answer": answer_id(text), "verdict": "rejected"}
        # Nothing in the answer added a key or an entry.
        assert _parse_yaml(fill(template, "rejected")) == {
            "reviewer": "Ahmad",
            "failures": [{**entry, "note": ""}],
        }
        answer = next(line for line in template.split("\n") if line.startswith("#   answer: "))
        assert answer.isprintable()
    long = review_template([run("r", case("a", "fail", response="x" * 400))])
    assert f"#   answer: {'x' * 300}…\n" in long
