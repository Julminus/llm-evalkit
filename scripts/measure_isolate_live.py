"""Do `evalkit consistency` and `evalkit pairwise` replies depend on the order with the prompt
cache off, and does `--isolate` remove that? As pre-registered in docs/prereg-isolate-live.md.

    uv run python scripts/measure_isolate_live.py run consistency O1 R I1 IR O2 \
        --host http://127.0.0.1:11435 --log <that server's log>          # needs Ollama
    uv run python scripts/measure_isolate_live.py run pairwise H1 H2 --host ... --log ...
    uv run python scripts/measure_isolate_live.py analyse                # no model

`run` drives the CLI command (judge qwen2.5:14b, S4's inputs, -c 1, --no-cache, 1,024 tokens)
once per condition and writes docs/results/isolate-live/<command>/<condition>/ (the run, plus
server-log.json). Conditions, the server-log reading and the validity check are the
answer-order test's (scripts/measure_answer_order.py); here the expected request count comes
from the run's manifest (re-asks add requests), and a request that failed at the server makes
the condition invalid. `analyse` compares the saved runs per judgment and writes
docs/results/isolate-live.json.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
from collections import deque
from pathlib import Path
from typing import Any

from measure_answer_order import (
    CONDITIONS,
    WATCHDOG_LOG,
    check,
    loaded,
    log_summary,
    read_from,
    size,
    unload,
    write_reversed_suite,
)

from evalkit.agreement import consistency
from evalkit.files import write_text_atomic
from evalkit.judge import JudgeRecord
from evalkit.judge.pairwise import PairRecord
from evalkit.schema import load_suite

SUITE = Path("examples/suites/everyday.yaml")
OUT = Path("docs/results/isolate-live")
REVERSED_SUITE = OUT / "everyday-reversed.yaml"
RESULT = Path("docs/results/isolate-live.json")
JUDGE = "qwen2.5:14b"
QWEN = "examples/responses/everyday-s2-qwen2.5-7b.jsonl"
LLAMA = "examples/responses/everyday-s2-llama3.1-8b.jsonl"
C_CASES = [f"{lang}-{n:02d}" for n in range(1, 11) for lang in ("en", "id")]  # suite's first 20
ARGS = {
    "consistency": [QWEN, "-n", "5", *(a for c in C_CASES for a in ("--case", c))],
    "pairwise": [QWEN, LLAMA, "--temperature", "0", "--seed", "0"],
}
RECORDS = {"consistency": "judgments.jsonl", "pairwise": "pairs.jsonl"}
CACHED = "cached n_tokens per request"
PROMPT_TOKENS = "prompt tokens per request"
REREAD = "cached n_tokens re-read from the server log after the run"
PAIRS = [("O1", "O2"), ("O1", "R"), ("O1", "I1"), ("I1", "IR"), ("H1", "H2")]
PAIRS += [("O1", "H1"), ("R", "IR"), ("O1", "IR")]  # not in the plan


def judgments(command: str, run_dir: Path) -> dict[str, dict[str, Any]]:
    """Per judgment: its raw replies, what was parsed from them, and whether its request
    failed at the server. Key: "case#sample" (C) or "case/first" (P)."""
    lines = (run_dir / RECORDS[command]).read_text(encoding="utf-8").splitlines()
    out: dict[str, dict[str, Any]] = {}
    if command == "consistency":
        for r in map(JudgeRecord.model_validate_json, lines):
            parsed = {
                "scores": {d.value: s for d, s in r.scores.items()},
                "failure_modes": sorted(m.value for m in r.judge_failure_modes),
            }
            failed = r.parse_outcome == "request_failed"
            out[f"{r.id}#{r.sample}"] = {
                "replies": r.replies,
                "parsed": parsed,
                "failed": failed,
                "requests": r.requests,
                "input_tokens": r.input_tokens,
            }
        return out
    for p in map(PairRecord.model_validate_json, lines):
        for o in p.orders:
            failed = o.error is not None and not o.error.startswith("unusable judge reply")
            out[f"{p.id}/{o.first}"] = {
                "replies": o.replies,
                "parsed": o.position,
                "failed": failed,
                "requests": o.requests,
                "input_tokens": o.input_tokens,
            }
    return out


def verdicts(run_dir: Path) -> dict[str, str | None]:
    lines = (run_dir / "pairs.jsonl").read_text(encoding="utf-8").splitlines()
    return {p.id: p.verdict for p in map(PairRecord.model_validate_json, lines)}


def compare(a: dict[str, dict[str, Any]], b: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if set(a) != set(b):
        raise ValueError(f"different judgments: {sorted(set(a) ^ set(b))}")
    replies = [k for k in a if a[k]["replies"] != b[k]["replies"]]
    parsed = [k for k in a if a[k]["parsed"] != b[k]["parsed"]]
    return {
        "judgments": len(a),
        "replies identical": len(a) - len(replies),
        "parsed result identical": len(a) - len(parsed),
        "replies different": replies,
        "parsed result different": parsed,
    }


def headline(command: str, run_dir: Path) -> dict[str, Any]:
    """The run's own summary numbers, recomputed from its records."""
    if command == "pairwise":
        s = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))["summary"]
        return {k: s[k] for k in ("verdicts", "win_rate_a", "flip_rate", "positions")}
    lines = (run_dir / "judgments.jsonl").read_text(encoding="utf-8").splitlines()
    dims = consistency(list(map(JudgeRecord.model_validate_json, lines))).to_dict()["dimensions"]
    return {d: {k: v[k] for k in ("all_same", "mean_sd")} for d, v in dims.items()}


def sent_order(command: str, condition: str, requests: dict[str, int]) -> list[str]:
    """Which judgment each request belonged to, in the order the server got them. One task per
    judgment (C) or per pair (P, its A-first order then its B-first one) starts in suite order
    (reversed for R and IR), and every request takes the concurrency slot anew, first come
    first served: so a re-ask, or a pair's second order, queues behind all that is waiting
    (in P every A-first order goes out before any B-first one). requests: per judgment.
    Limit: a transport retry keeps the slot and goes out at once, not at the back; none happened
    in these runs, and one would most likely fail shared_start's prompt-length check."""
    ids = [c.id for c in load_suite(SUITE).cases]
    ids = ids[::-1] if CONDITIONS[condition][1] else ids
    within = [[f"#{s}"] for s in range(5)] if command == "consistency" else [["/a", "/b"]]
    tasks = [[i + w for w in ws if i + w in requests] for i in ids for ws in within]
    queue = deque((t, 0, 0) for t in tasks if t)  # (task, its judgment, that one's request)
    order = []
    while queue:
        task, j, r = queue.popleft()
        order.append(task[j])
        if r + 1 < requests[task[j]]:
            queue.append((task, j, r + 1))
        elif j + 1 < len(task):
            queue.append((task, j + 1, 0))
    if len(order) != sum(requests.values()):
        missing = sorted(set(requests) - set(order))
        raise ValueError(f"{condition}: judgments not in the suite: {missing}")
    return order


def shared_start(
    command: str, condition: str, runs: dict[str, dict[str, Any]], log: dict[str, Any]
) -> dict[str, int] | None:
    """Each judgment's "cached n_tokens" on its first request (the start it shared with what
    the server last computed), mapped through sent_order; None if the log's list doesn't add
    up to the run's requests. Where the log has each request's prompt length, every
    judgment's must add up to the input tokens its record counts, or the order is wrong."""
    isolate = CONDITIONS[condition][2]
    if isolate and PROMPT_TOKENS in log:  # throwaways (one fixed prompt) alternate with real ones
        assert len(set(log[PROMPT_TOKENS][0::2])) == 1, f"{condition}: throwaways not alternating"
    per_request = log[CACHED][1::2] if isolate else log[CACHED]  # --isolate: throwaway first
    order = sent_order(command, condition, {k: j["requests"] for k, j in runs.items()})
    if len(per_request) != len(order):
        return None
    if PROMPT_TOKENS in log:
        tokens = log[PROMPT_TOKENS][1::2] if isolate else log[PROMPT_TOKENS]
        total: dict[str, int] = {}
        for key, n in zip(order, tokens, strict=True):
            total[key] = total.get(key, 0) + n
        wrong = [k for k, j in runs.items() if total[k] != j["input_tokens"]]
        if wrong:
            raise ValueError(f"{condition}: the log's prompt lengths don't match {wrong[:5]}")
    out: dict[str, int] = {}
    for key, n in zip(order, per_request, strict=True):
        out.setdefault(key, n)
    return out


def run(command: str, condition: str, host: str, log: Path) -> None:
    fresh, reverse, isolate = CONDITIONS[condition]
    out = OUT / command
    for path in (log, WATCHDOG_LOG):  # read after the run: a missing one would waste it
        if not path.exists():
            raise SystemExit(f"{path} does not exist")
    if (out / condition).exists():  # evalkit would write to <condition>-2 instead
        raise SystemExit(f"{out / condition} exists: move it away to rerun {condition}")
    if fresh:
        asyncio.run(unload(host))
        if asyncio.run(loaded(host)):
            raise SystemExit(f"{condition}: a model is still loaded after unloading")
    elif JUDGE not in asyncio.run(loaded(host)):
        raise SystemExit(f"{condition}: needs the judge still loaded from the run before")
    suite = write_reversed_suite(SUITE, REVERSED_SUITE) if reverse else SUITE
    log_at, dog_at = size(log), size(WATCHDOG_LOG)
    cmd = [sys.executable, "-m", "evalkit", command, suite.as_posix(), *ARGS[command]]
    cmd += ["-j", f"ollama:{JUDGE}", "--base-url", host, "--max-tokens", "1024", "-c", "1"]
    cmd += ["--no-cache", "--out", out.as_posix(), "--run-id", condition, "--json"]
    cmd += ["--isolate"] if isolate else ["--no-isolate"]  # Ollama judges isolate by default
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
    if done.returncode not in (0, 1):  # 1: some judgment unusable or failed (checked below)
        raise SystemExit(f"{condition}: evalkit exited {done.returncode}\n{done.stderr[-2000:]}")
    still = asyncio.run(loaded(host))
    manifest = json.loads((out / condition / "manifest.json").read_text(encoding="utf-8"))
    summary = log_summary(read_from(log, log_at))
    summary["model still loaded after the run"] = still
    summary["host"], summary["server log"] = host, log.resolve().as_posix()
    summary["requests in the manifest"] = manifest["counts"]["requests"]
    h1 = out / "H1" / "server-log.json"
    h1_summary = json.loads(h1.read_text(encoding="utf-8")) if h1.exists() else None
    watchdog = read_from(WATCHDOG_LOG, dog_at)
    problems = check(condition, summary, watchdog, h1_summary, manifest["counts"]["requests"])
    if JUDGE not in still:
        problems.append("the judge was not loaded after the run")
    if manifest["status"] != "complete" or manifest.get("isolate") != isolate:
        problems.append(f"manifest: status {manifest['status']}, isolate {manifest.get('isolate')}")
    failed = [k for k, j in judgments(command, out / condition).items() if j["failed"]]
    if failed:
        problems.append(f"requests failed at the server: {failed}")
    summary["problems"] = problems
    write_text_atomic(out / condition / "server-log.json", json.dumps(summary, indent=1) + "\n")
    if problems:
        raise SystemExit(f"{command} {condition}: INVALID: {'; '.join(problems)}")
    print(f"{command} {condition}: done, {summary['requests']} requests", file=sys.stderr)


def analyse_command(command: str, out: Path) -> dict[str, Any]:
    conds = [c for c in CONDITIONS if (out / c / RECORDS[command]).exists()]
    logs = {
        c: json.loads((out / c / "server-log.json").read_text(encoding="utf-8"))
        for c in conds
        if (out / c / "server-log.json").exists()
    }
    # re-check with the current check; the saved problems carry what can't be redone here
    invalid = [
        c
        for c in conds
        if c not in logs
        or logs[c]["problems"]
        or check(c, logs[c], "", logs.get("H1"), logs[c]["requests in the manifest"])
    ]
    if invalid:  # a refused condition's run stays on disk until moved away: never compare it
        raise SystemExit(f"invalid or unchecked runs in {out}: {invalid}")
    runs = {c: judgments(command, out / c) for c in conds}
    pairs = {f"{a} vs {b}": compare(runs[a], runs[b]) for a, b in PAIRS if a in runs and b in runs}
    starts = {c: shared_start(command, c, runs[c], logs[c]) for c in conds}
    result: dict[str, Any] = {"pairs": pairs}
    if command == "pairwise":
        v = {c: verdicts(out / c) for c in conds}
        result["verdicts identical, per case"] = {
            f"{a} vs {b}": sum(v[a][i] == v[b][i] for i in v[a])
            for a, b in PAIRS
            if a in v and b in v
        }
    result["headline per condition"] = {c: headline(command, out / c) for c in conds}
    o1 = starts.get("O1")
    result["judgments whose shared start differs from O1's"] = {
        c: [k for k in s if s[k] != o1[k]] if s is not None else None
        for c, s in starts.items()
        if o1 is not None and c != "O1"
    }
    result["shared start (cached n_tokens) per judgment"] = starts
    result["run time, seconds"] = {
        c: json.loads((out / c / "manifest.json").read_text(encoding="utf-8"))["duration_s"]
        for c in conds
    }
    result["server log, per condition"] = logs
    return result


def reread(
    command: str, conditions: list[str], log: Path, first_load: int, out: Path = OUT
) -> None:
    """Replace each saved condition's "cached n_tokens per request" with what the current
    log_summary reads, and add each request's prompt length (the parser counted one "cached
    n_tokens" per 512-token batch and missed repeated prompts when the cache-off runs of
    2026-12-13 were made). The conditions ran back to back from model load first_load:
    each takes as many requests as it saved, and its stretch of the log ends with its last
    request's "stop processing" line (or at the next load; the next request's cache restore
    is logged before its prompt). Refused unless every saved field read again from the
    stretch is equal; analyse then checks the prompt lengths against the run's records,
    which a stretch from another condition (another order) fails."""
    text = log.read_text(encoding="utf-8", errors="replace")
    loads = [m.start() for m in re.finditer('msg="starting llama-server"', text)]
    begin = loads[first_load]
    requests = [m.start() for m in re.finditer("new prompt, n_ctx_slot", text) if m.start() > begin]
    k = 0
    for c in conditions:
        path = out / command / c / "server-log.json"
        saved = json.loads(path.read_text(encoding="utf-8"))
        k += saved["requests"]
        last = requests[k - 1]
        done = text.find("stop processing", last)
        done = text.find("\n", done) + 1 if done >= 0 else len(text)
        end = min([x for x in loads if x > last] + [done])
        new = log_summary(text[begin:end])
        diff = [x for x in saved if x in new and x != CACHED and new[x] != saved[x]]
        if diff or len(new[CACHED]) != new["requests"]:
            raise SystemExit(f"{command} {c}: the log stretch doesn't match the saved run: {diff}")
        fixed = {**saved, CACHED: new[CACHED], PROMPT_TOKENS: new[PROMPT_TOKENS], REREAD: True}
        write_text_atomic(path, json.dumps(fixed, indent=1) + "\n")
        begin = end


def analyse(out: Path = OUT) -> dict[str, Any]:
    return {
        "what": (
            "Judge qwen2.5:14b, Ollama 0.40.18, -c 1, --no-cache, max 1,024 tokens, S4's inputs "
            "(everyday suite, S2 answers). consistency: qwen2.5:7b's answers to the first 20 "
            "cases, 5 samples, temperature 0.7, seeds 0-4. pairwise: qwen2.5:7b (A) vs "
            "llama3.1:8b (B), 40 cases, both orders, temperature 0, seed 0. O1 R I1 IR O2 on a "
            "private server with LLAMA_ARG_CACHE_RAM=0, each after unloading every model; R and "
            "IR in reverse case order; I1 and IR with --isolate. H1 (fresh) then H2 (warm) on "
            "a private server with the default 8,192 MiB prompt cache. As pre-registered in "
            "docs/prereg-isolate-live.md."
        ),
        **{c: analyse_command(c, out / c) for c in RECORDS if (out / c).exists()},
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("action", choices=["run", "reread", "analyse"])
    ap.add_argument("command", nargs="?", choices=list(RECORDS))
    ap.add_argument("conditions", nargs="*")
    ap.add_argument("--host", default="http://127.0.0.1:11435")
    ap.add_argument("--log", type=Path, help="the server's log file (run, reread)")
    ap.add_argument("--first-load", type=int, help="reread: the first condition's model load")
    args = ap.parse_args()
    if args.action == "reread":
        if not args.command or not args.conditions or not args.log or args.first_load is None:
            raise SystemExit("reread needs a command, its conditions, --log and --first-load")
        reread(args.command, args.conditions, args.log, args.first_load)
    if args.action == "run":
        if not args.command or not args.conditions or set(args.conditions) - set(CONDITIONS):
            raise SystemExit(f"name a command and conditions from {list(CONDITIONS)}")
        if not args.log:
            raise SystemExit("pass --log")
        for c in args.conditions:
            run(args.command, c, args.host, args.log)
    res = analyse()
    write_text_atomic(RESULT, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    for command in RECORDS:
        if command in res:
            pairs = res[command]["pairs"]
            print(command, {k: v["replies identical"] for k, v in pairs.items()})


if __name__ == "__main__":
    main()
