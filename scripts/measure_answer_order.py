"""Do answers depend on the request before them with the prompt cache off, and does
`evalkit run --isolate` change any? As pre-registered in docs/prereg-answer-order.md.

    uv run python scripts/measure_answer_order.py run O1 R I1 IR O2 --host http://127.0.0.1:11435 \
        --log <that server's log>                                        # needs Ollama
    uv run python scripts/measure_answer_order.py run H1 H2 --host http://127.0.0.1:11436 --log ...
    uv run python scripts/measure_answer_order.py analyse                # no model

`run` drives the `evalkit run` CLI with the answer-drift test's settings (qwen2.5:7b, the
benchmark suite, temperature 0, seed 0, 1,024 tokens, -c 1, --no-cache) once per condition and
writes docs/results/answer-order/<condition>/ (the run, plus server-log.json: what the server's
log says happened during it). A fresh condition first unloads every model on the server; H2
runs on the warm server H1 left. A condition is refused (exit 1, nothing kept as valid) unless
the log shows the expected number of model loads and the memory watchdog took no action.
`analyse` compares the saved runs and writes docs/results/answer-order.json.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
import yaml
from measure_report import unload_all

from evalkit.files import write_text_atomic
from evalkit.schema import load_suite

SUITE = Path("examples/suites/benchmark.yaml")
OUT = Path("docs/results/answer-order")
REVERSED_SUITE = OUT / "benchmark-reversed.yaml"
RESULT = Path("docs/results/answer-order.json")
DRIFT_F0 = Path("docs/results/answer-drift/F0")
WATCHDOG_LOG = Path("E:/Claude/portfolio-sprint/logs/ram-watchdog.log")
MODEL = "qwen2.5:7b"
# condition: (fresh load first, reversed order, --isolate)
CONDITIONS = {
    "O1": (True, False, False),
    "R": (True, True, False),
    "I1": (True, False, True),
    "IR": (True, True, True),
    "O2": (True, False, False),
    "H1": (True, False, False),  # H: the positive control, on a server with the cache on
    "H2": (False, False, False),
}
PAIRS = [("O1", "O2"), ("O1", "R"), ("O1", "I1"), ("I1", "IR"), ("H1", "H2"), ("F0", "O1")]
PAIRS += [("O1", "H1"), ("R", "IR"), ("O1", "IR"), ("W1", "H2")]  # W1: answer-drift's warm run


def write_reversed_suite(src: Path = SUITE, dst: Path = REVERSED_SUITE) -> Path:
    """The suite with its cases in reverse order; refuses if anything but the order changed."""
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    data["cases"] = data["cases"][::-1]
    head = (
        f"# {src.as_posix()} with its cases in reverse order (scripts/measure_answer_order.py).\n"
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(dst, head + yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
    a, b = load_suite(src), load_suite(dst)
    if [c.model_dump() for c in a.cases] != [c.model_dump() for c in b.cases][::-1]:
        raise SystemExit(f"{dst}: the reversed suite's cases differ from {src}'s")
    return dst


def read_from(path: Path, offset: int) -> str:
    with path.open("rb") as f:
        f.seek(offset)
        return f.read().decode("utf-8", errors="replace")


def size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def log_summary(text: str) -> dict[str, Any]:
    """What a stretch of the server's log says: model loads, cache setting, per-request reuse."""
    return {
        "model loads": text.count('msg="starting llama-server"'),
        "prompt cache is disabled": text.count("prompt cache is disabled"),
        "prompt cache is enabled": text.count("prompt cache is enabled"),
        "requests": text.count("new prompt, n_ctx_slot"),
        # each request's first "cached n_tokens": a prompt longer than one batch logs one more
        # per batch (the shared start plus 512, ...), and a repeated prompt logs it 3 lines on
        "cached n_tokens per request": [
            int(n)
            for _, n in re.findall(
                r"task (\d+) \| new prompt.*?task \1 \| cached n_tokens = (\d+)", text, re.S
            )
        ],
        "prompt tokens per request": [
            int(n) for n in re.findall(r"new prompt, n_ctx_slot.*task\.n_tokens = (\d+)", text)
        ],
        "restores from the prompt cache (found better prompt)": text.count("found better prompt"),
        "restores of an identical prompt (f_sim 1.000)": len(
            re.findall(r"found better prompt.*f_sim = 1\.000", text)
        ),
    }


# fields log_summary/run added after the saved runs of 2026-12-13 were made
LATER_FIELDS = ("prompt cache is enabled", "host", "server log")


def check(
    condition: str,
    summary: dict[str, Any],
    watchdog: str,
    h1: dict[str, Any] | None = None,
    requests: int = 40,
) -> list[str]:
    """Why a condition's run is invalid ([] if it is valid). h1: H1's summary, for H2 (same
    server); requests: what the run sent, not counting --isolate's throwaways. A field in
    LATER_FIELDS missing from a saved summary is not checked."""
    fresh, _, isolate = CONDITIONS[condition]
    problems = []
    if summary["model loads"] != int(fresh):
        problems.append(f"{summary['model loads']} model loads, expected {int(fresh)}")
    # the condition, not the server, says which cache setting it needs (H: cache on)
    on = condition.startswith("H")
    for setting, want in (("disabled", not on), ("enabled", on)):
        n = summary.get(f"prompt cache is {setting}")
        if n is not None and n != summary["model loads"] * want:
            problems.append(f"'prompt cache is {setting}' on {n} loads")
    for key in ("host", "server log"):
        if condition == "H2" and h1 and key in h1 and key in summary and h1[key] != summary[key]:
            problems.append(f"{key} {summary[key]!r}, H1's was {h1[key]!r}")
    if summary["requests"] != requests * (2 if isolate else 1):
        problems.append(f"{summary['requests']} requests in the log")
    if "LIMIT" in watchdog:
        problems.append("the memory watchdog acted")
    return problems


async def loaded(host: str) -> list[str]:
    async with httpx.AsyncClient(base_url=host, timeout=30) as client:
        return [m["name"] for m in (await client.get("/api/ps")).json().get("models") or []]


async def unload(host: str) -> None:
    async with httpx.AsyncClient(base_url=host, timeout=60) as client:
        await unload_all(client)


def run(condition: str, host: str, log: Path) -> None:
    fresh, reverse, isolate = CONDITIONS[condition]
    for path in (log, WATCHDOG_LOG):  # read after the run: a missing one would waste it
        if not path.exists():
            raise SystemExit(f"{path} does not exist")
    if (OUT / condition).exists():  # evalkit would write to <condition>-2 instead
        raise SystemExit(f"{OUT / condition} exists: move it away to rerun {condition}")
    if fresh:
        asyncio.run(unload(host))
    elif MODEL not in asyncio.run(loaded(host)):
        raise SystemExit(f"{condition}: needs the model still loaded from the run before")
    suite = write_reversed_suite() if reverse else SUITE
    log_at, dog_at = size(log), size(WATCHDOG_LOG)
    cmd = [sys.executable, "-m", "evalkit", "run", suite.as_posix(), "-p", f"ollama:{MODEL}"]
    cmd += ["--base-url", host, "--temperature", "0", "--seed", "0", "--max-tokens", "1024"]
    cmd += ["-c", "1", "--no-cache", "--out", OUT.as_posix(), "--run-id", condition, "--json"]
    cmd += ["--isolate"] if isolate else []
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
    if done.returncode not in (0, 1):  # 1 only means some case failed its checks
        raise SystemExit(f"{condition}: evalkit exited {done.returncode}\n{done.stderr[-2000:]}")
    still = asyncio.run(loaded(host))
    summary = log_summary(read_from(log, log_at))
    summary["model still loaded after the run"] = still
    summary["host"], summary["server log"] = host, log.resolve().as_posix()
    h1 = OUT / "H1" / "server-log.json"
    h1_summary = json.loads(h1.read_text(encoding="utf-8")) if h1.exists() else None
    problems = check(condition, summary, read_from(WATCHDOG_LOG, dog_at), h1_summary)
    if MODEL not in still:
        problems.append("the model was not loaded after the run")
    summary["problems"] = problems
    write_text_atomic(OUT / condition / "server-log.json", json.dumps(summary, indent=1) + "\n")
    if problems:
        raise SystemExit(f"{condition}: INVALID: {'; '.join(problems)}")
    print(f"{condition}: done, {summary['requests']} requests", file=sys.stderr)


def answers(run_dir: Path) -> dict[str, str]:
    lines = (run_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["id"]: r.get("response") or "" for r in map(json.loads, lines)}


def compare(a: dict[str, str], b: dict[str, str]) -> dict[str, Any]:
    if set(a) != set(b):
        raise ValueError(f"different cases: {sorted(set(a) ^ set(b))}")
    different = [i for i in a if a[i] != b[i]]
    return {"cases": len(a), "identical": len(a) - len(different), "different": different}


def shared_start(condition: str, ids: list[str], cached: list[int]) -> dict[str, int]:
    """Each case's "cached n_tokens" (the start it shared with what the server last computed),
    from the log's per-request list, in the order the condition sent its requests."""
    _, reverse, isolate = CONDITIONS[condition]
    order = ids[::-1] if reverse else ids
    per_case = cached[1::2] if isolate else cached  # with --isolate, the throwaway comes first
    if len(per_case) != len(order):
        raise ValueError(f"{condition}: {len(per_case)} case requests in the log, not {len(order)}")
    return dict(zip(order, per_case, strict=True))


def with_manifest_host(run_dir: Path, summary: dict[str, Any]) -> dict[str, Any]:
    """A summary saved before it recorded the host gets the one evalkit's manifest recorded."""
    manifest = run_dir / "manifest.json"
    if "host" in summary or not manifest.exists():
        return summary
    host = json.loads(manifest.read_text(encoding="utf-8"))["provider"]["host"]
    return {"host": host, **summary}


def analyse(out: Path = OUT, f0: Path = DRIFT_F0, suite: Path = SUITE) -> dict[str, Any]:
    runs = {c: answers(out / c) for c in CONDITIONS if (out / c / "responses.jsonl").exists()}
    runs["F0"] = answers(f0)
    if (f0.parent / "W1" / "responses.jsonl").exists():
        runs["W1"] = answers(f0.parent / "W1")
    pairs = {f"{a} vs {b}": compare(runs[a], runs[b]) for a, b in PAIRS if a in runs and b in runs}
    logs = {
        c: json.loads((out / c / "server-log.json").read_text(encoding="utf-8"))
        for c in CONDITIONS
        if (out / c / "server-log.json").exists()
    }
    # the saved problems carry what check can't redo here (the watchdog, the model after the
    # run); check again so a run saved under an older, laxer check is held to the current one
    checked = {c: with_manifest_host(out / c, s) for c, s in logs.items()}
    invalid = [
        c
        for c in runs
        if c in CONDITIONS
        and (c not in logs or logs[c]["problems"] or check(c, checked[c], "", checked.get("H1")))
    ]
    if invalid:  # a refused condition's run stays on disk until moved away: never compare it
        raise SystemExit(f"invalid or unchecked runs in {out}: {invalid}")
    ids = [c.id for c in load_suite(suite).cases]
    starts = {c: shared_start(c, ids, s["cached n_tokens per request"]) for c, s in logs.items()}
    seconds = {
        c: json.loads((out / c / "manifest.json").read_text(encoding="utf-8")).get("duration_s")
        for c in runs
        if c not in ("F0", "W1") and (out / c / "manifest.json").exists()
    }
    return {
        "what": (
            "evalkit run examples/suites/benchmark.yaml -p ollama:qwen2.5:7b, temperature 0, "
            "seed 0, max 1,024 tokens, -c 1, --no-cache, Ollama 0.40.18. O1 R I1 IR O2 on a "
            "private server with LLAMA_ARG_CACHE_RAM=0, each after unloading every model; R and "
            "IR in reverse order; I1 and IR with --isolate. H1 (fresh) then H2 (warm) on a "
            "private server with the default 8,192 MiB prompt cache. F0: the answer-drift test's "
            "fresh cache-off run. As pre-registered in docs/prereg-answer-order.md."
        ),
        "pairs": pairs,
        "cases whose shared start differs from O1's": {
            c: [i for i in ids if s[i] != starts["O1"][i]]
            for c, s in starts.items()
            if "O1" in starts and c != "O1"
        },
        "shared start (cached n_tokens) per case": starts,
        "run time, seconds": seconds,
        "server log, per condition": logs,
        "checks the saved summaries could not run (fields added later)": {
            c: [k for k in LATER_FIELDS if k not in s]
            for c, s in checked.items()
            if any(k not in s for k in LATER_FIELDS)
        },
        "host taken from the run's manifest (not in its server-log.json)": [
            c for c in logs if "host" not in logs[c] and "host" in checked[c]
        ],
        "answers (sha256, first 16)": {
            r: {i: hashlib.sha256(t.encode()).hexdigest()[:16] for i, t in ans.items()}
            for r, ans in runs.items()
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("action", choices=["run", "analyse"])
    ap.add_argument("conditions", nargs="*")
    ap.add_argument("--host", default="http://127.0.0.1:11435")
    ap.add_argument("--log", type=Path, help="the server's log file (run)")
    args = ap.parse_args()
    if args.action == "run":
        if not args.conditions or set(args.conditions) - set(CONDITIONS) or not args.log:
            raise SystemExit(f"name conditions from {list(CONDITIONS)} and pass --log")
        for c in args.conditions:
            run(c, args.host, args.log)
    res = analyse()
    write_text_atomic(RESULT, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(res["pairs"], indent=1))


if __name__ == "__main__":
    main()
