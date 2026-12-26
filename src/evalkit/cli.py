"""Command-line interface.

``evalkit validate | check | run | judge | consistency | pairwise | agree |
labels | report | compare | list-checks | taxonomy``.

Exit codes: 0 = success; 1 = a suite/responses/labels/run file is invalid,
a provider can't be set up, a case got no response (``run``) or no judgment
(``judge``, ``consistency``, ``pairwise``, which also fail if nothing matches
a case), ``agree`` found no case rated in both files, ``compare`` found no
case in both runs, or (with ``--strict``) at least one case failed its
checks or, for ``check``, had no response, or a response matched no case,
or, for ``compare``, a case got worse or went missing; 130 = interrupted.
Typer itself uses 2 for bad usage.
"""

from __future__ import annotations

import asyncio
import io
import json
import sys
from collections import Counter
from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Annotated, Any, TypeVar

import typer
from rich.console import Console
from rich.markup import escape
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table

from evalkit import __version__
from evalkit.agreement import (
    AgreementReport,
    ConsistencyReport,
    LabelsError,
    NoSuchSampleError,
    compare,
    load_ratings,
    write_label_sheet,
)
from evalkit.agreement import consistency as consistency_report
from evalkit.cache import ResponseCache
from evalkit.checks import CHECK_TYPES, Status
from evalkit.evaluate import CheckSummary, ResponsesError, check_case, check_suite, load_responses
from evalkit.files import write_text_atomic
from evalkit.judge import (
    DEFAULT_MAX_RESPONSE_CHARS,
    Judge,
    JudgeRecord,
    JudgeResult,
    build_judge_prompt,
    judge_suite,
)
from evalkit.judge.pairwise import PairRecord, PairwiseResult, build_pairwise_prompt, judge_pairs
from evalkit.providers import (
    GenerationParams,
    MockProvider,
    Provider,
    ProviderConfigError,
    ProviderError,
    make_provider,
    parse_spec,
)
from evalkit.report import DIM_SHORT as _DIM_SHORT
from evalkit.report import (
    ReviewError,
    RunError,
    RunView,
    build_report,
    default_name,
    diff_runs,
    diff_tables,
    load_review,
    load_runs,
    render_html,
    render_markdown,
    review_template,
)
from evalkit.report import Table as ReportTable
from evalkit.runner import (
    RetryPolicy,
    RunRecord,
    RunResult,
    check_run_id,
    make_run_id,
    run_suite,
)
from evalkit.schema import Dimension, EvalCase, Suite, SuiteError, load_suite
from evalkit.taxonomy import CHECKABLE, DESCRIPTIONS, FailureMode

_T = TypeVar("_T")

app = typer.Typer(
    name="evalkit",
    help="Bilingual (EN/ID) LLM evaluation harness.",
    no_args_is_help=True,
    add_completion=False,
)
# soft_wrap: long lines (error messages, paths) are not hard-wrapped at the
# terminal width, so they stay greppable and copy-pasteable. emoji=False:
# markup escaping doesn't cover emoji codes, so "ollama:m:latest" printed as
# "ollamaⓂlatest".
console = Console(soft_wrap=True, emoji=False)
err_console = Console(stderr=True, soft_wrap=True, emoji=False)

_STATUS_STYLE = {Status.PASS: "green", Status.FAIL: "red", Status.SKIP: "yellow"}

SuitePath = Annotated[
    Path, typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML file.")
]
ResponsesPath = Annotated[
    Path,
    typer.Argument(
        exists=True,
        dir_okay=False,
        readable=True,
        help='JSONL with one {"id": ..., "response": ...} per line (a run log works).',
    ),
]

# Options shared by `run` and `judge`.
Temperature = Annotated[
    float | None,
    typer.Option(
        min=0.0, max=2.0, help="Sampling temperature. Default: 0 where the provider accepts it."
    ),
]
Seed = Annotated[
    int | None, typer.Option(help="Sampling seed. Default: 0 where the provider accepts it.")
]
Concurrency = Annotated[
    int, typer.Option("--concurrency", "-c", min=1, help="Requests in flight at once.")
]
Retries = Annotated[int, typer.Option(min=0, help="Retries per request for transient errors.")]
Timeout = Annotated[float, typer.Option(min=1.0, help="Seconds per request.")]
BaseUrl = Annotated[
    str | None,
    typer.Option(help="Server URL; overrides OLLAMA_HOST / OPENAI_BASE_URL / ANTHROPIC_BASE_URL."),
]
CacheDir = Annotated[Path, typer.Option(help="Response cache directory.")]
NoCache = Annotated[bool, typer.Option("--no-cache", help="Neither read nor write the cache.")]
OutDir = Annotated[Path, typer.Option(help="Directory for run logs.")]


def _plain_run_id(value: str | None) -> str | None:
    try:
        return None if value is None else check_run_id(value)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from None


RunId = Annotated[
    str | None,
    typer.Option(callback=_plain_run_id, help="Run directory name. Default: time + model."),
]
CaseIds = Annotated[
    list[str] | None, typer.Option("--case", help="Only this case id (repeatable).")
]
AsJson = Annotated[bool, typer.Option("--json", help="Print JSON instead of tables.")]

# Options shared by `judge`, `consistency` and `pairwise`.
JudgeSpec = Annotated[
    str,
    typer.Option(
        "--judge",
        "-j",
        help="The judge model: mock | ollama:MODEL | openai:MODEL | anthropic:MODEL.",
    ),
]
NoChecks = Annotated[
    bool,
    typer.Option("--no-checks", help="Don't show the judge the deterministic check results."),
]
Isolate = Annotated[
    bool,
    typer.Option(
        "--isolate",
        help="Send a throwaway request before each request, so a local server's reply "
        "doesn't depend on the case sent before it. Needs --concurrency 1; on Ollama, also "
        "start the server with LLAMA_ARG_CACHE_RAM=0 (see the README).",
    ),
]
JudgeIsolate = Annotated[
    bool | None,
    typer.Option(
        "--isolate/--no-isolate",
        help="Send a throwaway request before each judge request, so a local server's reply "
        "doesn't depend on the request before it. Sends one request at a time (--concurrency "
        "above 1 is an error); on Ollama, also start the server with LLAMA_ARG_CACHE_RAM=0 "
        "(see the README). Default: on for an ollama: judge, off for any other.",
        show_default=False,
    ),
]
JudgeConcurrency = Annotated[
    int | None,
    typer.Option(
        "--concurrency",
        "-c",
        min=1,
        help="Requests in flight at once. Default: 1 when judging is isolated, else 4.",
        show_default=False,
    ),
]
MaxReasks = Annotated[
    int, typer.Option(min=0, help="Times to re-ask the judge after an unusable reply.")
]
JudgeMaxTokens = Annotated[
    int | None,
    typer.Option(min=1, help="Token limit per judge reply. Default: the provider's."),
]
MaxResponseChars = Annotated[
    int,
    typer.Option(
        min=0,
        help="Show the judge at most this many characters of each response "
        "(0 = no limit). The checks always see all of it.",
    ),
]


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"evalkit {__version__}")
        raise typer.Exit


def _never_crash_on_output() -> None:
    """Keep each stream's encoding, but escape what it can't encode.

    On Windows a redirected stream uses the ANSI code page (cp1252), so
    ``evalkit check ... > out.txt`` crashed on the first response quoting
    "→", an emoji or CJK text. Switching the stream to UTF-8 is no fix:
    Windows PowerShell 5.1 decodes a program's output with the OEM code page,
    so Rich's box drawing came out garbled. So the encoding stays (Rich then
    draws ASCII boxes), and characters it can't hold are written as
    ``\\u2192``-style escapes. ``--json`` escapes non-ASCII itself on such a
    stream, so JSON output stays exact. Terminals are unaffected: Python
    writes to the Windows console as UTF-16.

    Windows gives a redirected stdout ``errors="surrogateescape"``, which still
    raises on a character like "→", so every handler that can raise is
    replaced, not only "strict".
    """
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and stream.errors not in _NON_RAISING:
            stream.reconfigure(errors="backslashreplace")


_NON_RAISING = frozenset(
    {"backslashreplace", "replace", "ignore", "xmlcharrefreplace", "namereplace"}
)


def _stdout_is_utf8() -> bool:
    encoding = getattr(sys.stdout, "encoding", None) or ""
    return encoding.lower().replace("_", "-") in {"utf-8", "utf8"}


def _dumps(payload: Any) -> str:
    """JSON for stdout: readable on a UTF-8 stream, pure ASCII on any other."""
    return json.dumps(payload, ensure_ascii=not _stdout_is_utf8(), indent=2)


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """Bilingual (EN/ID) LLM evaluation harness."""
    _never_crash_on_output()


def _load_or_exit(path: Path) -> Suite:
    try:
        return load_suite(path)
    except SuiteError as exc:
        err_console.print(f"[red]error:[/] {escape(str(exc))}")
        raise typer.Exit(1) from exc


@app.command()
def validate(
    suites: Annotated[
        list[Path],
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML file(s)."),
    ],
) -> None:
    """Validate suite files and print a summary of each."""
    failed = False
    for path in suites:
        try:
            suite = load_suite(path)
        except SuiteError as exc:
            err_console.print(f"[red]invalid[/] {escape(str(exc))}")
            failed = True
            continue
        langs = Counter(c.language for c in suite.cases)
        checks = Counter(c.type for case in suite.cases for c in case.effective_constraints())
        tags = Counter(t for case in suite.cases for t in case.tags)
        console.print(
            f"[green]valid[/] {escape(str(path))}: suite [bold]{escape(suite.name)}[/] "
            f"v{escape(suite.version)}, {len(suite.cases)} cases "
            f"({', '.join(f'{n} {lang}' for lang, n in sorted(langs.items()))})"
        )
        console.print("  checks: " + ", ".join(f"{t} ({n})" for t, n in sorted(checks.items())))
        if tags:
            shown_tags = ", ".join(f"{t} ({n})" for t, n in tags.most_common())
            console.print("  tags:   " + escape(shown_tags))
    if failed:
        raise typer.Exit(1)


def _summary_payload(summary: CheckSummary) -> dict[str, Any]:
    by_language = summary.pass_rate_by_language()
    return {
        "pass_rate": round(summary.pass_rate, 4) if by_language else None,  # null: none graded
        "pass_rate_by_language": {k: round(v, 4) for k, v in by_language.items()},
        "counts": {s.value: summary.counts[s] for s in Status},
        "by_check": {
            check: {s.value: c[s] for s in Status} for check, c in summary.by_check().items()
        },
        "failure_modes": {m.value: n for m, n in summary.failure_modes().most_common()},
        "missing": summary.missing,
        "unknown": summary.unknown,
        "cases": [r.model_dump(mode="json") for r in summary.reports],
    }


def _summary_json(summary: CheckSummary) -> str:
    return _dumps(_summary_payload(summary))


def _print_summary(summary: CheckSummary, *, verbose: bool) -> None:
    table = Table(title="Deterministic checks", show_lines=False)
    table.add_column("case")
    table.add_column("lang")
    table.add_column("status")
    table.add_column("details", overflow="fold")
    for report in summary.reports:
        shown = report.results if verbose else report.failures
        details = "\n".join(
            f"[{_STATUS_STYLE[r.status]}]{r.check}[/]: {escape(r.message)}" for r in shown
        )
        style = _STATUS_STYLE[report.status]
        table.add_row(report.case_id, report.language, f"[{style}]{report.status}[/]", details)
    console.print(table)

    counts = summary.counts
    by_lang = ", ".join(f"{k} {v:.0%}" for k, v in summary.pass_rate_by_language().items())
    rate = f"{summary.pass_rate:.0%} ({by_lang})" if by_lang else "-"
    console.print(
        f"cases: {counts[Status.PASS]} pass, {counts[Status.FAIL]} fail, "
        f"{counts[Status.SKIP]} skip; pass rate {rate}"
    )
    modes = summary.failure_modes()
    if modes:
        console.print(
            "failure modes: " + ", ".join(f"{m.value} ({n})" for m, n in modes.most_common())
        )
    if summary.missing:
        console.print(f"[yellow]no response for:[/] {escape(', '.join(summary.missing))}")
    if summary.unknown:
        unknown = escape(", ".join(summary.unknown))
        console.print(f"[yellow]responses with no matching case:[/] {unknown}")


@app.command()
def check(
    suite_path: SuitePath,
    responses_path: Annotated[
        Path,
        typer.Argument(
            exists=True,
            dir_okay=False,
            readable=True,
            help='JSONL with one {"id": ..., "response": ...} per line.',
        ),
    ],
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON instead of a table.")] = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Show passing checks too.")
    ] = False,
    strict: Annotated[
        bool,
        typer.Option(
            "--strict",
            help="Exit with code 1 if any case fails or has no response, "
            "or a response matches no case.",
        ),
    ] = False,
) -> None:
    """Run the suite's deterministic checks on a file of responses."""
    suite = _load_or_exit(suite_path)
    try:
        responses = load_responses(responses_path)
    except ResponsesError as exc:
        err_console.print(f"[red]error:[/] {escape(str(exc))}")
        raise typer.Exit(1) from exc

    summary = check_suite(suite, responses)
    if as_json:
        typer.echo(_summary_json(summary))
    else:
        _print_summary(summary, verbose=verbose)
    # As a CI gate, "nothing failed" must not pass when the responses file was
    # the wrong one or incomplete: an ungraded case is not a passing case.
    if strict and (summary.counts[Status.FAIL] or summary.missing or summary.unknown):
        raise typer.Exit(1)


def _exit_error(message: str, code: int = 1) -> typer.Exit:
    err_console.print(f"[red]error:[/] {escape(message)}")
    return typer.Exit(code)


def _selected_or_exit(suite: Suite, suite_path: Path, case: list[str] | None) -> list[EvalCase]:
    unknown = sorted(set(case or []) - {c.id for c in suite.cases})
    if unknown:
        raise _exit_error(f"no such case id(s) in {suite_path}: {', '.join(unknown)}")
    return [c for c in suite.cases if not case or c.id in case]


def _judge_isolation(
    spec: str, isolate: bool | None, concurrency: int | None
) -> tuple[bool, int, bool]:
    """``--isolate/--no-isolate`` and ``-c`` for a judge command, defaults filled in,
    and whether the isolate value came from the default (neither flag passed).

    Unset, ``--isolate`` is on for an Ollama judge (its replies depend on the request
    before them, see the README's judge-order and isolate-live results) and off for
    any other; an isolated judge sends one request at a time, otherwise 4.
    """
    from_default = isolate is None
    if isolate is None:
        isolate = spec.strip().partition(":")[0].lower() == "ollama"
        if isolate:
            if concurrency not in (None, 1):
                raise _exit_error(
                    f"--concurrency {concurrency}: an Ollama judge is isolated by default, "
                    "one request at a time; pass --no-isolate to send several at once "
                    "(each reply may then depend on the requests before it)"
                )
            err_console.print(
                "[yellow]note:[/] Ollama judge, so judging is isolated by default "
                "(a throwaway request before each, one at a time); --no-isolate turns it off"
            )
    if isolate and concurrency not in (None, 1):
        raise _exit_error("--isolate needs --concurrency 1")
    return isolate, concurrency or (1 if isolate else 4), from_default


def _params_for(
    provider: Provider, *, temperature: float | None, seed: int | None, max_tokens: int | None
) -> GenerationParams:
    """Deterministic by default, but only where the provider takes the setting,
    so the Anthropic provider is not "told" about settings nobody asked for."""
    accepts = provider.supported_params
    if temperature is None and "temperature" in accepts:
        temperature = 0.0
    if seed is None and "seed" in accepts:
        seed = 0
    params = GenerationParams(temperature=temperature, seed=seed, max_tokens=max_tokens)
    ignored = provider.ignored_params(params)
    if ignored:
        err_console.print(
            f"[yellow]note:[/] {provider.name} does not accept {', '.join(ignored)}; "
            "those settings are not sent"
        )
    return params


def _progress() -> Progress:
    return Progress(
        TextColumn("{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=err_console,
        transient=True,
        disable=not err_console.is_terminal,
    )


def _run_async(main: Callable[[], Coroutine[Any, Any, _T]], progress: Progress, *, what: str) -> _T:
    """Run ``main`` with a progress bar; turn provider errors and Ctrl-C into exits."""
    try:
        with progress:
            return asyncio.run(main())
    except ProviderError as exc:
        raise _exit_error(str(exc)) from exc
    except OSError as exc:  # the run directory can't be made or written
        raise _exit_error(f"cannot write the run log: {exc}") from exc
    except KeyboardInterrupt as exc:
        err_console.print(
            f"[yellow]interrupted.[/] Completed {what} are in the run log and the cache; "
            "run the same command again to continue."
        )
        raise typer.Exit(130) from exc


def _build_provider(
    spec: str, *, suite: Suite, mock_responses: Path | None, timeout: float, base_url: str | None
) -> Provider:
    try:
        if mock_responses is None:
            return make_provider(spec, timeout=timeout, base_url=base_url)
        name, model = parse_spec(spec)
        if name != "mock":
            raise ProviderConfigError("--mock-responses only works with --provider mock")
        return MockProvider.for_suite(suite, load_responses(mock_responses), model=model)
    except (ProviderConfigError, ResponsesError) as exc:
        raise _exit_error(str(exc)) from exc


def _print_run(result: RunResult, provider: Provider) -> None:
    c = result.counts()
    console.print(
        f"run [bold]{escape(result.run_id)}[/] ({escape(provider.spec)}): "
        f"{c['cases']} cases in {result.duration_s:.1f} s"
    )
    console.print(
        f"  {c['generated']} generated, {c['cached']} from cache, {c['errors']} failed; "
        f"{c['input_tokens']} input / {c['output_tokens']} output tokens"
    )
    if result.truncated:
        console.print(
            f"[yellow]hit the token limit (may fail checks for that reason):[/] "
            f"{escape(', '.join(result.truncated))}"
        )
    if result.refused:
        console.print(f"[yellow]refused:[/] {escape(', '.join(result.refused))}")
    for warning in result.warnings:
        err_console.print(f"[yellow]warning:[/] {escape(warning)}")
    for record in result.errors:
        err_console.print(f"[red]failed[/] {escape(record.id)}: {escape(record.error or '')}")
    if result.run_dir is not None:
        console.print(f"log: {escape(str(result.run_dir / 'responses.jsonl'))}")


@app.command()
def run(
    suite_path: SuitePath,
    provider_spec: Annotated[
        str,
        typer.Option(
            "--provider",
            "-p",
            help="mock | ollama:MODEL | openai:MODEL | anthropic:MODEL (e.g. ollama:qwen2.5:7b).",
        ),
    ],
    temperature: Temperature = None,
    seed: Seed = None,
    max_tokens: Annotated[
        int | None, typer.Option(min=1, help="Output token limit. Default: the provider's.")
    ] = None,
    concurrency: Concurrency = 4,
    isolate: Isolate = False,
    retries: Retries = 3,
    timeout: Timeout = 300.0,
    base_url: BaseUrl = None,
    cache_dir: CacheDir = Path(".evalkit-cache"),
    no_cache: NoCache = False,
    out: OutDir = Path("runs"),
    run_id: RunId = None,
    case: CaseIds = None,
    mock_responses: Annotated[
        Path | None,
        typer.Option(
            exists=True,
            dir_okay=False,
            help='With --provider mock: JSONL of {"id", "response"} to answer with.',
        ),
    ] = None,
    as_json: AsJson = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Show passing checks too.")
    ] = False,
    strict: Annotated[
        bool, typer.Option("--strict", help="Exit with code 1 if any case fails its checks.")
    ] = False,
) -> None:
    """Generate responses for a suite with a model, log them, and check them."""
    suite = _load_or_exit(suite_path)
    selected = _selected_or_exit(suite, suite_path, case)
    if isolate and concurrency != 1:
        raise _exit_error("--isolate needs --concurrency 1")

    provider = _build_provider(
        provider_spec,
        suite=suite,
        mock_responses=mock_responses,
        timeout=timeout,
        base_url=base_url,
    )
    params = _params_for(provider, temperature=temperature, seed=seed, max_tokens=max_tokens)
    cache = None if no_cache else ResponseCache(cache_dir)

    progress = _progress()
    task = progress.add_task(escape(provider.spec), total=len(selected))

    def advance(_: RunRecord) -> None:
        progress.advance(task)

    async def main() -> RunResult:
        async with provider:
            await provider.preflight()
            return await run_suite(
                suite,
                provider,
                params=params,
                concurrency=concurrency,
                isolate=isolate,
                retry=RetryPolicy(max_retries=retries),
                cache=cache,
                out_dir=out,
                run_id=run_id,
                case_ids=[c.id for c in selected] if case else None,
                suite_path=suite_path,
                on_record=advance,
            )

    result = _run_async(main, progress, what="responses")
    summary = check_suite(suite.model_copy(update={"cases": selected}), result.responses())
    if as_json:
        payload = {
            "run": {
                "run_id": result.run_id,
                "run_dir": str(result.run_dir) if result.run_dir else None,
                "provider": provider.spec,
                "duration_s": result.duration_s,
                "counts": result.counts(),
                "errors": {r.id: r.error for r in result.errors},
                "truncated": result.truncated,
                "warnings": result.warnings,
            },
            "checks": _summary_payload(summary),
        }
        typer.echo(_dumps(payload))
    else:
        _print_summary(summary, verbose=verbose)
        _print_run(result, provider)
    if result.errors or (strict and summary.counts[Status.FAIL]):
        raise typer.Exit(1)


def _build_judge(
    spec: str,
    *,
    selected: list[EvalCase],
    responses: dict[str, str],
    include_checks: bool,
    max_response_chars: int | None,
    mock_judgments: Path | None,
    timeout: float,
    base_url: str | None,
) -> Provider:
    """The judge's provider. With ``--mock-judgments``, a mock that answers each
    case's judge prompt with that case's canned reply (re-asks get a placeholder)."""
    try:
        if mock_judgments is None:
            return make_provider(spec, timeout=timeout, base_url=base_url)
        name, model = parse_spec(spec)
        if name != "mock":
            raise ProviderConfigError("--mock-judgments only works with --judge mock")
        canned = load_responses(mock_judgments)
        table = {}
        for case in selected:
            if case.id in canned and case.id in responses:
                response = responses[case.id]
                checks = check_case(case, response).results if include_checks else None
                prompt = build_judge_prompt(
                    case, response, checks, max_response_chars=max_response_chars
                )
                table[prompt] = canned[case.id]
        return MockProvider(model, table)
    except (ProviderConfigError, ResponsesError) as exc:
        raise _exit_error(str(exc)) from exc


def _responses_or_exit(path: Path) -> dict[str, str]:
    try:
        return load_responses(path)
    except ResponsesError as exc:
        raise _exit_error(str(exc)) from exc


def _make_judge(
    provider: Provider,
    *,
    temperature: float | None,
    seed: int | None,
    max_tokens: int | None,
    concurrency: int,
    retries: int,
    cache_dir: Path | None,
    include_checks: bool,
    max_reasks: int,
    max_response_chars: int | None,
    isolate: bool = False,
    isolate_from_default: bool | None = None,
) -> Judge:
    params = _params_for(provider, temperature=temperature, seed=seed, max_tokens=max_tokens)
    return Judge(
        provider,
        params=params,
        concurrency=concurrency,
        retry=RetryPolicy(max_retries=retries),
        cache=None if cache_dir is None else ResponseCache(cache_dir),
        include_checks=include_checks,
        max_reasks=max_reasks,
        max_response_chars=max_response_chars,
        isolate=isolate,
        isolate_from_default=isolate_from_default,
    )


def _modes_text(record: JudgeRecord) -> str:
    return "\n".join(f"{mode.value} ({source})" for mode, source in record.sources().items())


def _print_judgments(result: JudgeResult, judge: Judge, *, verbose: bool) -> None:
    summary = result.summary
    table = Table(title=f"LLM judge: {escape(judge.provider.spec)}")
    table.add_column("case")
    table.add_column("lang")
    table.add_column("checks")
    for short in _DIM_SHORT.values():
        table.add_column(short, justify="right")
    table.add_column("failure modes (found by)", overflow="fold")
    for r in result.records:
        style = _STATUS_STYLE[r.check_status]
        row = [r.id, r.language, f"[{style}]{r.check_status}[/]"]
        if r.ok:
            row += [str(r.scores[d]) if d in r.scores else "-" for d in _DIM_SHORT]
            row.append(escape(_modes_text(r)))
        else:
            row += ["-"] * len(_DIM_SHORT)
            row.append("[red]no judgment (see below)[/]")
        table.add_row(*row)
    console.print(table)
    if verbose:
        for r in summary.judged:
            notes = [f"repairs: {'; '.join(r.repairs)}"] if r.repairs else []
            if r.reasks:
                notes.append(f"re-asked {r.reasks}x")
            extra = f" [dim]({escape(', '.join(notes))})[/]" if notes else ""
            console.print(f"[bold]{escape(r.id)}[/]: {escape(r.rationale or '')}{extra}")

    parse = summary.parse_outcomes()
    console.print(
        f"judged {len(summary.judged)}/{len(result.records)} cases: {parse['clean']} clean, "
        f"{parse['repaired']} repaired locally, {parse['reasked']} after a re-ask; "
        f"{parse['unusable']} unusable, {parse['request_failed']} failed requests"
    )
    legend = ", ".join(f"{s} = {d.value}" for d, s in _DIM_SHORT.items())
    console.print(f"[dim]{legend}[/]")

    def means(language: str | None) -> str:
        return ", ".join(
            f"{_DIM_SHORT[d]} {v:.2f}"
            for d, v in summary.mean_scores(language).items()
            if v is not None
        )

    if summary.judged:
        console.print(f"mean scores (1-5): {means(None)}")
        for lang in summary.languages():
            console.print(f"  {lang}: {means(lang)}")
    modes = summary.failure_modes()
    if modes:
        shown = []
        for mode, c in modes.items():
            found = ", ".join(f"{k} {v}" for k, v in c.items() if v)
            shown.append(f"{mode.value} {sum(c.values())} ({found})")
        console.print("failure modes: " + "; ".join(shown))
    versus = summary.judge_vs_checks()
    if versus:
        console.print("judge vs checks on checkable modes (only the checks count):")
        for mode, c in versus.items():
            console.print(
                f"  {mode.value}: both {c['both']}, judge only {c['judge_only']}, "
                f"checks only {c['checks_only']}"
            )
    if summary.missing:
        console.print(f"[yellow]no response for:[/] {escape(', '.join(summary.missing))}")
    if summary.unknown:
        console.print(
            f"[yellow]responses with no matching case:[/] {escape(', '.join(summary.unknown))}"
        )
    c = result.counts()
    console.print(
        f"run [bold]{escape(result.run_id)}[/]: {c['cases']} cases in {result.duration_s:.1f} s"
    )
    console.print(
        f"  {c['requests']} requests, {c['cached']} cases from cache, {c['reasks']} re-asks; "
        f"{c['input_tokens']} input / {c['output_tokens']} output tokens"
    )
    for warning in result.warnings:
        err_console.print(f"[yellow]warning:[/] {escape(warning)}")
    for record in summary.errors:
        err_console.print(f"[red]no judgment[/] {escape(record.id)}: {escape(record.error or '')}")
    cut = [r.id for r in result.records if r.response_cut]
    if cut:
        console.print(
            f"[yellow]response too long, the judge saw only its start:[/] {escape(', '.join(cut))}"
        )
    if result.run_dir is not None:
        console.print(f"log: {escape(str(result.run_dir / 'judgments.jsonl'))}")


@app.command()
def judge(
    suite_path: SuitePath,
    responses_path: ResponsesPath,
    judge_spec: JudgeSpec,
    no_checks: NoChecks = False,
    isolate: JudgeIsolate = None,
    max_reasks: MaxReasks = 2,
    temperature: Temperature = None,
    seed: Seed = None,
    max_tokens: JudgeMaxTokens = None,
    max_response_chars: MaxResponseChars = DEFAULT_MAX_RESPONSE_CHARS,
    concurrency: JudgeConcurrency = None,
    retries: Retries = 3,
    timeout: Timeout = 300.0,
    base_url: BaseUrl = None,
    cache_dir: CacheDir = Path(".evalkit-cache"),
    no_cache: NoCache = False,
    out: OutDir = Path("runs"),
    run_id: RunId = None,
    case: CaseIds = None,
    mock_judgments: Annotated[
        Path | None,
        typer.Option(
            exists=True,
            dir_okay=False,
            help='With --judge mock: JSONL of {"id", "response"}, the judge reply for each case.',
        ),
    ] = None,
    as_json: AsJson = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Show each rationale and repair.")
    ] = False,
) -> None:
    """Score responses 1-5 with an LLM judge and tag their failure modes."""
    suite = _load_or_exit(suite_path)
    selected = _selected_or_exit(suite, suite_path, case)
    responses = _responses_or_exit(responses_path)
    cut_at = max_response_chars or None
    provider = _build_judge(
        judge_spec,
        selected=selected,
        responses=responses,
        include_checks=not no_checks,
        max_response_chars=cut_at,
        mock_judgments=mock_judgments,
        timeout=timeout,
        base_url=base_url,
    )
    isolate, concurrency, isolate_from_default = _judge_isolation(judge_spec, isolate, concurrency)
    judge_ = _make_judge(
        provider,
        temperature=temperature,
        seed=seed,
        max_tokens=max_tokens,
        concurrency=concurrency,
        retries=retries,
        cache_dir=None if no_cache else cache_dir,
        include_checks=not no_checks,
        max_reasks=max_reasks,
        max_response_chars=cut_at,
        isolate=isolate,
        isolate_from_default=isolate_from_default,
    )
    progress = _progress()
    task = progress.add_task(
        f"judge {escape(provider.spec)}", total=sum(c.id in responses for c in selected)
    )

    def advance(_: JudgeRecord) -> None:
        progress.advance(task)

    async def main() -> JudgeResult:
        async with provider:
            await provider.preflight()
            return await judge_suite(
                suite,
                responses,
                judge_,
                out_dir=out,
                run_id=run_id,
                case_ids=[c.id for c in selected] if case else None,
                suite_path=suite_path,
                responses_path=responses_path,
                on_record=advance,
            )

    result = _run_async(main, progress, what="judgments")
    if as_json:
        payload = {
            "run": {
                "run_id": result.run_id,
                "run_dir": str(result.run_dir) if result.run_dir else None,
                "judge": provider.spec,
                "duration_s": result.duration_s,
                "counts": result.counts(),
                "warnings": result.warnings,
            },
            "summary": result.summary.to_dict(),
            "cases": [r.model_dump(mode="json") for r in result.records],
        }
        typer.echo(_dumps(payload))
    else:
        _print_judgments(result, judge_, verbose=verbose)
    if not result.records:
        # Judging nothing is a wrong responses file, not a pass.
        raise _exit_error("nothing to judge: no selected case has a response in the file")
    if result.summary.errors:
        raise typer.Exit(1)


def _num(value: float | None, digits: int = 2) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def _with_ci(value: float | None, ci: list[float] | None) -> str:
    if value is None:
        return "-"
    return f"{value:.2f}" + (f" [{ci[0]:.2f}, {ci[1]:.2f}]" if ci else "")


def _print_agreement(report: AgreementReport, *, verbose: bool) -> None:
    console.print(
        f"judge: [bold]{escape(report.judge)}[/]\nreference: [bold]{escape(report.reference)}[/]"
    )
    case = "case" if report.matched == 1 else "cases"
    console.print(f"{report.matched} {case} rated by both")
    # With nothing matched, the error after the report says why.
    if report.matched and not report.dimensions:
        console.print("scores: not compared (no case has a dimension scored on both sides)")
    elif report.dimensions:
        table = Table(title="Scores: judge vs reference")
        table.add_column("")
        for name in ("n", "exact", "±1", "kappa", "quadratic kappa", "Spearman", "mean ref/judge"):
            table.add_column(name, justify="right")
        for dim, d in report.dimensions.items():
            table.add_row(
                _DIM_SHORT[dim],
                str(d.n),
                f"{d.exact / d.n:.0%}",
                f"{d.within_1 / d.n:.0%}",
                _num(d.kappa),
                _with_ci(d.kappa_quadratic, d.kappa_quadratic_ci),
                _with_ci(d.spearman, d.spearman_ci),
                f"{_num(d.mean_reference)}/{_num(d.mean_judge)}",
            )
        console.print(table)
        legend = ", ".join(f"{s} = {d.value}" for d, s in _DIM_SHORT.items())
        console.print(f"[dim]{legend}[/]")
        intervals = (
            f"[95% CI]: percentile bootstrap over {report.resamples} resamples of cases "
            f"(seed {report.seed}); "
            if report.resamples
            else ""
        )
        console.print(
            f"[dim]{intervals}'-' = undefined (a rater gave everything one score); "
            "linear kappa is in --json[/]"
        )
        for lang, dims in report.by_language.items():
            parts = [
                f"{_DIM_SHORT[dim]} n {d.n}, exact {d.exact}, "
                f"quadratic kappa {_num(d.kappa_quadratic)}"
                for dim, d in dims.items()
            ]
            console.print(f"  {lang}: " + "; ".join(parts))
    tagged = {
        m: a for m, a in report.failure_modes.items() if a.both or a.judge_only or a.reference_only
    }
    if tagged:
        modes = Table(title="Failure modes: does each apply?")
        modes.add_column("failure mode")
        modes.add_column("decided by")
        for name in ("both", "judge only", "ref only", "kappa", "precision", "recall"):
            modes.add_column(name, justify="right")
        for mode, m in tagged.items():
            modes.add_row(
                mode.value,
                m.decided_by,
                str(m.both),
                str(m.judge_only),
                str(m.reference_only),
                _num(m.kappa),
                _num(m.precision),
                _num(m.recall),
            )
        console.print(modes)
    if report.failure_modes:
        n = next(iter(report.failure_modes.values())).n
        untagged = [m.value for m in report.failure_modes if m not in tagged]
        quiet = f"; neither tagged {', '.join(untagged)}" if untagged else ""
        cases = "case" if n == 1 else "cases"
        console.print(f"[dim]failure modes over the {n} {cases} both labelled{quiet}[/]")
    elif report.matched:
        console.print("failure modes: not compared (no case has them labelled on both sides)")
    if verbose:
        for dim, d in report.dimensions.items():
            grid = Table(title=f"{dim.value}: rows = reference, columns = judge", box=None)
            grid.add_column("")
            for score in range(1, 6):
                grid.add_column(str(score), justify="right")
            for score, row in zip(range(1, 6), d.confusion, strict=True):
                grid.add_row(str(score), *(str(c) if c else "." for c in row))
            console.print(grid)
    for note in report.notes:
        console.print(f"[dim]note: {escape(note)}[/]")
    for warning in report.warnings:
        err_console.print(f"[yellow]warning:[/] {escape(warning)}")
    skip_label = {
        "labels": "not labelled yet (skipped)",
        "judgments": "no judgment (judge error, skipped)",
    }
    for label, ids in (
        ("only the judge rated", report.only_judge),
        ("only the reference rated", report.only_reference),
        (f"reference: {skip_label[report.reference_kind]}", report.skipped_reference),
        (f"judge: {skip_label[report.judge_kind]}", report.skipped_judge),
    ):
        if ids:
            shown = ", ".join(ids[:10]) + (f" and {len(ids) - 10} more" if len(ids) > 10 else "")
            console.print(f"[yellow]{label} ({len(ids)}):[/] {escape(shown)}")


@app.command()
def agree(
    judgments_path: Annotated[
        Path,
        typer.Argument(
            exists=True,
            dir_okay=False,
            readable=True,
            help="judgments.jsonl from `evalkit judge` (the rater under test).",
        ),
    ],
    reference_path: Annotated[
        Path,
        typer.Argument(
            exists=True,
            dir_okay=False,
            readable=True,
            help="The reference: a labels .csv (see `evalkit labels`) or another judgments.jsonl.",
        ),
    ],
    sample: Annotated[
        int,
        typer.Option(min=0, help="With several samples per case in JUDGMENTS, compare this one."),
    ] = 0,
    reference_sample: Annotated[
        int | None,
        typer.Option(
            min=0, help="The same for a REFERENCE that is a judgments file. Default: --sample."
        ),
    ] = None,
    resamples: Annotated[
        int, typer.Option(min=0, help="Bootstrap resamples for the intervals (0 = none).")
    ] = 2000,
    seed: Annotated[int, typer.Option(help="Bootstrap seed.")] = 0,
    as_json: AsJson = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Print the confusion matrices.")
    ] = False,
) -> None:
    """Agreement between a judge and a reference: kappa, Spearman, confusion matrices."""
    try:
        judged = load_ratings(judgments_path, sample=sample)
        ref_sample = sample if reference_sample is None else reference_sample
        try:
            reference = load_ratings(reference_path, sample=ref_sample)
        except NoSuchSampleError as exc:
            if reference_sample is not None:
                raise
            raise NoSuchSampleError(f"{exc}; pick the reference's with --reference-sample") from exc
    except LabelsError as exc:
        raise _exit_error(str(exc)) from exc
    report = compare(judged, reference, resamples=resamples, seed=seed)
    if as_json:
        typer.echo(_dumps(report.to_dict()))
    else:
        _print_agreement(report, verbose=verbose)
    if not report.matched:
        for path, side, n in (
            (reference_path, reference, ref_sample),
            (judgments_path, judged, sample),
        ):
            if side.ratings:
                continue
            if side.kind == "labels":
                what = "no row is labelled yet" if side.skipped else "the sheet has no rows"
            else:
                several = (side.note or "").startswith("used sample")  # it comes first
                what = (
                    f"every judgment of sample {n} failed" if several else "every judgment failed"
                )
            raise _exit_error(f"{path}: {what}")
        if set(judged.ratings) & set(reference.skipped) or set(reference.ratings) & set(
            judged.skipped
        ):
            raise _exit_error(
                "the cases both files have were skipped on one side (see the skipped lists)"
            )
        raise _exit_error("no case is rated in both files: check that they are for the same suite")
    if not report.dimensions and not report.failure_modes:
        raise _exit_error("the cases both files have share no rated dimension or failure mode")


@app.command()
def labels(
    suite_path: SuitePath,
    responses_path: ResponsesPath,
    out: Annotated[Path, typer.Option("--out", "-o", help="The CSV to write.")],
    case: CaseIds = None,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite the file if it exists.")
    ] = False,
) -> None:
    """Write an empty labels sheet (CSV) for hand-labelling responses, for `evalkit agree`."""
    suite = _load_or_exit(suite_path)
    selected = _selected_or_exit(suite, suite_path, case)
    responses = _responses_or_exit(responses_path)
    try:
        exists = out.exists()
    except OSError as exc:  # e.g. a protected system file
        raise _exit_error(f"could not write {out}: {exc}") from exc
    if exists and not force:
        # It may hold hours of labelling.
        raise _exit_error(f"{out} exists; pass --force to overwrite it")
    # Everything the judge sees: faithfulness can't be labelled without the context.
    rows = [
        {
            "id": c.id,
            "language": c.language,
            "prompt": c.prompt,
            "response": responses[c.id],
            "context": c.context or "",
            "criteria": "\n".join(c.rubric.criteria) if c.rubric else "",
            "reference_answer": (c.rubric.reference_answer or "") if c.rubric else "",
            "system": c.system or "",
        }
        for c in selected
        if c.id in responses
    ]
    if not rows:
        raise _exit_error("no selected case has a response in the file")
    by_id = {c.id: c for c in selected}

    def scored(case_id: str) -> list[Dimension]:
        rubric = by_id[case_id].rubric
        return rubric.dimensions if rubric is not None else list(Dimension)

    try:
        n = write_label_sheet(out, rows, scored=scored)
    except OSError as exc:
        raise _exit_error(f"could not write {out}: {exc}") from exc
    console.print(
        f"wrote {n} rows to {escape(str(out))}: fill in the scores (1-5) and failure_modes "
        "('none' where no mode applies, or leave that column blank on every row), then run "
        "`evalkit agree JUDGMENTS LABELS`"
    )


def _print_consistency(report: ConsistencyReport, *, verbose: bool) -> None:
    table = Table(title=f"Self-consistency: {report.samples} samples per case")
    table.add_column("")
    for name in (
        "cases",
        "all agree",
        "= mode",
        "mean SD",
        "mean range",
        "max range",
        "range >=2",
    ):
        table.add_column(name, justify="right")
    for dim, d in report.dimensions.items():
        if not d.cases:
            continue
        table.add_row(
            _DIM_SHORT[dim],
            str(d.cases),
            f"{d.all_same} ({d.all_same / d.cases:.0%})",
            f"{d.mode_share:.0%}" if d.mode_share is not None else "-",
            _num(d.mean_sd),
            _num(d.mean_range),
            str(d.max_range),
            str(d.range_2_plus),
        )
    console.print(table)
    console.print(
        "[dim]all agree: cases whose samples all gave one score; = mode: share of samples "
        "equal to their case's most common score; range: highest minus lowest score of a case[/]"
    )
    shown = [
        f"{mode.value}: always {m.always}, sometimes {m.sometimes}, never {m.never}"
        for mode, m in report.failure_modes.items()
        if m.always or m.sometimes
    ]
    if shown:
        console.print("judge tags across samples (judge-owned modes):")
        for line in shown:
            console.print(f"  {line}")
    console.print(f"{len(report.unstable)} of {report.cases} cases changed a score between samples")
    if verbose:
        for case_id, dims in report.unstable.items():
            parts = [f"{_DIM_SHORT[d]} {' '.join(map(str, s))}" for d, s in dims.items()]
            console.print(f"  {escape(case_id)}: {'; '.join(parts)}")


@app.command()
def consistency(
    suite_path: SuitePath,
    responses_path: ResponsesPath,
    judge_spec: JudgeSpec,
    samples: Annotated[
        int, typer.Option("--samples", "-n", min=2, help="Judgments per response.")
    ] = 5,
    temperature: Annotated[
        float,
        typer.Option(min=0.0, max=2.0, help="Sampling temperature (where the judge accepts one)."),
    ] = 0.7,
    seed: Annotated[
        int | None,
        typer.Option(help="First seed; sample i uses seed + i. Default: 0 where accepted."),
    ] = None,
    no_checks: NoChecks = False,
    max_reasks: MaxReasks = 2,
    max_tokens: JudgeMaxTokens = None,
    max_response_chars: MaxResponseChars = DEFAULT_MAX_RESPONSE_CHARS,
    concurrency: JudgeConcurrency = None,
    isolate: JudgeIsolate = None,
    retries: Retries = 3,
    timeout: Timeout = 300.0,
    base_url: BaseUrl = None,
    cache_dir: CacheDir = Path(".evalkit-cache"),
    no_cache: NoCache = False,
    out: OutDir = Path("runs"),
    run_id: RunId = None,
    case: CaseIds = None,
    mock_judgments: Annotated[
        Path | None,
        typer.Option(
            exists=True,
            dir_okay=False,
            help='With --judge mock: JSONL of {"id", "response"}, the judge reply for each case.',
        ),
    ] = None,
    as_json: AsJson = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="List the scores of every unstable case.")
    ] = False,
) -> None:
    """Judge each response several times and measure how much the scores move."""
    suite = _load_or_exit(suite_path)
    selected = _selected_or_exit(suite, suite_path, case)
    responses = _responses_or_exit(responses_path)
    cut_at = max_response_chars or None
    provider = _build_judge(
        judge_spec,
        selected=selected,
        responses=responses,
        include_checks=not no_checks,
        max_response_chars=cut_at,
        mock_judgments=mock_judgments,
        timeout=timeout,
        base_url=base_url,
    )
    isolate, concurrency, isolate_from_default = _judge_isolation(judge_spec, isolate, concurrency)
    if temperature == 0 and "temperature" in provider.supported_params:
        err_console.print(
            "[yellow]note:[/] at temperature 0 the samples are expected to be identical; "
            "this measures determinism, not how much the judge's scores vary"
        )
    judge_ = _make_judge(
        provider,
        temperature=temperature,
        seed=seed,
        max_tokens=max_tokens,
        concurrency=concurrency,
        retries=retries,
        cache_dir=None if no_cache else cache_dir,
        include_checks=not no_checks,
        max_reasks=max_reasks,
        max_response_chars=cut_at,
        isolate=isolate,
        isolate_from_default=isolate_from_default,
    )
    progress = _progress()
    total = sum(c.id in responses for c in selected) * samples
    task = progress.add_task(f"judge {escape(provider.spec)} x{samples}", total=total)

    def advance(_: JudgeRecord) -> None:
        progress.advance(task)

    async def main() -> JudgeResult:
        async with provider:
            await provider.preflight()
            return await judge_suite(
                suite,
                responses,
                judge_,
                out_dir=out,
                run_id=run_id or _run_id(provider, "consistency"),
                case_ids=[c.id for c in selected] if case else None,
                suite_path=suite_path,
                responses_path=responses_path,
                on_record=advance,
                samples=samples,
            )

    result = _run_async(main, progress, what="judgments")
    report = consistency_report(result.records)
    if result.run_dir is not None:
        try:
            write_text_atomic(result.run_dir / "consistency.json", _dumps(report.to_dict()) + "\n")
        except OSError as exc:
            err_console.print(f"[yellow]warning:[/] could not save consistency.json: {exc}")
    if as_json:
        payload = {
            "run": {
                "run_id": result.run_id,
                "run_dir": str(result.run_dir) if result.run_dir else None,
                "judge": provider.spec,
                "params": judge_.runner.params.explicit(),
                "duration_s": result.duration_s,
                "counts": result.counts(),
                "warnings": result.warnings,
            },
            "consistency": report.to_dict(),
        }
        typer.echo(_dumps(payload))
    else:
        _print_consistency(report, verbose=verbose)
        sent = provider.effective_params(judge_.runner.params)
        first_seed = sent.get("seed")
        seeds = f", seeds {first_seed}-{first_seed + samples - 1}" if first_seed is not None else ""
        shown_t = sent.get("temperature", "the provider's default")
        console.print(
            f"run [bold]{escape(result.run_id)}[/] ({escape(provider.spec)}, temperature "
            f"{shown_t}{seeds}): {len(result.records)} judgments in {result.duration_s:.1f} s"
        )
        for warning in result.warnings:
            err_console.print(f"[yellow]warning:[/] {escape(warning)}")
        for record in result.summary.errors:
            err_console.print(
                f"[red]no judgment[/] {escape(record.id)} (sample {record.sample}): "
                f"{escape(record.error or '')}"
            )
        if result.run_dir is not None:
            console.print(f"log: {escape(str(result.run_dir / 'judgments.jsonl'))}")
    if not result.records:
        raise _exit_error("nothing to judge: no selected case has a response in the file")
    if result.summary.errors:
        raise typer.Exit(1)


def _run_id(provider: Provider, kind: str) -> str:
    """`20261118T010000Z-<kind>-ollama-qwen2.5-14b`."""
    stamp, _, slug = make_run_id(provider).partition("-")
    return f"{stamp}-{kind}-{slug}"


def _build_pairwise_judge(
    spec: str,
    *,
    selected: list[EvalCase],
    responses: tuple[dict[str, str], dict[str, str]],
    include_checks: bool,
    max_response_chars: int | None,
    mock_judgments: Path | None,
    timeout: float,
    base_url: str | None,
) -> Provider:
    """With ``--mock-judgments``, reply to case ``ID`` with the canned reply for
    ``ID`` when A is shown first, and for ``ID/swapped`` (else ``ID``) when B is."""
    try:
        if mock_judgments is None:
            return make_provider(spec, timeout=timeout, base_url=base_url)
        name, model = parse_spec(spec)
        if name != "mock":
            raise ProviderConfigError("--mock-judgments only works with --judge mock")
        canned = load_responses(mock_judgments)
        table = {}
        a, b = responses
        for c in selected:
            if c.id not in canned or c.id not in a or c.id not in b:
                continue
            for first, second, reply in (
                (b[c.id], a[c.id], canned.get(f"{c.id}/swapped", canned[c.id])),
                (a[c.id], b[c.id], canned[c.id]),
            ):
                prompt = build_pairwise_prompt(
                    c,
                    first,
                    second,
                    include_checks=include_checks,
                    max_response_chars=max_response_chars,
                )
                table[prompt] = reply
        return MockProvider(model, table)
    except (ProviderConfigError, ResponsesError) as exc:
        raise _exit_error(str(exc)) from exc


_SIDE = {"a": "A", "b": "B", "tie": "tie", None: "-"}
_VERDICT_STYLE = {"a": "A", "b": "B", "tie": "tie", "inconsistent": "[yellow]flip[/]"}


def _print_pairs(result: PairwiseResult, judge: Judge) -> None:
    s = result.summary
    console.print(f"A = [bold]{escape(s.name_a)}[/], B = [bold]{escape(s.name_b)}[/]")
    table = Table(title=f"Pairwise judge: {escape(judge.provider.spec)}")
    table.add_column("case")
    table.add_column("lang")
    table.add_column("checks A / B")
    table.add_column("A shown first")
    table.add_column("B shown first")
    table.add_column("verdict")
    for r in result.records:
        cells = [_SIDE[o.winner] if o.ok else "[red]error[/]" for o in r.orders]
        verdict = _VERDICT_STYLE[r.verdict] if r.verdict is not None else "[red]none[/]"
        checks = (
            f"[{_STATUS_STYLE[r.check_status_a]}]{r.check_status_a}[/] / "
            f"[{_STATUS_STYLE[r.check_status_b]}]{r.check_status_b}[/]"
        )
        table.add_row(
            r.id + (" (same text)" if r.identical else ""), r.language, checks, *cells, verdict
        )
    console.print(table)
    v = s.verdicts()
    usable = len(s.usable)
    console.print(
        f"{usable}/{len(s.records)} pairs judged in both orders: A wins {v['a']}, B wins {v['b']}, "
        f"ties {v['tie']}, flips {v['inconsistent']}"
    )
    if usable:
        console.print(f"win rate A: {_num(s.win_rate_a(), 3)} (ties and flips count half)")
        for lang in s.languages():
            lv = s.verdicts(lang)
            console.print(
                f"  {lang}: A {lv['a']}, B {lv['b']}, ties {lv['tie']}, flips "
                f"{lv['inconsistent']}; win rate A {_num(s.win_rate_a(lang), 3)}"
            )
        f = s.flips()
        console.print(
            f"flip rate: {v['inconsistent']}/{usable} = {_num(s.flip_rate(), 3)} "
            f"(position 1 won both times {f['first']}, position 2 both times {f['second']}, "
            f"a tie in one order {f['tie_once']})"
        )
        p = s.positions()
        console.print(
            f"over {sum(p.values())} judgments the judge chose position 1 {p['1']} times, "
            f"position 2 {p['2']} times, a tie {p['tie']} times"
        )
    if s.missing:
        console.print(f"[yellow]not in both files:[/] {escape(', '.join(s.missing))}")
    c = result.counts()
    console.print(
        f"run [bold]{escape(result.run_id)}[/]: {c['judgments']} judgments in "
        f"{result.duration_s:.1f} s; {c['requests']} requests, {c['cached']} from cache, "
        f"{c['reasks']} re-asks; {c['input_tokens']} input / {c['output_tokens']} output tokens"
    )
    for warning in result.warnings:
        err_console.print(f"[yellow]warning:[/] {escape(warning)}")
    for r in result.records:
        for o in r.orders:
            if not o.ok:
                first = "A" if o.first == "a" else "B"
                err_console.print(
                    f"[red]no judgment[/] {escape(r.id)} ({first} shown first): "
                    f"{escape(o.error or '')}"
                )
    if result.run_dir is not None:
        console.print(f"log: {escape(str(result.run_dir / 'pairs.jsonl'))}")


@app.command()
def pairwise(
    suite_path: SuitePath,
    responses_a: ResponsesPath,
    responses_b: ResponsesPath,
    judge_spec: JudgeSpec,
    name_a: Annotated[str | None, typer.Option(help="A's name. Default: from the file.")] = None,
    name_b: Annotated[str | None, typer.Option(help="B's name. Default: from the file.")] = None,
    no_checks: NoChecks = False,
    max_reasks: MaxReasks = 2,
    temperature: Temperature = None,
    seed: Seed = None,
    max_tokens: JudgeMaxTokens = None,
    max_response_chars: MaxResponseChars = DEFAULT_MAX_RESPONSE_CHARS,
    concurrency: JudgeConcurrency = None,
    isolate: JudgeIsolate = None,
    retries: Retries = 3,
    timeout: Timeout = 300.0,
    base_url: BaseUrl = None,
    cache_dir: CacheDir = Path(".evalkit-cache"),
    no_cache: NoCache = False,
    out: OutDir = Path("runs"),
    run_id: RunId = None,
    case: CaseIds = None,
    mock_judgments: Annotated[
        Path | None,
        typer.Option(
            exists=True,
            dir_okay=False,
            help='With --judge mock: JSONL of {"id", "response"}: the reply for each case '
            'with A shown first, and for "ID/swapped" with B shown first.',
        ),
    ] = None,
    as_json: AsJson = False,
) -> None:
    """Compare two sets of responses case by case, in both orders, and measure position bias."""
    suite = _load_or_exit(suite_path)
    selected = _selected_or_exit(suite, suite_path, case)
    resp_a = _responses_or_exit(responses_a)
    resp_b = _responses_or_exit(responses_b)
    names = (name_a or default_name(responses_a), name_b or default_name(responses_b))
    cut_at = max_response_chars or None
    provider = _build_pairwise_judge(
        judge_spec,
        selected=selected,
        responses=(resp_a, resp_b),
        include_checks=not no_checks,
        max_response_chars=cut_at,
        mock_judgments=mock_judgments,
        timeout=timeout,
        base_url=base_url,
    )
    isolate, concurrency, isolate_from_default = _judge_isolation(judge_spec, isolate, concurrency)
    judge_ = _make_judge(
        provider,
        temperature=temperature,
        seed=seed,
        max_tokens=max_tokens,
        concurrency=concurrency,
        retries=retries,
        cache_dir=None if no_cache else cache_dir,
        include_checks=not no_checks,
        max_reasks=max_reasks,
        max_response_chars=cut_at,
        isolate=isolate,
        isolate_from_default=isolate_from_default,
    )
    progress = _progress()
    total = sum(c.id in resp_a and c.id in resp_b for c in selected)
    task = progress.add_task(f"pairwise {escape(provider.spec)}", total=total)

    def advance(_: PairRecord) -> None:
        progress.advance(task)

    async def main() -> PairwiseResult:
        async with provider:
            await provider.preflight()
            return await judge_pairs(
                suite,
                resp_a,
                resp_b,
                judge_,
                names=names,
                out_dir=out,
                run_id=run_id,
                case_ids=[c.id for c in selected] if case else None,
                suite_path=suite_path,
                paths=(responses_a, responses_b),
                on_record=advance,
            )

    result = _run_async(main, progress, what="pairs")
    if as_json:
        payload = {
            "run": {
                "run_id": result.run_id,
                "run_dir": str(result.run_dir) if result.run_dir else None,
                "judge": provider.spec,
                "duration_s": result.duration_s,
                "counts": result.counts(),
                "warnings": result.warnings,
            },
            "summary": result.summary.to_dict(),
            "pairs": [{**r.model_dump(mode="json"), "verdict": r.verdict} for r in result.records],
        }
        typer.echo(_dumps(payload))
    else:
        _print_pairs(result, judge_)
    if not result.records:
        raise _exit_error("nothing to compare: no selected case has a response in both files")
    if any(not r.ok for r in result.records):
        raise typer.Exit(1)


RunPaths = Annotated[
    list[Path],
    typer.Argument(
        exists=True,
        help="Run directories from `evalkit run` or `evalkit judge`, or their responses.jsonl / "
        "judgments.jsonl. The first is the baseline the others are compared with.",
    ),
]
RunPath = Annotated[
    Path,
    typer.Argument(exists=True, help="A run directory, or its responses.jsonl / judgments.jsonl."),
]
RunNames = Annotated[
    list[str] | None,
    typer.Option(
        "--name",
        help="A name for each run, in order (repeatable). Default: the model, else the run name.",
    ),
]
MinChange = Annotated[
    int, typer.Option(min=1, help="Smallest change in a judge score that counts, in points.")
]


def _runs_or_exit(paths: list[Path], suite: Suite, names: list[str] | None) -> list[RunView]:
    try:
        return load_runs(paths, suite, names or [])
    except RunError as exc:
        raise _exit_error(str(exc)) from exc


def _print_table(table: ReportTable) -> None:
    """A report table on the console, styled like the HTML report: heading,
    intro, table, notes. Cells wrap rather than end in "…", so a narrow
    terminal or a CI log loses nothing."""

    def text(s: str) -> str:
        # "→" becomes a → escape on a non-UTF-8 stream (see _never_crash_on_output).
        return escape(s if _stdout_is_utf8() else s.replace("→", "->"))

    console.print(f"[bold]{text(table.heading)}[/]")
    if table.intro:
        console.print(text(table.intro))
    if table.rows:
        out = Table()
        for i, name in enumerate(table.header):
            numeric = all(row[i].css == "num" for row in table.rows)
            out.add_column(text(name), justify="right" if numeric else "left", overflow="fold")
        for row in table.rows:
            out.add_row(
                *(
                    f"[{_CSS_STYLE[c.css]}]{text(c.text)}[/]"
                    if c.css in _CSS_STYLE
                    else text(c.text)
                    for c in row
                )
            )
        console.print(out)
    for note in table.notes:
        console.print(f"[dim]{text(note)}[/]")


_CSS_STYLE = {
    "pass": "green",
    "fail": "red",
    "skip": "yellow",
    "worse": "red",
    "better": "green",
    "mixed": "yellow",
}


@app.command()
def report(
    suite_path: SuitePath,
    runs: RunPaths,
    names: RunNames = None,
    out: Annotated[
        Path, typer.Option("--out", "-o", help="Directory for report.html and report.md.")
    ] = Path("reports"),
    min_change: MinChange = 1,
    review: Annotated[
        Path | None,
        typer.Option(
            help="A person's verdicts on failures (YAML: reviewer, then failures with run, case, "
            "answer id and verdict confirmed or rejected). Only these count as confirmed.",
            dir_okay=False,
        ),
    ] = None,
    template: Annotated[
        Path | None,
        typer.Option(
            "--review-template",
            help="Also write a file for --review: a blank verdict for every unreviewed failure "
            "whose answer text is at hand; with --review, also that file's reviewer and the "
            "verdicts that still count, and notes on answers listed again. Never overwrites "
            "a file.",
            dir_okay=False,
        ),
    ] = None,
) -> None:
    """Write an HTML report and a Markdown summary of one or more runs.

    Per-dimension judge scores, a scorecard by tag, failure modes, the
    failures a person confirmed and those nobody reviewed, a side-by-side
    view of the runs, and what changed in each run against the first.
    """
    if template is not None and template.exists():  # it may hold a person's verdicts
        raise _exit_error(f"{template} exists; give --review-template a new file")
    suite = _load_or_exit(suite_path)
    views = _runs_or_exit(runs, suite, names)
    try:
        verdicts = None if review is None else load_review(review)
        built = build_report(suite, views, min_change=min_change, review=verdicts)
        text = None if template is None else review_template(views, verdicts)
    except ReviewError as exc:
        raise _exit_error(str(exc)) from exc
    html, md = out / "report.html", out / "report.md"
    try:
        out.mkdir(parents=True, exist_ok=True)
        write_text_atomic(html, render_html(built))
        write_text_atomic(md, render_markdown(built))
    except OSError as exc:
        raise _exit_error(f"cannot write the report to {out}: {exc}") from exc
    _print_table(next(t for t in built.tables if t.heading == "Overview"))
    for view in views:
        for note in view.notes:
            err_console.print(f"[yellow]note:[/] {escape(view.name)}: {escape(note)}")
    console.print(f"wrote {escape(str(html))} and {escape(str(md))}")
    if template is not None and text is not None:
        try:  # "x": never replace a file, even one made since the check above
            with template.open("x", encoding="utf-8", newline="\n") as f:
                f.write(text)
        except OSError as exc:
            raise _exit_error(f"cannot write the review template to {template}: {exc}") from exc
        console.print(f"wrote {escape(str(template))}")


@app.command("compare")
def compare_runs(
    suite_path: SuitePath,
    base: RunPath,
    new: RunPath,
    names: RunNames = None,
    min_change: MinChange = 1,
    as_json: AsJson = False,
    strict: Annotated[
        bool,
        typer.Option(
            "--strict", help="Exit with code 1 if a case got worse or NEW lacks a case BASE has."
        ),
    ] = False,
) -> None:
    """What changed from one run of a suite to another, case by case.

    A case is worse when it fails its checks and didn't before, a judge score
    fell, or a failure mode appeared; better is the reverse.
    """
    suite = _load_or_exit(suite_path)
    before, after = _runs_or_exit([base, new], suite, names)
    diff = diff_runs(before, after, min_change=min_change)
    if as_json:
        typer.echo(_dumps(diff.to_dict()))
    else:
        console.print(f"base: [bold]{escape(before.name)}[/] ({escape(str(base))})")
        console.print(f"new:  [bold]{escape(after.name)}[/] ({escape(str(new))})")
        for table in diff_tables(diff):
            _print_table(table)
    # On stderr in both modes: a changed suite explains a diff, so --json must not hide it.
    for view in (before, after):
        for note in view.notes:
            err_console.print(f"[yellow]note:[/] {escape(view.name)}: {escape(note)}")
    if not diff.shared:
        empty = [view.name for view in (before, after) if not view.cases]
        why = (
            f"{' and '.join(empty)} has no response for any case"
            if empty
            else "check that they are for this suite"
        )
        raise _exit_error(f"the two runs have no case in common: {why}")
    if strict and (diff.worse or diff.lost):
        raise typer.Exit(1)


@app.command("list-checks")
def list_checks() -> None:
    """List the available constraint types."""
    table = Table(title="Constraint types")
    table.add_column("type")
    table.add_column("fails as")
    table.add_column("what it checks")
    for cls in CHECK_TYPES:
        type_name = cls.model_fields["type"].default
        # Summaries contain "[min, max]", which Rich would otherwise eat as markup.
        table.add_row(type_name, cls.default_failure_mode.value, escape(cls.summary))
    console.print(table)


@app.command()
def taxonomy() -> None:
    """List the failure modes and who assigns each: the checks or the judge."""
    raised_by: dict[FailureMode, list[str]] = {m: [] for m in FailureMode}
    for cls in CHECK_TYPES:
        raised_by[cls.default_failure_mode].append(cls.model_fields["type"].default)
    table = Table(title="Failure modes")
    table.add_column("failure mode")
    table.add_column("assigned by")
    table.add_column("meaning", overflow="fold")
    for mode, text in DESCRIPTIONS.items():
        who = f"checks ({', '.join(raised_by[mode])})" if mode in CHECKABLE else "judge"
        table.add_row(mode.value, who, escape(text))
    console.print(table)
    console.print("[dim]A check can be re-tagged with `fails_as` in the suite.[/]")
