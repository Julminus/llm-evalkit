"""Run the benchmark suite on local models, judge the answers and write the report.

Steps (needs Ollama with the models pulled and an idle GPU):

1. For each model under test, from a fresh load (unload everything, one warm-up
   request): run ``examples/suites/benchmark.yaml`` at temperature 0, seed 0, at
   most 1024 tokens, one request at a time, and save the answers as
   ``examples/responses/benchmark-<model>.jsonl``.
2. Judge both answer sets with qwen2.5:14b from a fresh load (prompt v1, the same
   settings), writing the judge runs to ``docs/results/benchmark-s6/judged-<model>/``.
3. ``evalkit report`` of the two judged runs into ``docs/results/benchmark-s6/``.

``--models`` runs other models the same way (same params, same judge, fresh loads)
without touching the S6 files: the answers, the judge runs and the report go to the
directory named after ``--out`` (``benchmark-s6-gemma.json`` -> ``benchmark-s6-gemma/``).
``--summary FILE --against EARLIER`` diffs the answers and judge replies with an
earlier run's (by default ``benchmark-s6-before-review.json``).

Everything is saved in the results file, so ``--summary FILE`` rebuilds every
table from it with no model: check pass rates and judge means by group and
language, the reasoning-trap answers against the suite's reference answers, the
judge's failure modes, and agreement with ``examples/human_labels.csv``.

Usage, from the repository root:
    uv run python scripts/measure_benchmark.py --out docs/results/benchmark-s6.json
    uv run python scripts/measure_benchmark.py --summary docs/results/benchmark-s6.json
    uv run python scripts/measure_benchmark.py --models gemma3:12b qwen2.5:7b llama3.1:8b \
        --out docs/results/benchmark-s6-gemma.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from measure_report import gpu_info, slug, unload_all

from evalkit import __version__
from evalkit.agreement import Rating, Ratings, compare, load_labels
from evalkit.cache import ResponseCache
from evalkit.evaluate import check_case
from evalkit.files import write_text_atomic
from evalkit.judge import JUDGE_PROMPT_VERSION, Judge, JudgeRecord, JudgeSummary, judge_suite
from evalkit.prompts import Prompt
from evalkit.providers import GenerationParams, OllamaProvider
from evalkit.report import build_report, load_runs, render_html, render_markdown
from evalkit.runner import run_suite
from evalkit.schema import Dimension, EvalCase, Suite, load_suite

SUITE = Path("examples/suites/benchmark.yaml")
MODELS = ["qwen2.5:7b", "llama3.1:8b"]
JUDGE = "qwen2.5:14b"
PARAMS = GenerationParams(temperature=0, seed=0, max_tokens=1024)
WORK = Path("runs/s6")  # caches only; generate/judge_all's default, every caller passes its own
RESPONSES = Path("examples/responses")  # S6's answers, which the tests and examples read
OUT = Path("docs/results/benchmark-s6")  # relative, so manifests and the report hold no local paths
LABELS = Path("examples/human_labels.csv")
LABELLED = "qwen2.5:7b"  # the model whose answers the sheet labels
# The run before the post-review fixes to five cases' checks and criteria.
BEFORE = Path("docs/results/benchmark-s6-before-review.json")
GROUPS = ["multi-constraint", "ambiguous", "edge-case", "reasoning-trap"]
LANGS = ["en", "id"]
ANSWER_LINE = re.compile(r"^[ \t*_#>]*(?:answer|jawaban)[ \t*_]*:(.*)$", re.I | re.M)


def responses_path(model: str, suite: str = "benchmark", folder: Path = RESPONSES) -> Path:
    return folder / f"{suite}-{slug(model)}.jsonl"


def judged_dir(model: str, out: Path = OUT) -> Path:
    return out / f"judged-{slug(model)}"


async def fresh_load(provider: OllamaProvider, host: str) -> None:
    async with httpx.AsyncClient(base_url=host, timeout=60) as client:
        await unload_all(client)
    await provider.preflight()
    await provider.generate(Prompt(user="Hi"), PARAMS)  # load before timing, as in S2-S5


async def generate(
    suite: Suite,
    host: str,
    *,
    work: Path = WORK,
    models: list[str] = MODELS,
    answers: Path = RESPONSES,
) -> dict[str, Any]:
    out = {}
    for model in models:
        async with OllamaProvider(model, host=host) as provider:
            await fresh_load(provider, host)
            cache = ResponseCache(work / "cache" / slug(model))
            result = await run_suite(
                suite, provider, params=PARAMS, concurrency=1, cache=cache, out_dir=None
            )
        if result.errors:
            raise SystemExit(f"{model}: {len(result.errors)} case(s) failed: {result.errors[0]}")
        rows = [{"id": r.id, "response": r.response} for r in result.records]
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        answers.mkdir(parents=True, exist_ok=True)  # a new run's folder
        write_text_atomic(responses_path(model, suite.name, answers), text)
        print(f"  {model}: {result.counts()}, {result.duration_s:.1f} s", file=sys.stderr)
        out[model] = {
            "wall_s": result.duration_s,
            "counts": result.counts(),
            "records": [r.model_dump(mode="json") for r in result.records],
        }
    return out


async def judge_all(
    suite: Suite,
    generated: dict[str, Any],
    host: str,
    *,
    path: Path = SUITE,
    work: Path = WORK,
    out_dir: Path = OUT,
    models: list[str] = MODELS,
    answers: Path = RESPONSES,
    isolate: bool = False,
) -> dict[str, Any]:
    out = {}
    async with OllamaProvider(JUDGE, host=host) as provider:
        await fresh_load(provider, host)
        judge = Judge(
            provider,
            params=PARAMS,
            concurrency=1,
            cache=ResponseCache(work / "judge"),
            isolate=isolate,
        )
        for model in models:
            run_dir = judged_dir(model, out_dir)
            shutil.rmtree(run_dir, ignore_errors=True)
            result = await judge_suite(
                suite,
                responses(generated, model),
                judge,
                out_dir=out_dir,
                run_id=run_dir.name,
                suite_path=path,
                responses_path=responses_path(model, suite.name, answers),
            )
            print(f"  judge {model}: {result.counts()}, {result.duration_s:.1f} s", file=sys.stderr)
            out[model] = {
                "wall_s": result.duration_s,
                "counts": result.counts(),
                "records": [r.model_dump(mode="json") for r in result.records],
            }
    return out


def write_report(suite: Suite, models: list[str] = MODELS, out_dir: Path = OUT) -> dict[str, Any]:
    runs = load_runs([judged_dir(m, out_dir) for m in models], suite, models)
    report = build_report(suite, runs)
    html = render_html(report)
    write_text_atomic(out_dir / "report.html", html)
    write_text_atomic(out_dir / "report.md", render_markdown(report))
    return {"html_bytes": len(html.encode()), "notes": [n for r in runs for n in r.notes]}


def responses(data: dict[str, Any], model: str) -> dict[str, str]:
    return {r["id"]: r["response"] for r in data[model]["records"]}


def final_answer(text: str) -> str | None:
    """The text after the last "Answer:" / "Jawaban:" label, either language."""
    found = ANSWER_LINE.findall(text)
    return found[-1].strip(" \t*_") if found else None


ANY_LABEL = re.compile(r"\b(?:answer|jawaban)[ \t*_]*:([^\n]*)", re.I)
BOXED = re.compile(r"\\boxed\{([^{}]*)\}")


def final_answer_lenient(text: str) -> str | None:
    """The lenient rule (S6p, "lenient-v1"): the text after the last "Answer:"/"Jawaban:"
    label anywhere in a line ("The final answer is: Answer: 70"), else the last LaTeX
    \\boxed{...}. final_answer (the strict rule) stays the default for every earlier result.
    On S6o's saved answers it finds 12 of the 13 answers Claude read as right off the line, no
    other (a plain sentence, "hari ke-47", is still missed).
    shortcut: any "answer:" in prose counts as a label, a bare "Answer:" with the value on the
    next line gives "" (wrong, and no \\boxed fallback), and a nested \\boxed{\\frac{1}{2}} is
    not matched; none occurs in S6o's or S6p's answers (whole-number references). Upgrade if a
    model starts writing them."""
    found = ANY_LABEL.findall(text) or BOXED.findall(text)
    return found[-1].strip(" \t*_") if found else None


def is_correct(case: EvalCase, answer: str | None) -> bool:
    """The right value appears on the Answer line: a number anywhere on it, separators
    ignored ("Rp 100.000 (96.000 / 0.96)" = 100000, "11.00 WIT" = 11:00), or the word.
    shortcut: a hedged line ("07:00 or 11:00", "Thursday, not Monday") or working that passes
    through the right value ("15 + 5 = 20") counts as right, and a decimal other than ",00" /
    ".00" ("Rp 100.000,50") as wrong. A number is tried with and without a trailing ",00"/".00",
    so the change only turns wrong into right: "Rp 500,00" still also reads as 50000 and
    "12.00" as 1200 (no reference here is such a number). The summary prints every answer next
    to its reference so a misread shows.
    Pick a stricter rule if a model starts hedging or putting working on the Answer line."""
    reference = case.rubric.reference_answer if case.rubric else None
    if reference is None or answer is None:
        return False
    if any(ch.isdigit() for ch in reference):
        target = re.sub(r"\D", "", reference)
        # a trailing ",00" / ".00" (Rp 500,00, US$49.00) is tried both kept and dropped
        numbers = re.findall(r"\d[\d.,:]*", answer)
        return any(
            re.sub(r"\D", "", x) == target
            for n in numbers
            for x in (n, re.sub(r"[.,]00$", "", n.rstrip(".,")))
        )
    return re.search(rf"\b{re.escape(reference)}\b", answer, re.I) is not None


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "-"


def summary(data: dict[str, Any], against: Path = BEFORE) -> None:
    suite = load_suite(SUITE)
    models: list[str] = data["meta"]["models"]

    def select(group: str | None, lang: str | None) -> list[EvalCase]:
        return [
            c
            for c in suite.cases
            if (group is None or group in c.tags) and (lang is None or c.language == lang)
        ]

    print("## Checks: cases passing every check")
    print("| group | " + " | ".join(f"{m} {lang}" for m in models for lang in LANGS) + " |")
    for group in [*GROUPS, None]:
        cells = []
        for model in models:
            texts = responses(data["generated"], model)
            for lang in LANGS:
                reports = [check_case(c, texts[c.id]) for c in select(group, lang)]
                decided = [r for r in reports if r.status.value != "skip"]
                cells.append(pct(sum(r.status.value == "pass" for r in decided), len(decided)))
        print(f"| {group or 'all'} | " + " | ".join(cells) + " |")

    print("\n## Checks that failed")
    for model in models:
        texts = responses(data["generated"], model)
        for c in suite.cases:
            for r in check_case(c, texts[c.id]).results:
                if r.status.value == "fail":
                    print(f"  {model} {c.id}: {r.check}: {r.message}")

    print("\n## Reasoning traps: final answer vs reference")
    for model in models:
        texts = responses(data["generated"], model)
        for lang in LANGS:
            traps = select("reasoning-trap", lang)
            right = [c.id for c in traps if is_correct(c, final_answer(texts[c.id]))]
            print(f"  {model} {lang}: {pct(len(right), len(traps))}")
            for c in traps:
                answer = final_answer(texts[c.id])
                ok = "ok   " if c.id in right else "WRONG"
                ref = c.rubric.reference_answer if c.rubric else None
                print(f"    {ok} {c.id}: {answer!r} (reference {ref!r})")

    print("\n## Judge means (1-5) by group and language")
    print("| model | group | lang | n | " + " | ".join(d.value for d in Dimension) + " |")
    for model in models:
        records = [JudgeRecord.model_validate(r) for r in data["judged"][model]["records"]]
        for group in [*GROUPS, None]:
            for lang in [*LANGS, None]:
                picked = [
                    r
                    for r in records
                    if r.ok
                    and (group is None or group in r.tags)
                    and (lang is None or r.language == lang)
                ]
                means = JudgeSummary(records=picked).mean_scores()
                cells = [f"{v:.2f}" if v is not None else "-" for v in means.values()]
                row = f"| {model} | {group or 'all'} | {lang or 'all'} | {len(picked)} | "
                print(row + " | ".join(cells) + " |")

    print("\n## Failure modes (checks decide the checkable three, the judge the rest)")
    for model in models:
        records = [JudgeRecord.model_validate(r) for r in data["judged"][model]["records"]]
        counts = JudgeSummary(records=records).failure_modes()
        print(f"  {model}: " + ", ".join(f"{m.value} {c}" for m, c in counts.items()))
        for r in records:
            if r.failure_modes:
                modes = ", ".join(m.value for m in r.failure_modes)
                print(f"    {r.id}: {modes}")

    print("\n## Judge mechanics")
    for model in models:
        j = data["judged"][model]
        print(f"  {model}: {j['counts']}, {j['wall_s']:.1f} s")
    for model in models:
        g = data["generated"][model]
        print(f"  generation {model}: {g['counts']}, {g['wall_s']:.1f} s")

    before = json.loads(against.read_text(encoding="utf-8")) if against.exists() else None
    if before and (shared_models := [m for m in models if m in before["generated"]]):
        print(f"\n## Against {against.as_posix()}: answers, and judge replies that changed")
        for model in shared_models:
            old, new = responses(before["generated"], model), responses(data["generated"], model)
            shared = [i for i in new if i in old]  # a case added since has nothing to compare
            same = sum(old[i] == new[i] for i in shared)
            print(f"  {model}: answers identical {same}/{len(shared)} ({len(new)} cases now)")
            olds = {
                r["id"]: JudgeRecord.model_validate(r) for r in before["judged"][model]["records"]
            }
            for b in (JudgeRecord.model_validate(r) for r in data["judged"][model]["records"]):
                a = olds.get(b.id)
                if a is not None and a.replies != b.replies:
                    print(
                        f"    {b.id}: checks {a.check_status.value} -> {b.check_status.value}; "
                        f"scores {list(a.scores.values())} -> {list(b.scores.values())}; "
                        f"tags {sorted(m.value for m in a.judge_failure_modes)} -> "
                        f"{sorted(m.value for m in b.judge_failure_modes)}"
                    )

    if LABELS.exists() and LABELLED in models:
        # The sheet labels one model's answers; the other model's judgments share its ids.
        print(f"\n## Judge vs {LABELS.as_posix()} ({LABELLED}'s answers; labeler: see the sheet)")
        judged, labels = judged_ratings(data), load_labels(LABELS)
        report = compare(judged, labels)
        for line in [*report.notes, *report.warnings]:
            print(f"  note: {line}")
        if report.matched:
            print(f"  {report.matched} labelled cases")
            for lang, dims in report.by_language.items():
                kappas = ", ".join(f"{d.value} {a.kappa_quadratic}" for d, a in dims.items())
                print(f"    {lang}: quadratic kappa {kappas}")
            for dim, a in report.dimensions.items():
                print(
                    f"    {dim.value}: n={a.n}, exact {a.exact}, within one {a.within_1}, "
                    f"quadratic kappa {a.kappa_quadratic} {a.kappa_quadratic_ci}, "
                    f"means label {a.mean_reference} / judge {a.mean_judge}"
                )
            # The cases compare() counts modes on: both sides labelled failure modes.
            both = [
                i
                for i in judged.ratings.keys() & labels.ratings.keys()
                if judged.ratings[i].failure_modes is not None
                and labels.ratings[i].failure_modes is not None
            ]
            for mode, m in report.failure_modes.items():
                if m.both or m.judge_only or m.reference_only:
                    j, lab = (
                        {i for i in both if mode in (side.ratings[i].failure_modes or ())}
                        for side in (judged, labels)
                    )
                    print(
                        f"    {mode.value} ({m.decided_by}): both {m.both}, "
                        f"judge only {sorted(j - lab)}, labels only {sorted(lab - j)}"
                    )


def judged_ratings(data: dict[str, Any]) -> Ratings:
    """The labelled model's judgments as `evalkit agree` reads a judgments file, taken
    from the results file (not the judge run on disk), with the answers they rate."""
    records = [JudgeRecord.model_validate(r) for r in data["judged"][LABELLED]["records"]]
    ratings = {
        r.id: Rating(
            id=r.id, scores=r.scores, failure_modes=frozenset(r.failure_modes), language=r.language
        )
        for r in records
        if r.ok
    }
    skipped = [r.id for r in records if not r.ok]
    texts = responses(data["generated"], LABELLED)
    return Ratings(f"{LABELLED} judgments", ratings, skipped, texts=texts)


async def run_meta(host: str, path: Path = SUITE, models: list[str] = MODELS) -> dict[str, Any]:
    async with httpx.AsyncClient(base_url=host, timeout=10) as client:
        ollama = (await client.get("/api/version")).json().get("version")
        tags = (await client.get("/api/tags")).json().get("models") or []
    digests = {t["name"]: t.get("digest") for t in tags}
    return {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "evalkit_version": __version__,
        "models": models,
        "digests": {m: digests.get(m) for m in [*models, JUDGE]},
        "judge": JUDGE,
        "judge_prompt_version": JUDGE_PROMPT_VERSION,
        "params": PARAMS.explicit(),
        "ollama_version": ollama,
        "gpu_at_start": gpu_info(),
        "python": platform.python_version(),
        "suite": path.as_posix(),
    }


async def measure(host: str, out: Path, models: list[str] = MODELS) -> dict[str, Any]:
    suite = load_suite(SUITE)
    out_dir = out.with_suffix("")  # benchmark-s6.json -> benchmark-s6/, the S6 run's OUT
    if out_dir.resolve() == OUT.resolve():
        out_dir = OUT  # relative, so an absolute --out puts no local path in the report
    answers = RESPONSES if out_dir == OUT else out_dir  # another run leaves S6's answers alone
    work = Path("runs") / out_dir.name  # caches only
    shutil.rmtree(work, ignore_errors=True)
    meta = await run_meta(host, models=models)
    generated = await generate(suite, host, work=work, models=models, answers=answers)
    judged = await judge_all(
        suite, generated, host, work=work, out_dir=out_dir, models=models, answers=answers
    )
    meta["date"] = datetime.now(UTC).isoformat(timespec="seconds")  # the end of the run
    return {
        "meta": meta,
        "generated": generated,
        "judged": judged,
        "report": write_report(suite, models, out_dir),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, help="write the results here")
    parser.add_argument("--summary", type=Path, help="recompute and print a results file")
    parser.add_argument(
        "--against", type=Path, help=f"the earlier run to diff with (default {BEFORE.as_posix()})"
    )
    parser.add_argument("--models", nargs="+", default=MODELS, help="the models under test")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    args = parser.parse_args()
    if args.against and not args.against.is_file():
        parser.error(f"--against: no such file: {args.against}")
    if args.against and args.out and args.against.resolve() == args.out.resolve():
        parser.error("--against is the file --out overwrites")
    against = args.against or BEFORE
    if args.summary:
        summary(json.loads(args.summary.read_text(encoding="utf-8")), against)
        return
    if not args.out:
        parser.error("--out or --summary is required")
    data = asyncio.run(measure(args.host, args.out, args.models))
    write_text_atomic(args.out, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    summary(data, against)


if __name__ == "__main__":
    main()
