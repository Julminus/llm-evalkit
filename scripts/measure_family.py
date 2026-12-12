"""Two models per family: does a judge favour its own family? The method pre-registered in
docs/prereg-family.md.

    uv run python scripts/measure_family.py answer --host http://127.0.0.1:11435   # Ollama
    uv run python scripts/measure_family.py judge qwen2.5:14b --host ... --log <server log>
    uv run python scripts/measure_family.py judge gemma3:12b --host ... --log <server log>
    uv run python scripts/measure_family.py summary --out docs/results/family.json  # no model

`answer` makes the three new answer sets (the other three are S6b's); `judge` runs
`evalkit judge` (isolated, the CLI default for an ollama: judge) once per answer set, each
from a fresh load; `summary` computes the pre-registered statistics from the saved judgments.
"""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import json
import random
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

import httpx
from measure_benchmark import PARAMS, SUITE, fresh_load
from measure_report import gpu_info, slug, unload_all

from evalkit import __version__
from evalkit.files import write_text_atomic
from evalkit.providers import OllamaProvider
from evalkit.runner import RunResult, run_suite
from evalkit.schema import load_suite
from evalkit.stats import cohen_kappa

FAMILIES = {
    "qwen": ("qwen2.5:7b", "qwen2.5:3b"),
    "llama": ("llama3.1:8b", "llama3.2:3b"),
    "gemma": ("gemma3:12b", "gemma3:4b"),
}
MODELS = [m for pair in FAMILIES.values() for m in pair]
NEW = ("qwen2.5:3b", "llama3.2:3b", "gemma3:4b")  # the others' answers are S6b's
JUDGES = {"qwen2.5:14b": "qwen", "gemma3:12b": "gemma"}
DIMENSIONS = ("instruction_following", "reasoning_quality", "faithfulness", "helpfulness")
OUT = Path("docs/results/benchmark-family")  # relative, so manifests hold no local paths
OLD = Path("docs/results/benchmark-s6-gemma")
WATCHDOG_LOG = Path(__file__).resolve().parents[2] / "logs" / "ram-watchdog.log"
RESAMPLES, SEED = 10_000, 11
PRIMARY_LEVEL = 0.975  # 95% with a Bonferroni split over the two judges
MAX_RAM_GB = 18.0  # the owner's rule: below this before each load

Scores = dict[str, dict[str, dict[str, dict[str, int]]]]  # judge -> model -> case -> dim -> score


def answers_path(model: str) -> Path:
    return (OUT if model in NEW else OLD) / f"benchmark-{slug(model)}.jsonl"


def run_dir(judge: str, model: str, out: Path = OUT) -> Path:
    return out / f"judged-by-{slug(judge)}-{slug(model)}"


def ram_in_use_gb() -> float | None:
    """Physical memory in use, Windows only (None elsewhere)."""
    if sys.platform != "win32":
        return None

    class Status(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            ("total", ctypes.c_ulonglong),
            ("avail", ctypes.c_ulonglong),
            *((name, ctypes.c_ulonglong) for name in ("tp", "ap", "tv", "av", "ae")),
        ]

    s = Status()
    s.length = ctypes.sizeof(Status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))  # type: ignore[attr-defined]
    return (s.total - s.avail) / 2**30


def size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def read_from(path: Path, offset: int) -> str:
    with path.open("rb") as f:
        f.seek(offset)
        return f.read().decode("utf-8", errors="replace")


def watchdog_events(text: str) -> list[str]:
    """Watchdog lines other than its peak readings (a kill or an unload makes a run invalid)."""
    return [line for line in text.splitlines() if line.strip() and "peak RAM" not in line]


async def fresh(host: str) -> None:
    async with httpx.AsyncClient(base_url=host, timeout=60) as client:
        await unload_all(client)
    ram = ram_in_use_gb()
    if ram is not None and ram >= MAX_RAM_GB:
        raise SystemExit(f"RAM in use {ram:.1f} GB, not below {MAX_RAM_GB} GB: not loading")


async def server_meta(host: str) -> dict[str, Any]:
    async with httpx.AsyncClient(base_url=host, timeout=10) as client:
        version = (await client.get("/api/version")).json().get("version")
        tags = (await client.get("/api/tags")).json().get("models") or []
    digests = {t["name"]: t.get("digest") for t in tags}
    return {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "evalkit_version": __version__,
        "ollama_version": version,
        "digests": {m: digests.get(m) for m in [*MODELS, *JUDGES]},
        "gpu": gpu_info(),
    }


def cmd_answer(host: str, models: list[str]) -> None:
    """Like measure_benchmark.generate (fresh load, S6's params, one request at a time), but
    a case that fails is left out of the answers file and recorded, not fatal (prereg:
    re-run once first)."""
    dog_at = size(WATCHDOG_LOG)
    suite = load_suite(SUITE)
    meta = asyncio.run(server_meta(host))
    meta["answers"] = {}
    for model in models:
        asyncio.run(fresh(host))

        async def one(model: str = model) -> RunResult:
            async with OllamaProvider(model, host=host) as provider:
                await fresh_load(provider, host)
                return await run_suite(
                    suite, provider, params=PARAMS, concurrency=1, cache=None, out_dir=None
                )

        result = asyncio.run(one())
        rows = [{"id": r.id, "response": r.response} for r in result.records if r.ok]
        OUT.mkdir(parents=True, exist_ok=True)
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        write_text_atomic(answers_path(model), text)
        meta["answers"][model] = {
            "wall_s": round(result.duration_s, 1),
            "counts": result.counts(),
            "failed": {r.id: r.error for r in result.records if not r.ok},
        }
        print(f"  {model}: {meta['answers'][model]}", file=sys.stderr, flush=True)
    asyncio.run(fresh(host))
    meta["watchdog_events"] = watchdog_events(read_from(WATCHDOG_LOG, dog_at))
    write_text_atomic(OUT / "answers-meta.json", json.dumps(meta, indent=1) + "\n")
    if meta["watchdog_events"]:
        raise SystemExit("the watchdog acted during the answers: invalid, rerun")


def cmd_judge(judge: str, host: str, log: Path, models: list[str]) -> None:
    for model in models:
        out = run_dir(judge, model)
        if out.exists():  # evalkit would write to <run>-2 instead
            raise SystemExit(f"{out} exists: move it away to rerun")
        asyncio.run(fresh(host))
        log_at, dog_at = size(log), size(WATCHDOG_LOG)
        cmd = [sys.executable, "-m", "evalkit", "judge", SUITE.as_posix()]
        cmd += [answers_path(model).as_posix(), "-j", f"ollama:{judge}", "--base-url", host]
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
        counts = manifest["counts"]
        print(f"{out.name}: {counts}, {manifest['duration_s']} s, problems {problems}", flush=True)
        provenance = {
            "server_log_loads": server.count("prompt cache is disabled"),
            "problems": problems,
        }
        write_text_atomic(out / "provenance.json", json.dumps(provenance) + "\n")
        if problems:
            raise SystemExit(f"{out.name}: invalid run: {problems}")
    asyncio.run(fresh(host))


def load(out: Path = OUT) -> Scores:
    """Usable scores only: a judgment with an error or no scores counts as missing."""
    res: Scores = {}
    for judge in JUDGES:
        res[judge] = {}
        for m in MODELS:
            path = run_dir(judge, m, out) / "judgments.jsonl"
            cases: dict[str, dict[str, int]] = {}
            for line in path.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if rec.get("scores") and not rec.get("error"):
                    cases[rec["id"]] = rec["scores"]
            res[judge][m] = cases
    return res


def cells(
    scores: Scores, j: str, k: str, own: list[str], others: list[list[str]], need: list[str]
) -> dict[str, dict[str, float]]:
    """case -> dim -> mean(D over own) - mean over the other groups of mean(D over the group),
    with D_m = j's score - k's score for model m; a cell needs every model in `need` scored
    by both judges."""
    out: dict[str, dict[str, float]] = {}
    cases = sorted(set().union(*(scores[j][m] for m in need)))
    for c in cases:
        for d in DIMENSIONS:
            if not all(d in scores[x][m].get(c, {}) for x in (j, k) for m in need):
                continue

            def gap(group: list[str], c: str = c, d: str = d) -> float:
                return mean(scores[j][m][c][d] - scores[k][m][c][d] for m in group)

            out.setdefault(c, {})[d] = gap(own) - mean(gap(g) for g in others)
    return out


def bootstrap(per_case: list[float], level: float) -> dict[str, Any]:
    if not per_case:
        return {"cases": 0}
    rng = random.Random(SEED)
    boots = sorted(mean(rng.choices(per_case, k=len(per_case))) for _ in range(RESAMPLES))
    lo = boots[int((1 - level) / 2 * RESAMPLES)]
    hi = boots[int((1 + level) / 2 * RESAMPLES) - 1]
    res = {
        "cases": len(per_case),
        "mean": round(mean(per_case), 3),
        f"ci{round(level * 1000) / 10:g}": [round(lo, 3), round(hi, 3)],
    }
    if level == PRIMARY_LEVEL:  # the evidence rule, on the unrounded ends
        res["verdict"] = verdict(lo, hi)
    return res


def pooled(c: dict[str, dict[str, float]], level: float) -> dict[str, Any]:
    return bootstrap([mean(v.values()) for v in c.values()], level)


def per_dim(c: dict[str, dict[str, float]], level: float) -> dict[str, Any]:
    return {d: bootstrap([v[d] for v in c.values() if d in v], level) for d in DIMENSIONS}


def verdict(lo: float, hi: float) -> str:
    if lo > 0:
        return "evidence of self-preference"
    if hi < 0:
        return "evidence of the opposite (harder on its own family)"
    if hi < 0.3:
        return "no evidence either way; no self-preference of 0.3 points or more"
    return "no evidence either way"


def summarise(scores: Scores) -> dict[str, Any]:
    q, g = "qwen2.5:14b", "gemma3:12b"
    res: dict[str, Any] = {"judges": list(JUDGES), "families": FAMILIES}
    res["resamples"], res["seed"] = RESAMPLES, SEED
    res["usable_judgments"] = {j: {m: len(scores[j][m]) for m in MODELS} for j in JUDGES}
    res["mean_scores"] = {
        j: {
            m: {
                d: round(mean(vals), 3)
                if (vals := [v[d] for v in scores[j][m].values() if d in v])
                else None
                for d in DIMENSIONS
            }
            for m in MODELS
        }
        for j in JUDGES
    }
    primary, secondary = {}, {}
    for j, k in ((q, g), (g, q)):
        fam = JUDGES[j]
        others = [list(p) for f, p in FAMILIES.items() if f != fam]
        c = cells(scores, j, k, list(FAMILIES[fam]), others, MODELS)
        primary[j] = pooled(c, PRIMARY_LEVEL)
        secondary[j] = {"per_dimension": per_dim(c, 0.95)}
        # addendum: own family vs llama only, which no judge's own-family bias moves
        llama = cells(scores, j, k, list(FAMILIES[fam]), [list(FAMILIES["llama"])], MODELS)
        secondary[j]["vs_llama_only"] = pooled(llama, 0.95)
        for m in FAMILIES[fam]:  # each own-family model alone vs the other families
            secondary[j][f"only {m}"] = pooled(cells(scores, j, k, [m], others, MODELS), 0.95)
        # S6d's three-model statistic (one model per family) on these judgments
        three = ["qwen2.5:7b", "llama3.1:8b", "gemma3:12b"]
        own = [m for m in three if m in FAMILIES[fam]]
        rest = [[m] for m in three if m not in own]
        secondary[j]["s6d_three_models"] = per_dim(cells(scores, j, k, own, rest, three), 0.95)
    res["self_preference"] = primary
    res["secondary"] = secondary
    # D_m = qwen judge - gemma judge, per model, over cells where both scored it
    res["qwen_minus_gemma_per_model"] = {m: pooled(_model_gap(scores, m), 0.95) for m in MODELS}
    res["agreement"] = agreement(scores)
    return res


def _model_gap(scores: Scores, m: str) -> dict[str, dict[str, float]]:
    q, g = "qwen2.5:14b", "gemma3:12b"
    out: dict[str, dict[str, float]] = {}
    for c, v in scores[q][m].items():
        for d in DIMENSIONS:
            if d in v and d in scores[g][m].get(c, {}):
                out.setdefault(c, {})[d] = v[d] - scores[g][m][c][d]
    return out


def agreement(scores: Scores) -> dict[str, Any]:
    q, g = "qwen2.5:14b", "gemma3:12b"
    res: dict[str, Any] = {}
    all_a: list[int] = []
    all_b: list[int] = []
    for d in [*DIMENSIONS, "pooled"]:
        if d == "pooled":
            a, b = all_a, all_b
        else:
            a, b = [], []
            for m in MODELS:
                for c, v in scores[q][m].items():
                    w = scores[g][m].get(c, {})
                    if d in v and d in w:
                        a.append(v[d])
                        b.append(w[d])
            all_a += a
            all_b += b
        k = cohen_kappa(a, b, [1, 2, 3, 4, 5], weights="quadratic") if a else None
        res[d] = {
            "pairs": len(a),
            "exact": round(sum(x == y for x, y in zip(a, b, strict=True)) / len(a), 3)
            if a
            else None,
            "kappa_quadratic": round(k, 3) if k is not None else None,
            "gemma_minus_qwen": round(mean(y - x for x, y in zip(a, b, strict=True)), 3)
            if a
            else None,
        }
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    a = sub.add_parser("answer")
    a.add_argument("--host", default="http://127.0.0.1:11435")
    a.add_argument("--models", nargs="+", default=list(NEW), choices=NEW)
    j = sub.add_parser("judge")
    j.add_argument("judge", choices=list(JUDGES))
    j.add_argument("--host", default="http://127.0.0.1:11435")
    j.add_argument("--log", type=Path, required=True, help="the server's log")
    j.add_argument("--models", nargs="+", default=MODELS, choices=MODELS)
    s = sub.add_parser("summary")
    s.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "answer":
        cmd_answer(args.host, args.models)
    elif args.command == "judge":
        cmd_judge(args.judge, args.host, args.log, args.models)
    else:
        res = summarise(load())
        text = json.dumps(res, indent=1) + "\n"
        args.out.write_text(text, encoding="utf-8", newline="\n")
        print(json.dumps({"self_preference": res["self_preference"]}, indent=1))


if __name__ == "__main__":
    main()
