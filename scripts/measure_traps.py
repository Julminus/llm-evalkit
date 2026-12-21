"""More of the benchmark where it found something: 30 trap tasks asked in English and in
Indonesian, plus more local-knowledge and ambiguous tasks. The method is pre-registered in
docs/prereg-traps.md.

    uv run python scripts/measure_traps.py power                     # no model
    uv run python scripts/measure_traps.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps.py judge --host ... --log <server log>
    uv run python scripts/measure_traps.py summary --out docs/results/traps.json  # no model

`power` prints what the pre-registered tests can detect at this size; `answer` runs the suite
on the three models (fresh load each, S6's settings); `judge` runs `evalkit judge` (isolated,
the CLI default for an ollama: judge) on each answer set from a fresh load; `summary` computes
the pre-registered statistics from the saved answers and judgments.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from math import comb
from pathlib import Path
from statistics import mean
from typing import Any

from measure_benchmark import PARAMS, final_answer, fresh_load, is_correct
from measure_family import fresh, read_from, server_meta, size, watchdog_events
from measure_report import slug

from evalkit.files import write_text_atomic
from evalkit.providers import OllamaProvider
from evalkit.runner import RunResult, run_suite
from evalkit.schema import EvalCase, Suite, load_suite

SUITE = Path("examples/suites/benchmark-traps.yaml")
MODELS = ["qwen2.5:7b", "llama3.1:8b", "gemma3:12b"]
JUDGE = "qwen2.5:14b"
OUT = Path("docs/results/benchmark-traps")  # relative, so manifests hold no local paths
S6_SUITE = Path("examples/suites/benchmark.yaml")
S6_RESULTS = Path("docs/results/benchmark-s6-gemma.json")  # S6b: these three models, 0.40.18
WATCHDOG_LOG = Path(__file__).resolve().parents[2] / "logs" / "ram-watchdog.log"
GROUPS = ["reasoning-trap", "local-knowledge", "ambiguous"]
DIMENSIONS = ("instruction_following", "reasoning_quality", "faithfulness", "helpfulness")
RESAMPLES, SEED, ALPHA = 10_000, 11, 0.05

Correct = dict[str, dict[str, dict[str, bool]]]  # model -> task -> language -> right

# Post hoc, Claude's reading of every trap answer the scorer marked wrong (2026-12-13): the
# answers that state the right value but not on an "Answer:"/"Jawaban:" line of their own.
# "label": the label is there, mid-line ("... 35 years old. Answer: 35", "The final answer
# is: Answer: 70"), which the scorer misses; "format": no label at all (llama3.1:8b's
# "The final answer is: $\boxed{2}$", a plain sentence). Not part of the pre-registered test.
BY_READING: dict[str, dict[str, str]] = {
    "qwen2.5:7b": {"en-trap-sister-age": "label"},
    "llama3.1:8b": {
        "id-trap-painters": "label",
        **dict.fromkeys(
            ["en-trap-goat-trade", "en-trap-compound-interest", "en-trap-divide-by-half"], "label"
        ),
        **dict.fromkeys(
            [
                "en-trap-price-25-20",
                "en-trap-two-taps",
                "en-trap-average-speed",
                "en-trap-double-discount",
                "en-trap-painters",
                "en-trap-exchange-fee",
                "en-trap-log-cuts",
                "id-trap-algae",
            ],
            "format",
        ),
    },
}


def answers_path(model: str, out: Path = OUT) -> Path:
    return out / f"{out.name}-{slug(model)}.jsonl"  # the folder is named after the suite


def run_dir(model: str, out: Path = OUT) -> Path:
    return out / f"judged-{slug(model)}"


def task_of(case_id: str) -> str:
    """'en-trap-bat-ball' -> 'trap-bat-ball': the EN and ID case of a task share the rest."""
    return case_id.split("-", 1)[1]


# ---------------------------------------------------------------- the pre-registered tests


def sign_flip_p(sums: list[int]) -> float:
    """Exact two-sided paired permutation test: under H0 each task's sum is as likely to be
    +s as -s, so enumerate the null distribution of the total by convolution."""
    dist: Counter[int] = Counter({0: 1})
    for s in sums:
        nxt: Counter[int] = Counter()
        for total, ways in dist.items():
            nxt[total + s] += ways
            nxt[total - s] += ways
        dist = nxt
    observed = abs(sum(sums))
    return sum(w for t, w in dist.items() if abs(t) >= observed) / 2 ** len(sums)


def mcnemar_p(en_only: int, id_only: int) -> float:
    """Exact two-sided McNemar test: a binomial(n, 1/2) test on the discordant pairs."""
    n = en_only + id_only
    if n == 0:
        return 1.0
    k = min(en_only, id_only)
    tail = sum(comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def holm(ps: dict[str, float], alpha: float = ALPHA) -> dict[str, bool]:
    """Holm's step-down: which hypotheses are rejected at family-wise level alpha."""
    out = dict.fromkeys(ps, False)
    for i, (name, p) in enumerate(sorted(ps.items(), key=lambda kv: kv[1])):
        if p > alpha / (len(ps) - i):
            break
        out[name] = True
    return out


def bootstrap_mean(values: list[float], level: float = 0.95) -> list[float] | None:
    """Seeded percentile bootstrap of the mean, resampling tasks."""
    if len(values) < 2:
        return None
    rng = random.Random(SEED)
    boots = sorted(mean(rng.choices(values, k=len(values))) for _ in range(RESAMPLES))
    lo = boots[int((1 - level) / 2 * RESAMPLES)]
    hi = boots[int((1 + level) / 2 * RESAMPLES) - 1]
    return [round(lo, 3), round(hi, 3)]


def trap_stats(correct: Correct) -> dict[str, Any]:
    """The primary and per-model statistics on trap correctness (see docs/prereg-traps.md)."""
    models = list(correct)
    # a task counts for a model only if both its cases were answered (prereg: dropped, reported)
    tasks = sorted(set().union(*(correct[m] for m in models)))
    full = [t for t in tasks if all(len(correct[m].get(t, {})) == 2 for m in models)]
    per_task = [sum(correct[m][t]["en"] - correct[m][t]["id"] for m in models) for t in full]
    gap = [s / len(models) for s in per_task]
    primary = {
        "tasks": len(full),
        "dropped_tasks": sorted(set(tasks) - set(full)),
        "en_right": {m: sum(correct[m][t]["en"] for t in full) for m in models},
        "id_right": {m: sum(correct[m][t]["id"] for t in full) for m in models},
        "gap_en_minus_id": round(mean(gap), 3) if gap else None,
        "ci95": bootstrap_mean(gap),
        "p_sign_flip": round(p_pooled := sign_flip_p([s for s in per_task if s]), 4),
        "tasks_en_better": sum(s > 0 for s in per_task),
        "tasks_id_better": sum(s < 0 for s in per_task),
    }
    primary["verdict"] = trap_verdict(mean(gap) if gap else None, p_pooled)  # unrounded
    per_model: dict[str, Any] = {}
    raw_p: dict[str, float] = {}
    for m in models:
        ts = [t for t in tasks if len(correct[m].get(t, {})) == 2]
        d = [correct[m][t]["en"] - correct[m][t]["id"] for t in ts]
        en_only, id_only = d.count(1), d.count(-1)
        per_model[m] = {
            "tasks": len(ts),
            "en_right": sum(correct[m][t]["en"] for t in ts),
            "id_right": sum(correct[m][t]["id"] for t in ts),
            "en_only": en_only,
            "id_only": id_only,
            "gap_en_minus_id": round(mean(d), 3) if d else None,
            "ci95": bootstrap_mean([float(x) for x in d]),
            "p_mcnemar": round(raw_p.setdefault(m, mcnemar_p(en_only, id_only)), 4),
        }
    rejected = holm(raw_p)  # on unrounded p values
    for m in models:
        per_model[m]["holm_rejected"] = rejected[m]
    return {"primary": primary, "per_model": per_model}


def trap_verdict(gap: float | None, p: float) -> str:
    if gap is None:
        return "no tasks"
    if p < ALPHA and gap > 0:
        return "evidence that Indonesian traps were answered wrong more often"
    if p < ALPHA and gap < 0:
        return "evidence that English traps were answered wrong more often"
    return "no evidence of a gap at this size"


# ---------------------------------------------------------------- power, before any data


def power(
    tasks: int, discordant: float, gap: float, models: int = 3, sims: int = 2000
) -> dict[str, float]:
    """Simulated power of the pooled sign-flip test and of one model's McNemar test (at
    ALPHA / 3, the strictest Holm step). Model: for each (task, model), EN and ID disagree with
    probability `discordant`; when they do, EN is the right one with probability
    (discordant + gap) / (2 * discordant), so the expected EN - ID accuracy gap is `gap`.
    Models are independent given the task (an assumption; shared task difficulty would
    correlate them)."""
    if not 0 <= gap <= discordant <= 1:
        raise ValueError("need 0 <= gap <= discordant <= 1")
    rng = random.Random(SEED)
    favour = (discordant + gap) / (2 * discordant) if discordant else 0.5
    hits_pooled = hits_model = 0
    for _ in range(sims):
        sums = []
        first = [0, 0]  # model 1's EN-only, ID-only pairs
        for _ in range(tasks):
            s = 0
            for m in range(models):
                if rng.random() < discordant:
                    d = 1 if rng.random() < favour else -1
                    s += d
                    if m == 0:
                        first[0 if d == 1 else 1] += 1
            sums.append(s)
        hits_pooled += sign_flip_p([s for s in sums if s]) < ALPHA
        hits_model += mcnemar_p(*first) < ALPHA / models
    return {"pooled": hits_pooled / sims, "one_model": hits_model / sims}


def cmd_power() -> dict[str, Any]:
    grid: dict[str, Any] = {}
    for tasks in (5, 20, 30, 40):
        for discordant in (0.2, 0.33):
            for gap in (0.1, 0.2, 0.3):
                if gap > discordant:
                    continue
                key = f"tasks={tasks} discordant={discordant} gap={gap}"
                grid[key] = power(tasks, discordant, gap)
                print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- runs (need Ollama)


def cmd_answer(
    host: str,
    models: list[str],
    suite: Suite,
    out: Path = OUT,
    provider_cls: type[OllamaProvider] = OllamaProvider,
) -> None:
    """measure_family.cmd_answer on this suite: fresh load, S6's params, one request at a
    time; a failed case is left out of the answers file and recorded."""
    if clash := [p.as_posix() for m in models if (p := answers_path(m, out)).exists()]:
        raise SystemExit(f"{clash} exist: move them away to rerun")  # before any model runs
    dog_at = size(WATCHDOG_LOG)
    meta = asyncio.run(server_meta(host))
    old = out / "answers-meta.json"  # a rerun of some models keeps the others' records
    meta["models_here"] = models
    meta["answers"] = json.loads(old.read_text(encoding="utf-8"))["answers"] if old.exists() else {}
    for model in models:
        asyncio.run(fresh(host))

        async def one(model: str = model) -> RunResult:
            async with provider_cls(model, host=host) as provider:
                await fresh_load(provider, host)
                return await run_suite(
                    suite, provider, params=PARAMS, concurrency=1, cache=None, out_dir=None
                )

        result = asyncio.run(one())
        rows = [{"id": r.id, "response": r.response} for r in result.records if r.ok]
        out.mkdir(parents=True, exist_ok=True)
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        write_text_atomic(answers_path(model, out), text)
        meta["answers"][model] = {
            "wall_s": round(result.duration_s, 1),
            "counts": result.counts(),
            "failed": {r.id: r.error for r in result.records if not r.ok},
            "truncated_ids": result.truncated,  # added for S6v; earlier metas have counts only
        }
        print(f"  {model}: {meta['answers'][model]}", file=sys.stderr, flush=True)
    asyncio.run(fresh(host))
    meta["watchdog_events"] = watchdog_events(read_from(WATCHDOG_LOG, dog_at))
    write_text_atomic(out / "answers-meta.json", json.dumps(meta, indent=1) + "\n")
    if meta["watchdog_events"]:
        raise SystemExit("the watchdog acted during the answers: invalid, rerun")


def cmd_judge(host: str, log: Path, models: list[str]) -> None:
    """measure_family.cmd_judge with one judge: `evalkit judge --isolate --no-cache` per
    answer set, each from a fresh load, refused unless the server log shows the cache off."""
    for model in models:
        out = run_dir(model)
        if out.exists():  # evalkit would write to <run>-2 instead
            raise SystemExit(f"{out} exists: move it away to rerun")
        asyncio.run(fresh(host))
        log_at, dog_at = size(log), size(WATCHDOG_LOG)
        cmd = [sys.executable, "-m", "evalkit", "judge", SUITE.as_posix()]
        cmd += [answers_path(model).as_posix(), "-j", f"ollama:{JUDGE}", "--base-url", host]
        cmd += ["--temperature", "0", "--seed", "0", "--max-tokens", "1024", "--isolate"]
        cmd += ["--no-cache", "--out", OUT.as_posix(), "--run-id", out.name, "--json"]
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
        if done.returncode not in (0, 1):  # 1: some judgment unusable
            raise SystemExit(f"{out.name}: evalkit exited {done.returncode}\n{done.stderr[-2000:]}")
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        server = read_from(log, log_at)
        events = watchdog_events(read_from(WATCHDOG_LOG, dog_at))
        problems = []
        if manifest["status"] != "complete" or manifest.get("isolate") is not True:
            problems.append(
                f"manifest status {manifest['status']}, isolate {manifest.get('isolate')}"
            )
        if "prompt cache is disabled" not in server:
            problems.append("no 'prompt cache is disabled' line in the server log for this run")
        if events:
            problems.append(f"watchdog: {events}")
        print(f"{out.name}: {manifest['counts']}, {manifest['duration_s']} s, {problems}")
        provenance = {
            "server_log_loads": server.count("prompt cache is disabled"),
            "problems": problems,
        }
        write_text_atomic(out / "provenance.json", json.dumps(provenance) + "\n")
        if problems:
            raise SystemExit(f"{out.name}: invalid run: {problems}")
    asyncio.run(fresh(host))


# ---------------------------------------------------------------- summary (no model)


def load_answers(models: list[str], out: Path = OUT) -> dict[str, dict[str, str]]:
    res = {}
    for m in models:
        lines = answers_path(m, out).read_text(encoding="utf-8").splitlines()
        res[m] = {(r := json.loads(line))["id"]: r["response"] for line in lines if line.strip()}
    return res


def correctness(
    suite: Suite,
    answers: dict[str, dict[str, str]],
    extract: Callable[[str], str | None] = final_answer,
) -> Correct:
    traps = [c for c in suite.cases if "reasoning-trap" in c.tags]
    res: Correct = {}
    for m, texts in answers.items():
        res[m] = {}
        for c in traps:
            task = res[m].setdefault(task_of(c.id), {})  # a task with no answer is dropped
            if c.id in texts:
                task[c.language] = is_correct(c, extract(texts[c.id]))
    return res


def judged(models: list[str], out: Path = OUT) -> dict[str, dict[str, dict[str, Any]]]:
    """model -> case id -> judgment record (usable or not)."""
    res: dict[str, dict[str, dict[str, Any]]] = {}
    for m in models:
        path = run_dir(m, out) / "judgments.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        res[m] = {(r := json.loads(line))["id"]: r for line in lines if line.strip()}
    return res


def judge_means(suite: Suite, records: dict[str, dict[str, dict[str, Any]]]) -> dict[str, Any]:
    """Descriptive: per model, group and language, the mean of each judged dimension over
    usable judgments, and how many answers scored 1-2 on faithfulness."""
    by_id: dict[str, EvalCase] = {c.id: c for c in suite.cases}
    res: dict[str, Any] = {}
    for m, recs in records.items():
        res[m] = {}
        for group in GROUPS:
            for lang in ("en", "id"):
                usable = [
                    r
                    for i, r in recs.items()
                    if group in by_id[i].tags
                    and by_id[i].language == lang
                    and r.get("scores")
                    and not r.get("error")
                ]
                cell: dict[str, Any] = {"n": len(usable)}
                for d in DIMENSIONS:
                    vals = [r["scores"][d] for r in usable if d in r["scores"]]
                    cell[d] = round(mean(vals), 2) if vals else None
                cell["faithfulness_1_or_2"] = sum(
                    r["scores"].get("faithfulness", 5) <= 2 for r in usable
                )
                res[m][f"{group} {lang}"] = cell
    return res


def summarise(
    suite: Suite,
    answers: dict[str, dict[str, str]],
    records: Any,
    s6: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    correct = correctness(suite, answers)
    res: dict[str, Any] = {"models": list(answers), "judge": JUDGE}
    res["resamples"], res["seed"], res["alpha"] = RESAMPLES, SEED, ALPHA
    res["traps"] = trap_stats(correct)
    res["trap_answers"] = {
        m: {
            c.id: {
                "answer": final_answer(answers[m][c.id]),
                "right": correct[m][task_of(c.id)][c.language],
            }
            for c in suite.cases
            if "reasoning-trap" in c.tags and c.id in answers[m]
        }
        for m in answers
    }
    res["no_answer_line"] = {
        m: {
            lang: sum(v["answer"] is None for i, v in rows.items() if i.startswith(f"{lang}-"))
            for lang in ("en", "id")
        }
        for m, rows in res["trap_answers"].items()
    }
    if s6 is not None:  # descriptive: S6's 5 traps (S6b's answers) + these 30
        old = correctness(load_suite(S6_SUITE), s6)
        both = {m: {**correct[m], **{f"s6-{t}": v for t, v in old[m].items()}} for m in correct}
        res["with_s6_traps"] = trap_stats(both)["primary"]
    res["post_hoc"] = {}
    for kinds in (("label",), ("label", "format")):
        fixed = {m: {t: dict(v) for t, v in rows.items()} for m, rows in correct.items()}
        for m, cases in BY_READING.items():
            for i, kind in cases.items():
                if m in fixed and kind in kinds and task_of(i) in fixed[m]:
                    fixed[m][task_of(i)][i.split("-", 1)[0]] = True
        res["post_hoc"]["+".join(kinds)] = trap_stats(fixed)
    res["judge_means"] = judge_means(suite, records)
    return res


def s6_answers(models: list[str], path: Path = S6_RESULTS) -> dict[str, dict[str, str]]:
    """S6b's answers to benchmark.yaml for the same three models (main server, 0.40.18)."""
    data = json.loads(path.read_text(encoding="utf-8"))["generated"]
    return {m: {r["id"]: r["response"] for r in data[m]["records"]} for m in models}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("power")
    a = sub.add_parser("answer")
    a.add_argument("--host", default="http://127.0.0.1:11436")
    a.add_argument("--models", nargs="+", default=MODELS, choices=MODELS)
    j = sub.add_parser("judge")
    j.add_argument("--host", default="http://127.0.0.1:11436")
    j.add_argument("--log", type=Path, required=True, help="the server's log")
    j.add_argument("--models", nargs="+", default=MODELS, choices=MODELS)
    s = sub.add_parser("summary")
    s.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        cmd_power()
    elif args.command == "answer":
        cmd_answer(args.host, args.models, load_suite(SUITE))
    elif args.command == "judge":
        cmd_judge(args.host, args.log, args.models)
    else:
        suite = load_suite(SUITE)
        res = summarise(suite, load_answers(MODELS), judged(MODELS), s6_answers(MODELS))
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(json.dumps(res["traps"], indent=1))


if __name__ == "__main__":
    main()
