"""Reports over one suite and one or more runs, and the diff between two runs.

A *run* is what ``evalkit run`` or ``evalkit judge`` wrote: a run directory,
or the ``responses.jsonl`` / ``judgments.jsonl`` in it (any responses JSONL
works too). :func:`load_run` reads one into a :class:`RunView`, one
:class:`CaseView` per case; :func:`diff_runs` sets two runs side by side,
case by case; :func:`build_report` turns runs into the tables that both
:func:`render_markdown` and :func:`render_html` print, so the two formats
can't disagree.

For a judge run the check verdicts are the ones the judge saw (from its
records). The responses it judged are read from the path in its manifest when
that file is still there and unchanged (same digest); they add the response
text and the failed checks' messages to the HTML report and let a diff say
how many responses changed.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from evalkit import __version__
from evalkit.agreement import LabelsError, read_judgments
from evalkit.checks import Status
from evalkit.evaluate import ResponsesError, check_case, load_responses
from evalkit.files import NotUtf8Error, read_utf8
from evalkit.judge.core import JudgeRecord, JudgeSummary, responses_digest
from evalkit.runner import suite_digest
from evalkit.schema import Dimension, Suite, _format_validation_error, _parse_yaml
from evalkit.taxonomy import CHECKABLE, FailureMode

__all__ = [
    "CaseChange",
    "CaseView",
    "Report",
    "Review",
    "ReviewEntry",
    "ReviewError",
    "RunDiff",
    "RunError",
    "RunView",
    "answer_id",
    "build_report",
    "case_views",
    "default_name",
    "diff_runs",
    "diff_tables",
    "failure_tables",
    "is_flagged",
    "load_review",
    "load_run",
    "load_runs",
    "render_html",
    "render_markdown",
    "review_template",
    "scorecard",
]

DIM_SHORT = {
    Dimension.INSTRUCTION_FOLLOWING: "IF",
    Dimension.REASONING_QUALITY: "RQ",
    Dimension.FAITHFULNESS: "FA",
    Dimension.HELPFULNESS: "HE",
}
RunKind = Literal["responses", "judgments"]


class RunError(ValueError):
    """A run can't be read. The message is user-facing."""


def default_name(path: Path) -> str:
    """A run log is ``runs/<run_id>/<log>.jsonl``: name it after the run."""
    if path.name in {"responses.jsonl", "judgments.jsonl"}:
        name = path.parent.name
        # "responses.jsonl" or "../responses.jsonl": the path itself doesn't say the run.
        return name if name not in {"", ".."} else path.resolve().parent.name or path.stem
    return path.stem


# ---------------------------------------------------------------- reading runs


@dataclass(frozen=True)
class CaseView:
    """One case in one run: the checks' verdict and, in a judge run, the judge's."""

    id: str
    language: str
    status: Status
    check_modes: tuple[FailureMode, ...]
    failed_checks: tuple[str, ...] | None = None
    """``check: message`` per failed check; ``None`` when the response isn't at hand."""
    response: str | None = None
    record: JudgeRecord | None = None

    @property
    def judged(self) -> bool:
        return self.record is not None and self.record.ok

    @property
    def scores(self) -> dict[Dimension, int]:
        return self.record.scores if self.record is not None else {}

    @property
    def failure_modes(self) -> list[FailureMode]:
        """The modes that count: the checks', then the judge's for modes no check decides."""
        return self.record.failure_modes if self.record is not None else list(self.check_modes)

    @property
    def judge_only(self) -> list[FailureMode]:
        """Checkable modes the judge named that no check raised. They don't count."""
        if self.record is None:
            return []
        named = self.record.judge_failure_modes
        return [m for m in named if m in CHECKABLE and m not in self.check_modes]


@dataclass
class RunView:
    """One run of a suite, case by case, in suite order."""

    name: str
    source: str
    kind: RunKind
    cases: list[CaseView]
    missing: list[str] = field(default_factory=list)
    """Suite cases the run has nothing for."""
    unknown: list[str] = field(default_factory=list)
    """Ids in the run that match no case of the suite."""
    model: str | None = None
    """The ``provider:model`` that wrote the responses, when a manifest says so."""
    judge: str | None = None
    judge_prompt_version: str | None = None
    notes: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # shortcut: indexed once, so `cases` must not change after creation (nothing here
        # changes it); rebuild the index in get() if a caller ever needs to.
        self._by_id = {c.id: c for c in self.cases}

    def get(self, case_id: str) -> CaseView | None:
        return self._by_id.get(case_id)

    def pass_rate(self, language: str | None = None) -> tuple[int, int]:
        """(cases that passed every check, cases graded); skipped cases aren't graded."""
        return _pass_rate([c for c in self.cases if language in (None, c.language)])

    def summary(self) -> JudgeSummary | None:
        """The judge's aggregates (the numbers ``evalkit judge`` prints), for a judge run."""
        if self.kind != "judgments":
            return None
        return JudgeSummary(records=[c.record for c in self.cases if c.record is not None])

    def mode_counts(self) -> Counter[FailureMode]:
        return Counter(m for c in self.cases for m in c.failure_modes)

    def judge_only_counts(self) -> Counter[FailureMode]:
        return Counter(m for c in self.cases for m in c.judge_only)


def _pass_rate(cases: Sequence[CaseView]) -> tuple[int, int]:
    statuses = Counter(c.status for c in cases)
    return statuses[Status.PASS], statuses[Status.PASS] + statuses[Status.FAIL]


def _manifest(path: Path) -> dict[str, Any]:
    """A run's manifest.json, or ``{}`` if there is none (a plain JSONL file)."""
    try:
        data = json.loads(read_utf8(path))
    except (OSError, NotUtf8Error, ValueError, RecursionError):  # ValueError: bad JSON too
        return {}
    return data if isinstance(data, dict) else {}


def _get(data: Any, *keys: str) -> str | None:
    """``data[k1][k2]...`` if it is a string, else ``None``."""
    for key in keys:
        data = data.get(key) if isinstance(data, dict) else None
    return data if isinstance(data, str) else None


def _log_file(path: Path) -> Path:
    try:  # is_dir()/is_file() raise PermissionError on a directory you can't list
        if not path.is_dir():
            return path
        for name in ("judgments.jsonl", "responses.jsonl"):
            if (path / name).is_file():
                return path / name
    except OSError as exc:
        raise RunError(f"{path}: {exc}") from exc
    raise RunError(f"{path}: no judgments.jsonl or responses.jsonl in this directory")


def _is_judgments(path: Path) -> bool:
    """By the first record: a judge record has ``check_status``, a line of
    responses doesn't. An empty file goes by its name."""
    try:
        text = read_utf8(path)
    except (OSError, NotUtf8Error) as exc:
        raise RunError(f"{path}: {exc}") from exc
    first = next((line for line in text.split("\n") if line.strip()), None)
    if first is None:
        return path.name == "judgments.jsonl"
    try:
        obj = json.loads(first)
    except (ValueError, RecursionError):
        return False  # load_responses reports the line
    return isinstance(obj, dict) and "check_status" in obj


def case_views(
    suite: Suite,
    responses: Mapping[str, str],
    records: Mapping[str, JudgeRecord] | None = None,
) -> list[CaseView]:
    """One :class:`CaseView` per case of ``suite`` the run has, in suite order.

    A responses run (no ``records``) has the cases with a response, checked
    here. A judge run has the judged cases, with the check verdict from each
    record, the one the judge saw; ``responses`` adds the text and the failed
    checks' messages where it has them.
    """
    out = []
    for case in suite.cases:
        if case.id not in (responses if records is None else records):
            continue
        record = None if records is None else records[case.id]
        response = responses.get(case.id)
        report = None if response is None else check_case(case, response)
        failed = (
            None if report is None else tuple(f"{r.check}: {r.message}" for r in report.failures)
        )
        if record is not None:
            status, modes = record.check_status, tuple(record.check_failure_modes)
        else:
            assert report is not None  # a responses run has every response
            status, modes = report.status, tuple(report.failure_modes)
        out.append(CaseView(case.id, case.language, status, modes, failed, response, record))
    return out


def _judged_responses(
    manifest: dict[str, Any], notes: list[str]
) -> tuple[Path | None, dict[str, str]]:
    """The file a judge run judged and its responses, if it is still the same file."""
    where = _get(manifest, "responses", "path")
    if where is None:
        return None, {}
    path = Path(where)
    try:
        if not path.is_file():  # a device name ("CON") would wait for console input
            raise ResponsesError(where)
        responses = load_responses(path)
    # OSError: is_file() itself on 3.11-3.13 (access denied); ValueError: a path no OS
    # accepts ("a\0b").
    except (OSError, ResponsesError, ValueError):
        notes.append(f"the judged responses ({where}) can't be read from here")
        return path, {}
    if responses_digest(responses) != _get(manifest, "responses", "digest"):
        notes.append(f"the judged responses ({where}) changed after they were judged")
        return path, {}
    return path, responses


def load_run(path: Path, suite: Suite, *, name: str | None = None) -> RunView:
    """Read a run directory, or a responses or judgments file, as a run of ``suite``.

    Raises :class:`RunError` if it can't be read.
    """
    log = _log_file(path)
    manifest = _manifest(log.parent / "manifest.json")
    notes: list[str] = []
    stale = _get(manifest, "suite", "digest") not in (None, suite_digest(suite))
    if stale:
        notes.append("made with a different version of the suite (its digest differs)")
    status = _get(manifest, "status")
    if status in {"running", "interrupted", "crashed"}:
        notes.append(f"the run didn't finish (its manifest says {status!r}): cases may be missing")
    if _is_judgments(log):
        try:
            records = read_judgments(log)
        except LabelsError as exc:
            raise RunError(str(exc)) from exc
        samples = sorted({r.sample for r in records})
        if len(samples) > 1:
            notes.append(f"{len(samples)} samples per case; this report uses sample {samples[0]}")
        found = {r.id: r for r in records if r.sample == samples[0]}
        responses_path, responses = _judged_responses(manifest, notes)
        if responses_path is not None and not responses:
            notes.append("so the HTML report has no response text or failed-check messages")
        cases = case_views(suite, responses, found)
        if stale and responses:
            # Its verdicts are the old suite's; this suite's messages could contradict them.
            cases = [replace(c, failed_checks=None) for c in cases]
            notes.append("its check verdicts are that version's, so their messages are left out")
        ids = set(found)
        kind: RunKind = "judgments"
        judge = _get(manifest, "judge", "spec") or records[0].judge
        named_after = responses_path or log
        # The judged file's own run manifest names the model that wrote it.
        model = _get(_manifest(named_after.parent / "manifest.json"), "provider", "spec")
    else:
        try:
            responses = load_responses(log)
        except ResponsesError as exc:
            raise RunError(str(exc)) from exc
        cases = case_views(suite, responses)
        ids = set(responses)
        kind = "responses"
        judge = None
        named_after = log
        model = _get(manifest, "provider", "spec")
    unknown = sorted(ids - {c.id for c in suite.cases})
    # Ids, none of them a case: another suite's run. No ids at all (an empty file,
    # every generation failed) is a run with every case missing, and the report shows it.
    if unknown and not cases:
        more = f" and {len(unknown) - 5} more" if len(unknown) > 5 else ""
        raise RunError(
            f"{path}: no case of suite {suite.name!r} in it (it has {', '.join(unknown[:5])}{more})"
        )
    if unknown:
        notes.append(f"{len(unknown)} id(s) match no case of the suite: {', '.join(unknown)}")
    return RunView(
        name=name or model or default_name(named_after),
        source=path.as_posix(),
        kind=kind,
        cases=cases,
        missing=[c.id for c in suite.cases if c.id not in ids],
        unknown=unknown,
        model=model,
        judge=judge,
        judge_prompt_version=_get(manifest, "judge_prompt_version"),
        notes=notes,
    )


def load_runs(paths: Sequence[Path], suite: Suite, names: Sequence[str] = ()) -> list[RunView]:
    """:func:`load_run` for each path; ``names`` name the first runs, in order.

    A name used twice gets `` (2)``, `` (3)``... so every run has its own column.
    """
    if len(names) > len(paths):
        raise RunError(f"{len(names)} names for {len(paths)} runs")
    runs = [
        load_run(p, suite, name=names[i] if i < len(names) else None) for i, p in enumerate(paths)
    ]
    taken: set[str] = set()
    for run in runs:
        name, n = run.name, 1
        while name in taken:  # a loop: "x (2)" may itself be taken
            n += 1
            name = f"{run.name} ({n})"
        run.name = name
        taken.add(name)
    return runs


# ---------------------------------------------------------------- diffs


@dataclass(frozen=True)
class CaseChange:
    """How one case's verdict changed from the base run to the new one."""

    id: str
    language: str
    status: tuple[Status, Status]
    scores: dict[Dimension, tuple[int, int]]
    """Dimensions scored in both runs whose score moved by at least ``min_change``."""
    added: tuple[FailureMode, ...]
    removed: tuple[FailureMode, ...]

    @property
    def worse(self) -> bool:
        """Fails its checks now and didn't, lost points, or gained a failure mode."""
        base, new = self.status
        failed_now = new is Status.FAIL and base is not Status.FAIL
        dropped = any(n < b for b, n in self.scores.values())
        return failed_now or dropped or bool(self.added)

    @property
    def better(self) -> bool:
        base, new = self.status
        fixed = base is Status.FAIL and new is not Status.FAIL
        rose = any(n > b for b, n in self.scores.values())
        return fixed or rose or bool(self.removed)


@dataclass
class RunDiff:
    """Two runs of a suite, case by case, over the cases both have."""

    base: RunView
    new: RunView
    min_change: int
    shared: list[str]
    """Case ids both runs have, in suite order."""
    changes: list[CaseChange]
    """Shared cases whose verdict changed (checks, a score, or a failure mode)."""
    lost: list[str]
    """Cases the base run has and the new one doesn't."""
    gained: list[str]
    text_changed: int | None
    """Shared cases whose response text differs; ``None`` if either run lacks the text."""
    unjudged: list[str]
    """In two judge runs, shared cases judged in one and not the other (a judge
    error): their scores and judge tags are not compared."""

    @property
    def worse(self) -> list[CaseChange]:
        return [c for c in self.changes if c.worse]

    @property
    def better(self) -> list[CaseChange]:
        return [c for c in self.changes if c.better]

    def _pairs(self) -> list[tuple[CaseView, CaseView]]:
        base, new = self.base, self.new
        return [(b, n) for i in self.shared if (b := base.get(i)) and (n := new.get(i))]

    def pass_rates(self) -> tuple[tuple[int, int], tuple[int, int]]:
        """Each run's (passed, graded) over the shared cases."""
        pairs = self._pairs()
        return _pass_rate([b for b, _ in pairs]), _pass_rate([n for _, n in pairs])

    def mean_scores(self) -> dict[Dimension, tuple[float, float, int]]:
        """Per dimension scored in both runs: (base mean, new mean, cases) over those cases."""
        out: dict[Dimension, tuple[float, float, int]] = {}
        for dim in Dimension:
            both = [
                (b.scores[dim], n.scores[dim])
                for b, n in self._pairs()
                if dim in b.scores and dim in n.scores
            ]
            if both:
                k = len(both)
                out[dim] = (sum(b for b, _ in both) / k, sum(n for _, n in both) / k, k)
        return out

    def mode_counts(self) -> dict[FailureMode, tuple[int, int]]:
        """Per failure mode either run counts on a shared case: (base, new)."""
        compared = [_compared_modes(b, n) for b, n in self._pairs()]
        base = Counter(m for b, _ in compared for m in b)
        new = Counter(m for _, n in compared for m in n)
        return {m: (base[m], new[m]) for m in FailureMode if base[m] or new[m]}

    def to_dict(self) -> dict[str, Any]:
        (bp, bg), (np_, ng) = self.pass_rates()
        return {
            "base": self.base.name,
            "new": self.new.name,
            "min_change": self.min_change,
            "shared": len(self.shared),
            "lost": self.lost,
            "gained": self.gained,
            "unjudged": self.unjudged,
            "text_changed": self.text_changed,
            "pass_rate": {"base": [bp, bg], "new": [np_, ng]},
            "mean_scores": {
                d.value: {"base": round(b, 3), "new": round(n, 3), "cases": k}
                for d, (b, n, k) in self.mean_scores().items()
            },
            "failure_modes": {
                m.value: {"base": b, "new": n} for m, (b, n) in self.mode_counts().items()
            },
            "worse": [c.id for c in self.worse],
            "better": [c.id for c in self.better],
            "changes": [
                {
                    "id": c.id,
                    "language": c.language,
                    "checks": [s.value for s in c.status],
                    "scores": {d.value: list(v) for d, v in c.scores.items()},
                    "added": [m.value for m in c.added],
                    "removed": [m.value for m in c.removed],
                }
                for c in self.changes
            ],
        }


def _compared_modes(b: CaseView, n: CaseView) -> tuple[list[FailureMode], list[FailureMode]]:
    """The modes a diff compares: every counted one where both runs judged the
    case, else only the checks' (a judge tag on one side is no change)."""
    if b.judged and n.judged:
        return b.failure_modes, n.failure_modes
    return list(b.check_modes), list(n.check_modes)


def diff_runs(base: RunView, new: RunView, *, min_change: int = 1) -> RunDiff:
    """Case by case, what changed from ``base`` to ``new``.

    Score moves smaller than ``min_change`` points are ignored. Judge scores
    and the judge's failure modes are compared only where both runs judged
    the case; otherwise only the checks' modes are.
    """
    if min_change < 1:
        raise ValueError("min_change must be at least 1")
    new_ids = {c.id for c in new.cases}
    base_ids = {c.id for c in base.cases}
    shared = [c.id for c in base.cases if c.id in new_ids]
    changes: list[CaseChange] = []
    unjudged: list[str] = []
    texts: list[bool] = []
    both_judged_runs = base.kind == new.kind == "judgments"
    for case_id in shared:
        b, n = base.get(case_id), new.get(case_id)
        assert b is not None
        assert n is not None
        if b.response is not None and n.response is not None:
            texts.append(b.response != n.response)
        b_modes, n_modes = _compared_modes(b, n)
        if b.judged and n.judged:
            scores = {
                d: (b.scores[d], n.scores[d])
                for d in Dimension
                if d in b.scores and d in n.scores and abs(n.scores[d] - b.scores[d]) >= min_change
            }
        else:
            if both_judged_runs and (b.judged or n.judged):
                unjudged.append(case_id)
            scores = {}
        added = tuple(m for m in n_modes if m not in b_modes)
        removed = tuple(m for m in b_modes if m not in n_modes)
        if b.status != n.status or scores or added or removed:
            changes.append(
                CaseChange(case_id, b.language, (b.status, n.status), scores, added, removed)
            )
    return RunDiff(
        base=base,
        new=new,
        min_change=min_change,
        shared=shared,
        changes=changes,
        lost=[c.id for c in base.cases if c.id not in new_ids],
        gained=[c.id for c in new.cases if c.id not in base_ids],
        text_changed=sum(texts) if len(texts) == len(shared) else None,
        unjudged=unjudged,
    )


# ---------------------------------------------------------------- report tables


@dataclass(frozen=True)
class Cell:
    text: str
    css: str = ""
    """A class for the HTML report: pass, fail, skip, worse, better, mixed, num."""
    anchor: str = ""
    """A case id: the HTML report links the cell to that case's details."""


@dataclass
class Table:
    heading: str
    header: list[str]
    rows: list[list[Cell]]
    level: int = 2
    intro: str = ""
    notes: list[str] = field(default_factory=list)
    quotes: list[tuple[str, str]] = field(default_factory=list)
    """(label, text) pairs, printed after the rows exactly as given, line breaks kept."""


@dataclass
class Report:
    title: str
    meta: list[str]
    tables: list[Table]
    suite: Suite
    runs: list[RunView]


def _pct(passed: int, graded: int) -> str:
    return f"{passed / graded:.1%} ({passed}/{graded})" if graded else "-"


def _mean(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def _num(n: int) -> Cell:
    return Cell(str(n), "num")


def _runs_table(runs: Sequence[RunView]) -> Table:
    # A column only when some run fills it: plain JSONL files name no model.
    show_model, show_judge = any(r.model for r in runs), any(r.judge for r in runs)
    rows = []
    for r in runs:
        row = [Cell(r.name)]
        if show_model:
            row.append(Cell(r.model or "-"))
        if show_judge:
            version = f" (prompt v{r.judge_prompt_version})" if r.judge_prompt_version else ""
            row.append(Cell(f"{r.judge}{version}" if r.judge else "-"))
        rows.append([*row, Cell(r.source), _num(len(r.cases)), _num(len(r.missing))])
    notes = [f"{r.name}: {note}" for r in runs for note in r.notes]
    header = ["Run", *["Model"] * show_model, *["Judge"] * show_judge, "Source", "Cases", "Missing"]
    return Table("Runs", header, rows, notes=notes)


def _overview(runs: Sequence[RunView], languages: list[str]) -> Table:
    judged = any(r.kind == "judgments" for r in runs)
    header = ["Run", "Checks passed", *languages]
    if judged:
        header += ["Judged", *DIM_SHORT.values()]
    rows = []
    for r in runs:
        row = [Cell(r.name), Cell(_pct(*r.pass_rate()), "num")]
        row += [Cell(_pct(*r.pass_rate(lang)), "num") for lang in languages]
        summary = r.summary()
        if summary is not None:
            means = summary.mean_scores()
            row += [Cell(f"{len(summary.judged)}/{len(r.cases)}", "num")]
            row += [Cell(_mean(means[d]), "num") for d in DIM_SHORT]
        elif judged:
            row += [Cell("-")] * (1 + len(DIM_SHORT))
        rows.append(row)
    legend = ", ".join(f"{s} = {d.value}" for d, s in DIM_SHORT.items())
    intro = (
        "Checks passed: cases that passed every deterministic check, of those graded "
        "(a case where no check applied is not graded)."
    )
    if judged:
        intro += f" Judge scores are means on a 1-5 scale: {legend}."
    return Table("Overview", header, rows, intro=intro)


def _by_language(runs: Sequence[RunView], languages: list[str]) -> Table:
    rows = []
    for r in runs:
        summary = r.summary()
        if summary is None:
            continue
        for lang in languages:
            means = summary.mean_scores(lang)
            judged = sum(1 for c in summary.judged if c.language == lang)
            rows.append(
                [Cell(r.name), Cell(lang), _num(judged)]
                + [Cell(_mean(means[d]), "num") for d in DIM_SHORT]
            )
    return Table(
        "Judge scores by language", ["Run", "Language", "Judged", *DIM_SHORT.values()], rows
    )


def _distribution(runs: Sequence[RunView]) -> Table:
    rows = []
    for r in runs:
        summary = r.summary()
        if summary is None:
            continue
        means = summary.mean_scores()
        for dim, counts in summary.score_counts().items():
            if sum(counts.values()):
                rows.append(
                    [Cell(r.name), Cell(dim.value)]
                    + [_num(counts[s]) for s in range(1, 6)]
                    + [Cell(_mean(means[dim]), "num")]
                )
    return Table(
        "Score distribution",
        ["Run", "Dimension", "1", "2", "3", "4", "5", "Mean"],
        rows,
        intro="How many judged cases got each score.",
    )


def _modes(runs: Sequence[RunView]) -> list[Table]:
    counts = [r.mode_counts() for r in runs]
    rows = [
        [Cell(m.value), Cell("checks" if m in CHECKABLE else "judge")]
        + [_num(c[m]) for c in counts]
        for m in FailureMode
    ]
    tables = [
        Table(
            "Failure modes",
            ["Failure mode", "Decided by", *(r.name for r in runs)],
            rows,
            intro="Cases tagged with each mode. The checks decide the three checkable modes "
            "and the judge the rest; a check re-tagged with fails_as in the suite counts under "
            "its new mode.",
        )
    ]
    judged = [r for r in runs if r.kind == "judgments"]
    if judged:
        over = [r.judge_only_counts() for r in judged]
        tables.append(
            Table(
                "Judge tags that don't count",
                ["Failure mode", *(r.name for r in judged)],
                [
                    [Cell(m.value)] + [_num(c[m]) for c in over]
                    for m in FailureMode
                    if m in CHECKABLE
                ],
                level=3,
                intro="Checkable modes the judge named on cases where no check raised them. "
                "Only the checks decide these modes, so the counts above leave these tags out.",
            )
        )
    return tables


# ---------------------------------------------------------------- scorecard and failures

FLAG = 3
"""A judge score this low flags an answer: in the rubric's anchors a 3 already means a clear
break ("clearly breaks one stated constraint", "one clear wrong or unsupported claim")."""


def is_flagged(r: JudgeRecord | None, at_most: int = FLAG) -> bool:
    """A usable judgment with some score of ``at_most`` or lower."""
    return r is not None and r.ok and any(s <= at_most for s in r.scores.values())


def graded(cases: Sequence[CaseView]) -> int:
    """How many of these answers have a usable judgment."""
    return sum(c.judged for c in cases)


def _n_of(n: int, total: int) -> str:
    return f"{n}/{total}" if total else "-"


def tagged_cases(
    suite: Suite, runs: Sequence[RunView], tag: str
) -> list[tuple[list[CaseView], int, int]]:
    """Per run: its answers to the cases with this tag, how many failed a check, and how
    many the judge flagged."""
    ids = {c.id for c in suite.cases if tag in c.tags}
    out = []
    for run in runs:
        cases = [c for c in run.cases if c.id in ids]
        failed = sum(c.status is Status.FAIL for c in cases)
        out.append((cases, failed, sum(is_flagged(c.record) for c in cases)))
    return out


def scorecard(
    suite: Suite,
    runs: Sequence[RunView],
    groups: Mapping[str, str],
    title: str,
    intro: str,
    dims: Mapping[Dimension, str] = DIM_SHORT,
) -> Table:
    """One row per group (a tag, shown as its label) and run: failed checks, judge flags and
    mean scores, each with its denominator. The first column is named after ``title``'s
    "by ...". The judge columns are left out when no run was judged."""
    judged = any(r.kind == "judgments" for r in runs)
    rows = []
    for tag, label in groups.items():
        for run, (cases, failed, flagged) in zip(runs, tagged_cases(suite, runs, tag), strict=True):
            checked = _pass_rate(cases)[1]  # a case no check applied to isn't graded
            row = [Cell(label), Cell(run.name), Cell(_n_of(failed, checked), "num")]
            if judged:
                row.append(Cell(_n_of(flagged, graded(cases)), "num"))
                for d in dims:
                    scores = [c.scores[d] for c in cases if c.judged and d in c.scores]
                    row.append(Cell(_mean(sum(scores) / len(scores) if scores else None), "num"))
            rows.append(row)
    header = [title.split(" by ")[-1].capitalize(), "Run", "Failed a check"]
    if judged:
        header += [f"Judge scored ≤{FLAG}", *dims.values()]
    return Table(title, header, rows, intro=intro)


def _tag_scorecard(suite: Suite, runs: Sequence[RunView]) -> list[Table]:
    tags = sorted({t for c in suite.cases for t in c.tags})
    if not tags:
        return []
    intro = (
        "Each tag of the suite's cases, per run; a case with several tags counts under each. "
        "'Failed a check': at least one deterministic check failed, of the run's answers to "
        "those cases that some check applied to."
    )
    if any(r.kind == "judgments" for r in runs):
        intro += (
            f" 'Judge scored ≤{FLAG}': at least one judge score of {FLAG} or lower, of the "
            "answers with a usable judgment; the means are over those answers too."
        )
    return [scorecard(suite, runs, {t: t for t in tags}, "Scorecard by tag", intro)]


_Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
_Name = Annotated[str, StringConstraints(min_length=1)]  # as in the runs: a template copies it


class ReviewError(ValueError):
    """A review file can't be used. The message is user-facing."""


class ReviewEntry(BaseModel):
    """A person's verdict on one answer: a failure (``confirmed``) or not one (``rejected``)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    run: _Name
    case: _Name
    answer: _Text
    """The answer id the report shows, so a verdict can't carry over to a different answer."""
    verdict: Literal["confirmed", "rejected"] | None
    """``None`` (left blank in a template): not reviewed yet, so the entry is ignored. The key
    itself is required, so a hand-written entry can't lose its verdict by accident."""
    note: str = ""


class Review(BaseModel):
    """What ``evalkit report --review`` reads: who reviewed, and their verdicts."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    reviewer: _Text
    failures: list[ReviewEntry] = Field(default_factory=list)


def load_review(path: Path) -> Review:
    """Read a review YAML file. Raises :class:`ReviewError` if it can't be read or is invalid."""
    try:
        raw = _parse_yaml(read_utf8(path))
    except (OSError, NotUtf8Error, yaml.YAMLError) as exc:
        raise ReviewError(f"{path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ReviewError(f"{path}: expected a mapping with reviewer and failures")
    try:
        return Review.model_validate(raw)
    except ValidationError as exc:
        detail = _format_validation_error(exc, raw)
        raise ReviewError(f"{path}: {exc.error_count()} validation error(s)\n{detail}") from exc


def answer_id(response: str | None) -> str:
    """A short hash of an answer's text (base32: letters and 2-7), ``-`` when the text isn't
    at hand."""
    if response is None:
        return "-"
    # shortcut: base32, so YAML reads an unquoted id as a string unless all 10 characters are
    # digits (about 1 in 20 million), which the review file then rejects loudly. surrogatepass:
    # a JSON response can hold a lone surrogate ("\ud800"), which strict UTF-8 can't encode.
    digest = hashlib.sha256(response.encode("utf-8", "surrogatepass")).digest()
    return base64.b32encode(digest).decode("ascii")[:10].lower()


def _flagged_by(c: CaseView) -> str:
    return ", ".join(
        who
        for who, hit in (("checks", c.status is Status.FAIL), ("judge", is_flagged(c.record)))
        if hit
    )


def _check_unique_names(runs: Sequence[RunView]) -> None:
    """A verdict must name one run."""
    names = [r.name for r in runs]
    if dup := next((n for i, n in enumerate(names) if n in names[:i]), None):
        raise ReviewError(f"review: two runs are named {dup!r}; name them apart with --name")


def _verdicts(
    runs: Sequence[RunView], review: Review | None
) -> tuple[dict[tuple[str, str], tuple[ReviewEntry, CaseView]], list[ReviewEntry]]:
    """The verdicts that count, by (run, case), and the ones not counted (see
    :func:`failure_tables`). Blank verdicts are skipped."""
    by_name = {r.name: r for r in runs}
    if review and review.failures:
        _check_unique_names(runs)
    verdicts: dict[tuple[str, str], tuple[ReviewEntry, CaseView]] = {}
    seen: set[tuple[str, str]] = set()
    stale = []
    for e in review.failures if review else []:
        run = by_name.get(e.run)
        if run is None:
            names = ", ".join(repr(n) for n in by_name)
            raise ReviewError(f"review: no run named {e.run!r} in this report (runs: {names})")
        case = run.get(e.case)
        if case is None and e.case not in run.missing:
            raise ReviewError(f"review: the suite has no case {e.case!r} (run {e.run!r})")
        if e.verdict is None:  # left blank: not reviewed yet
            continue
        if (e.run, e.case) in seen:
            raise ReviewError(f"review: {e.run!r} {e.case!r} has two verdicts")
        seen.add((e.run, e.case))
        if case is None or case.response is None or answer_id(case.response) != e.answer:
            stale.append(e)
        else:
            verdicts[e.run, e.case] = e, case
    return verdicts, stale


def _unreviewed(
    runs: Sequence[RunView], verdicts: Mapping[tuple[str, str], object]
) -> list[tuple[RunView, CaseView, str]]:
    """Each answer the checks or the judge flagged that has no counted verdict, and by whom."""
    return [
        (run, c, flagged)
        for run in runs
        for c in run.cases
        if (flagged := _flagged_by(c)) and (run.name, c.id) not in verdicts
    ]


def failure_tables(runs: Sequence[RunView], review: Review | None) -> list[Table]:
    """The failures a person confirmed, and the machine-flagged answers no person reviewed.

    A verdict counts only for the answer it names: if the run's answer has another id now, its
    text isn't at hand, or the run has no answer to that case, the verdict is listed as not
    counted. A blank verdict is ignored. Raises :class:`ReviewError` if a verdict names a run
    the report doesn't have, a case its suite doesn't have, or an answer twice, or if two runs
    share a name."""
    verdicts, stale = _verdicts(runs, review)
    confirmed = [
        [Cell(r), Cell(c, anchor=c), Cell(_flagged_by(case) or "neither"), Cell(e.note)]
        for (r, c), (e, case) in verdicts.items()
        if e.verdict == "confirmed"
    ]
    rejected = [
        f"{r}'s {c}" + (f" ({e.note})" if e.note else "")
        for (r, c), (e, _) in verdicts.items()
        if e.verdict == "rejected"
    ]
    if review is None:
        intro = (
            "None: no review file was given (evalkit report --review), so no person has "
            "confirmed any failure in this report."
        )
    else:
        intro = (
            f"{len(confirmed)} answer(s) {review.reviewer} read and confirmed as failures. Only "
            "these are confirmed by a person. 'Flagged by' says whether the checks or the judge "
            "flagged it too ('neither': only the reviewer did)."
        )
    notes = []
    if rejected:
        notes.append(f"Reviewed and rejected as not a failure: {'; '.join(rejected)}.")
    if stale:
        named = ", ".join(f"{e.run}'s {e.case}" for e in stale)
        notes.append(
            "Not counted, as the answer differs from the one reviewed, its text isn't at hand "
            f"or the run has no judged answer to that case: {named}."
        )
    unreviewed = [
        [Cell(run.name), Cell(c.id, anchor=c.id), Cell(answer_id(c.response)), Cell(flagged)]
        for run, c, flagged in _unreviewed(runs, verdicts)
    ]
    if unreviewed:
        later = (
            " Rows with answer id '-' can't be reviewed until the exact responses that were "
            "judged can be read."
            if any(row[2].text == "-" for row in unreviewed)
            else ""
        )
        about = (
            f"Answers that failed a check or that the judge scored {FLAG} or lower on "
            "something, with no verdict from a person. A failed check means a stated rule "
            "was broken, within the check's limits; a judge flag is a model's opinion and "
            "may be wrong. To confirm or reject one, add it to the review file with its run, "
            "case and answer id; evalkit report --review-template FILE writes such a file "
            "listing those whose text is at hand." + later
        )
    else:
        about = "None."
    unjudged = sum(c.record is not None and not c.record.ok for r in runs for c in r.cases)
    if unjudged:
        about += (
            f" {unjudged} answer(s) have no usable judgment, so only the checks could flag them."
        )
    return [
        Table(
            "Confirmed failures",
            ["Run", "Case", "Flagged by", "Reviewer's note"],
            confirmed,
            intro=intro,
            notes=notes,
        ),
        Table(
            "Unreviewed failures",
            ["Run", "Case", "Answer id", "Flagged by"],
            unreviewed,
            intro=about,
        ),
    ]


def _comment(text: str, limit: int = 300) -> str:
    """Text for one YAML comment line: runs of whitespace (line breaks too) become one space and
    other unprintable characters are escaped, so nothing in it can end the comment."""
    flat = " ".join(text.split())
    flat = flat if len(flat) <= limit else flat[:limit] + "…"
    return "".join(ch if ch.isprintable() else ascii(ch)[1:-1] for ch in flat)


def review_template(runs: Sequence[RunView], review: Review | None = None) -> str:
    """A review file for ``--review`` with one blank verdict per unreviewed failure.

    It lists what the report's *Unreviewed failures* table lists, except answers whose text
    isn't at hand (no verdict could count for them). With ``review``, its reviewer, the
    verdicts that count and the notes on blank entries are kept, so the new file can replace
    the old one; each verdict that no longer counts is shown in a comment and its answer, if
    flagged and at hand, listed again. Raises :class:`ReviewError` if two runs share a name.
    Run, case, answer id, kept verdicts and notes are written by ``yaml.safe_dump``; the answer
    and the check and judge details only go into comments, one line each (:func:`_comment`),
    so model output can't change the YAML around it."""
    _check_unique_names(runs)
    verdicts, stale = _verdicts(runs, review)
    pending = _unreviewed(runs, verdicts)
    todo = [(run, c, flagged) for run, c, flagged in pending if c.response is not None]
    kept = [e.model_dump() for e, _ in verdicts.values()]
    # A note on a blank entry stays with the answer it was written about, by its id.
    blank = [e for e in review.failures if e.verdict is None and e.note] if review else []
    listed = {(run.name, c.id, answer_id(c.response)) for run, c, _ in todo}
    notes: dict[tuple[str, str, str], str] = {}
    dropped = list(stale)
    for e in blank:  # a second note on one answer, or one not listed again, is shown instead
        key = (e.run, e.case, e.answer)
        if key in listed and key not in notes:
            notes[key] = e.note
        else:
            dropped.append(e)
    lines = [
        "# A review file for: evalkit report SUITE RUN... --review THIS_FILE (the same suite,",
        "# runs and --name options as the report it was written with). One entry per answer the",
        "# report lists as an unreviewed failure, after any verdicts kept from an earlier review",
        "# file. For each answer you read, set verdict to confirmed (it is a failure) or rejected",
        "# (it is not one); a blank verdict leaves that answer unreviewed. note is optional and",
        "# shown in the report; put it in quotes if it has a colon or a # (double any ' in it).",
        "# A file without a reviewer name is rejected.",
        "# The comments are for reading only: the checks that failed, the judge's scores and tags,",
        "# and the start of the answer on one line. The full answer is in report.html.",
    ]
    if skipped := len(pending) - len(todo):
        lines.append(f"# Left out: {skipped} flagged answer(s) whose text isn't at hand.")
    if review is None:
        lines.append("reviewer: ''  # your name")
    else:
        lines += [
            f"# Kept from the review file given: its reviewer, {len(kept)} verdict(s) and the "
            "notes on answers listed again.",
            "# Not kept, as the answer changed, isn't at hand, is gone, is no longer flagged or "
            f"already has a verdict or note: {len(dropped)} verdict(s) or note(s)"
            + (
                ", each in a comment below (run, case, answer id, verdict, note)."
                if dropped
                else "."
            ),
        ]
        lines += [
            "#   not kept: "
            + _comment(
                ", ".join(filter(None, [e.run, e.case, e.answer, e.verdict or "blank", e.note]))
            )
            for e in dropped
        ]
        lines.append(yaml.safe_dump({"reviewer": review.reviewer}, allow_unicode=True).rstrip("\n"))
    lines.append("failures:" if todo or kept else "failures: []")
    if kept:
        lines.append(yaml.safe_dump(kept, allow_unicode=True, sort_keys=False).rstrip("\n"))
    for i, (run, c, flagged) in enumerate(todo, 1):
        lines.append(f"# {i} of {len(todo)}, flagged by {flagged}")
        if c.failed_checks:
            lines.append(f"#   failed checks: {_comment('; '.join(c.failed_checks))}")
        if c.record is not None and c.record.ok:
            scores = ", ".join(f"{DIM_SHORT[d]} {s}" for d, s in c.scores.items())
            tags = ", ".join(m.value for m in c.record.judge_failure_modes) or "none"
            lines.append(f"#   judge: {scores}; tags: {tags}")
        lines.append(f"#   answer: {_comment(c.response or '')}")
        entry = {
            "run": run.name,
            "case": c.id,
            "answer": answer_id(c.response),
            "note": notes.get((run.name, c.id, answer_id(c.response)), ""),
        }
        lines.append(yaml.safe_dump([entry], allow_unicode=True, sort_keys=False).rstrip("\n"))
        lines.append("  verdict:  # confirmed or rejected")
    return "\n".join(lines) + "\n"


def _signed(value: float) -> str:
    return f"{value:+.2f}" if value else "0"


def _cases(n: int) -> str:
    return f"{n:+d} case{'' if abs(n) == 1 else 's'}" if n else "0"


_DIRECTION = {(True, False): "worse", (False, True): "better", (True, True): "mixed"}
"""CSS class of a changed case by (worse, better); neither (pass -> skip) gets none."""


def diff_tables(diff: RunDiff) -> list[Table]:
    (bp, bg), (np_, ng) = diff.pass_rates()
    rows = [
        [
            Cell("Checks passed"),
            Cell(_pct(bp, bg), "num"),
            Cell(_pct(np_, ng), "num"),
            Cell(_cases(np_ - bp), "num"),
        ]
    ]
    for dim, (b, n, k) in diff.mean_scores().items():
        rows.append(
            [
                Cell(f"{dim.value} (mean of {k})"),
                Cell(f"{b:.2f}", "num"),
                Cell(f"{n:.2f}", "num"),
                Cell(_signed(n - b), "num"),
            ]
        )
    for mode, (b, n) in diff.mode_counts().items():
        rows.append(
            [
                Cell(f"{mode.value} (cases)"),
                _num(b),
                _num(n),
                Cell(f"{n - b:+d}" if n != b else "0", "num"),
            ]
        )
    worse, better = len(diff.worse), len(diff.better)
    intro = f"{len(diff.shared)} cases in both runs: {worse} worse, {better} better"
    if diff.text_changed is not None:
        intro += f"; the response text differs on {diff.text_changed}"
    intro += "."
    notes = []
    if diff.lost:
        notes.append(f"In {diff.base.name} only: {', '.join(diff.lost)}")
    if diff.gained:
        notes.append(f"In {diff.new.name} only: {', '.join(diff.gained)}")
    if diff.unjudged:
        unjudged = ", ".join(diff.unjudged)
        notes.append(f"Judged in one run only (scores and judge tags not compared): {unjudged}")
    if diff.base.kind != diff.new.kind:
        notes.append("Only one of the two runs was judged, so only the checks are compared.")
    summary = Table(
        f"Changes: {diff.base.name} → {diff.new.name}",
        ["", diff.base.name, diff.new.name, "Change"],
        rows,
        intro=intro,
        notes=notes,
    )
    judged = any(c.scores for c in diff.changes) or bool(diff.mean_scores())
    header = (
        ["Case", "Language", "Checks"]
        + (list(DIM_SHORT.values()) if judged else [])
        + ["Failure modes"]
    )
    case_rows = []
    for c in diff.changes:
        was, now = c.status
        row = [
            Cell(c.id, _DIRECTION.get((c.worse, c.better), ""), anchor=c.id),
            Cell(c.language),
            Cell(f"{was.value} → {now.value}" if was != now else now.value, now.value),
        ]
        if judged:
            row += [
                Cell(f"{c.scores[d][0]} → {c.scores[d][1]}" if d in c.scores else "", "num")
                for d in DIM_SHORT
            ]
        modes = [f"+{m.value}" for m in c.added] + [f"-{m.value}" for m in c.removed]
        row.append(Cell(" ".join(modes)))
        case_rows.append(row)
    why = "Worse: fails its checks now and didn't, a judge score fell, or a failure mode appeared."
    if diff.min_change > 1:
        why += f" Score moves under {diff.min_change} points are ignored."
    cases = Table(
        "Cases that changed", header, case_rows, level=3, intro=why if case_rows else "None."
    )
    return [summary, cases]


def build_report(
    suite: Suite,
    runs: Sequence[RunView],
    *,
    min_change: int = 1,
    now: datetime | None = None,
    review: Review | None = None,
) -> Report:
    """The report's tables. With several runs, each later run is diffed against the first.
    ``review`` holds a person's verdicts on failures (see :func:`failure_tables`)."""
    if not runs:
        raise ValueError("a report needs at least one run")
    langs = Counter[str](c.language for c in suite.cases)
    languages = sorted(langs)
    stamp = (now or datetime.now(UTC)).strftime("%Y-%m-%d %H:%M UTC")
    meta = [
        f"Suite {suite.name} v{suite.version}: {len(suite.cases)} cases "
        f"({', '.join(f'{n} {lang}' for lang, n in sorted(langs.items()))}), "
        f"digest {suite_digest(suite)}.",
        f"Made with llm-evalkit {__version__} on {stamp}.",
    ]
    if len(runs) > 1:
        meta.append(f"Changes are against the first run, {runs[0].name}.")
    tables = [_runs_table(runs), _overview(runs, languages), *_tag_scorecard(suite, runs)]
    if any(r.kind == "judgments" for r in runs):
        tables += [_by_language(runs, languages), _distribution(runs)]
    tables += _modes(runs)
    tables += failure_tables(runs, review)
    for new in runs[1:]:
        tables += diff_tables(diff_runs(runs[0], new, min_change=min_change))
    return Report(f"Evaluation report: {suite.name}", meta, tables, suite, list(runs))


# ---------------------------------------------------------------- rendering


def _md(text: object) -> str:
    """Text for a Markdown heading or table cell. It may be model output, so nothing in it may
    break the table or become HTML, a link, an image or formatting."""
    # Links, images, code, emphasis, strikethrough, math, entities, mail links, and an
    # underscore that isn't inside a word ("_u_" and "__u__" are emphasis, "a_b" isn't).
    safe = re.sub(r"[\\|`*!\[\]&@~$]|(?<![^\W_])_|_(?![^\W_])", r"\\\g<0>", str(text).strip())
    # A heading drops a "#" at its end.
    safe = re.sub(r"#+$", r"\\\g<0>", safe)
    # Autolinks: "://" and "www.". (A mail address may still be linked; it's harmless.)
    safe = safe.replace("<", "&lt;").replace("://", "\\://")
    safe = re.sub(r"(?i)(?<![^\W_])(www)\.", r"\1\\.", safe)
    return safe.replace("\r", " ").replace("\n", " ")


_MARKER = re.compile(r"#{1,6}(?=\s|$)|[+-](?=\s|$)|-[-\s]*$|>|\d{1,9}[.)](?=\s|$)")
"""What opens a block at the start of a line: a heading, a list, a rule, a quote, a number."""


def _md_line(text: object) -> str:
    """:func:`_md` for a line of its own (a paragraph, a list item), where a leading marker
    would open a heading, a list, a quote or a rule."""
    safe = _md(text)
    marker = re.match(_MARKER, safe)
    if marker:
        at = marker.end() - 1 if marker[0][0].isdigit() else 0
        safe = safe[:at] + "\\" + safe[at:]
    return safe


def _md_quote(text: str) -> str:
    """A Markdown block quote that shows the text as it is: every character, line and space."""

    def line(raw: str) -> str:
        # ASCII punctuation may always be backslash-escaped; unescaped, it could be formatting.
        escaped = re.sub(r"[!-/:-@\[-`{-~]", r"\\\g<0>", raw.expandtabs(4))
        # Leading whitespace of any kind, or a run of spaces, would vanish. (A control character
        # has no safe entity and stays raw.)
        spaced = re.sub(
            r"^\s+|  +",
            lambda m: "".join(
                "&nbsp;" if c == " " else f"&#{ord(c)};" if ord(c) >= 0xA0 else c for c in m[0]
            ),
            escaped,
        )
        return spaced.rstrip() or "&nbsp;"

    if not text:
        return ">"
    # A backslash at the end of a line keeps the line break.
    lines = [line(raw) for raw in re.split(r"\r\n|\r|\n", text)]
    return "\n".join(f"> {shown}" for shown in "\\\n".join(lines).split("\n"))


def _environment() -> Any:
    import jinja2  # here, not at the top: `evalkit --help` shouldn't pay for it

    env = jinja2.Environment(
        loader=jinja2.PackageLoader("evalkit", "templates"),
        autoescape=jinja2.select_autoescape(["html"]),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["md"] = _md
    env.filters["md_line"] = _md_line
    env.filters["md_quote"] = _md_quote
    return env


def render_markdown(report: Report) -> str:
    return str(_environment().get_template("report.md").render(report=report))


def render_html(report: Report) -> str:
    """A single self-contained HTML file: inline CSS, no scripts, nothing fetched."""
    return str(
        _environment()
        .get_template("report.html")
        .render(report=report, dims=list(DIM_SHORT.items()))
    )
