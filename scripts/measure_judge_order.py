"""Does the judge's reply depend on what it judged before? As pre-registered in
docs/prereg-judge-order.md.

    uv run python scripts/measure_judge_order.py run A1 [A2 B C1 C2 D]  # needs Ollama
    uv run python scripts/measure_judge_order.py analyse                 # no model

`run` judges the 160 answers in docs/results/benchmark-sea/ (four models x 40 cases) with
qwen2.5:14b, one case per request and no cache, in the named conditions, and writes one JSONL
per condition to docs/results/judge-order/. A: fresh load, then the benchmark's order. B: fresh
load, then the reverse. C: a fresh load before every case. D: one fresh load, then a "Hi"
request before every case. E1, E2 (A's order) and EB (B's) are for a server started with
the prompt cache off (`LLAMA_ARG_CACHE_RAM=0`; pass its --host). `analyse` compares the
conditions (and A1 with the Sailor2 run's own judgments) and writes
docs/results/judge-order.json.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from measure_benchmark import JUDGE, PARAMS, SUITE, fresh_load
from measure_gap import measure
from measure_report import slug

from evalkit.evaluate import check_case
from evalkit.files import write_text_atomic
from evalkit.judge import Judge, judge_suite
from evalkit.judge.prompt import build_judge_prompt
from evalkit.prompts import Prompt
from evalkit.providers import OllamaProvider
from evalkit.schema import load_suite

MODELS = ["sailor2:8b", "qwen2.5:7b", "gemma3:12b", "llama3.1:8b"]  # the Sailor2 run's order
ANSWERS = Path("docs/results/benchmark-sea")
EARLIER = Path("docs/results/benchmark-sea.json")
OUT = Path("docs/results/judge-order")
RESULT = Path("docs/results/judge-order.json")
CONDITIONS = {
    "A1",
    "A2",
    "B",
    "C1",
    "C2",
    "D",
    "E1",
    "E2",
    "EB",
}  # E: on a server with the cache off
REVERSED = {"B", "EB"}
PAIRS = [
    ("A1", "sea"),
    ("A1", "A2"),
    ("A1", "B"),
    ("C1", "C2"),
    ("C1", "D"),
    ("A1", "C1"),
    ("E1", "E2"),
    ("E1", "EB"),
    ("A1", "E1"),
    ("C1", "E1"),
    ("B", "EB"),
]


def sha(replies: list[str]) -> str:
    return hashlib.sha256(json.dumps(replies, ensure_ascii=False).encode()).hexdigest()[:16]


def row(model: str, rec: Any) -> dict[str, Any]:
    return {
        "model": model,
        "id": rec["id"],
        "reply": sha(rec["replies"]),
        "scores": rec["scores"],
        "error": rec.get("error"),
    }


def order(condition: str, suite_ids: list[str]) -> list[tuple[str, str]]:
    seq = [(m, i) for m in MODELS for i in suite_ids]
    return seq[::-1] if condition in REVERSED else seq


async def expires_at(host: str) -> str | None:
    """When Ollama will unload the judge, or None if it isn't loaded now."""
    async with httpx.AsyncClient(base_url=host, timeout=10) as client:
        models = (await client.get("/api/ps")).json().get("models") or []
    return next((m.get("expires_at", "") for m in models if m.get("name") == JUDGE), None)


def load_answers() -> dict[str, dict[str, str]]:
    return {
        m: {
            r["id"]: r["response"]
            for r in map(
                json.loads, (ANSWERS / f"benchmark-{slug(m)}.jsonl").open(encoding="utf-8")
            )
        }
        for m in MODELS
    }


async def run(condition: str, host: str) -> None:
    suite = load_suite(SUITE)
    answers = load_answers()
    rows = []
    async with OllamaProvider(JUDGE, host=host) as provider:
        judge = Judge(provider, params=PARAMS, concurrency=1, cache=None)
        await fresh_load(provider, host)
        for model, case in order(condition, [c.id for c in suite.cases]):
            if case not in answers[model]:
                continue
            if condition.startswith("C"):
                await fresh_load(provider, host)
            elif condition == "D":
                await provider.generate(Prompt(user="Hi"), PARAMS)
            # Loaded since the condition's start (or this case's reload, in C): a memory
            # watchdog unloading it mid-run would change the very history being tested.
            loaded = await expires_at(host)
            result = await judge_suite(
                suite, {case: answers[model][case]}, judge, out_dir=None, case_ids=[case]
            )
            if loaded is None or (await expires_at(host)) is None:
                raise SystemExit(f"{condition}: the judge was unloaded around {model} {case}")
            rows += [row(model, r.model_dump(mode="json")) for r in result.records]
    OUT.mkdir(parents=True, exist_ok=True)
    rows.sort(key=lambda r: (MODELS.index(r["model"]), r["id"]))
    write_text_atomic(
        OUT / f"{condition}.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    )
    print(f"{condition}: {len(rows)} judged, done {datetime.now():%H:%M:%S}", file=sys.stderr)


def compare(a: list[dict[str, Any]], b: list[dict[str, Any]]) -> dict[str, Any]:
    """Replies identical, and cases with any score changed, over the cases both have."""
    bk = {(r["model"], r["id"]): r for r in b}
    shared = [(r, bk[(r["model"], r["id"])]) for r in a if (r["model"], r["id"]) in bk]
    changed = [f"{x['model']} {x['id']}" for x, y in shared if x["scores"] != y["scores"]]
    return {
        "cases": len(shared),
        "replies_identical": sum(x["reply"] == y["reply"] for x, y in shared),
        "scores_changed": len(changed),
        "changed_cases": changed,
    }


def sailor_result(rows: list[dict[str, Any]]) -> dict[str, Any]:
    judged = {
        m: {"records": [r for r in rows if r["model"] == m]} for m in ("sailor2:8b", "qwen2.5:7b")
    }
    out = measure(judged)
    langs = out["sailor2:8b minus qwen2.5:7b, per language"]
    return {
        "gap difference": out["sailor2:8b minus qwen2.5:7b"],
        "English level difference": langs["en"],
        "Indonesian level difference": langs["id"],
    }


def lcp(a: str, b: str) -> int:
    """Length of the longest common start of two strings."""
    n = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        n += 1
    return n


def prefix_effect(
    a: list[dict[str, Any]],
    b: list[dict[str, Any]],
    texts: dict[tuple[str, str], str],
    seq: list[tuple[str, str]],
) -> dict[str, Any]:
    """Post hoc: replies that changed between `seq` and its reverse, split by whether the
    case's shared start with the request before it is as long in both orders."""
    rev = seq[::-1]
    before = {k: lcp(texts[seq[i - 1]], texts[k]) if i else 0 for i, k in enumerate(seq)}
    after = {k: lcp(texts[rev[i - 1]], texts[k]) if i else 0 for i, k in enumerate(rev)}
    ra = {(r["model"], r["id"]): r["reply"] for r in a}
    rb = {(r["model"], r["id"]): r["reply"] for r in b}
    out: dict[str, Any] = {}
    for name, same in (("same length", True), ("different length", False)):
        keys = [k for k in seq if (before[k] == after[k]) == same]
        out[name] = {"cases": len(keys), "replies_changed": sum(ra[k] != rb[k] for k in keys)}
    return out


def leading_agreement(
    a: list[dict[str, Any]], b: list[dict[str, Any]], seq: list[tuple[str, str]]
) -> dict[str, int]:
    """Post hoc: in `seq`'s order, how many cases from the start have identical replies,
    and how many of the rest differ (where a run was disturbed partway, say)."""
    ra = {(r["model"], r["id"]): r["reply"] for r in a}
    rb = {(r["model"], r["id"]): r["reply"] for r in b}
    same = [ra[k] == rb[k] for k in seq if k in ra and k in rb]
    lead = next((i for i, x in enumerate(same) if not x), len(same))
    return {
        "identical from the start": lead,
        "rest": len(same) - lead,
        "rest differing": sum(not x for x in same[lead:]),
    }


def prompt_texts() -> tuple[dict[tuple[str, str], str], list[tuple[str, str]]]:
    """Each judge prompt as the server sees it (system, then user), in A's order."""
    suite, answers = load_suite(SUITE), load_answers()
    cases = {c.id: c for c in suite.cases}
    seq = [k for k in order("A1", list(cases)) if k[1] in answers[k[0]]]
    texts = {}
    for model, cid in seq:
        resp = answers[model][cid]
        p = build_judge_prompt(
            cases[cid], resp, check_case(cases[cid], resp).results, max_response_chars=6000
        )
        texts[(model, cid)] = "\n".join([p.system or "", p.user])
    return texts, seq


def load(condition: str) -> list[dict[str, Any]]:
    if condition == "sea":
        judged = json.loads(EARLIER.read_text(encoding="utf-8"))["judged"]
        return [row(m, r) for m in MODELS for r in judged[m]["records"]]
    lines = (OUT / f"{condition}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def analyse() -> dict[str, Any]:
    have = {c for c in CONDITIONS if (OUT / f"{c}.jsonl").exists()} | {"sea"}
    data = {c: load(c) for c in sorted(have)}
    out: dict[str, Any] = {
        "pairs": {f"{a} vs {b}": compare(data[a], data[b]) for a, b in PAIRS if {a, b} <= have},
        "sailor2 minus qwen, per condition": {c: sailor_result(r) for c, r in data.items()},
    }
    texts, seq = prompt_texts()
    if "A1" in have:
        out["post hoc: the Sailor2 run vs A1, in A's order"] = leading_agreement(
            data["sea"], data["A1"], seq
        )
    if {"E1", "EB"} <= have:
        out["post hoc: E1 vs EB by shared start with the previous request"] = prefix_effect(
            data["E1"], data["EB"], texts, seq
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=["run", "analyse"])
    ap.add_argument("conditions", nargs="*")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    args = ap.parse_args()
    if args.action == "run":
        if not args.conditions or set(args.conditions) - CONDITIONS:
            raise SystemExit(f"name conditions from {sorted(CONDITIONS)}")
        for c in args.conditions:
            asyncio.run(run(c, args.host))
    res = analyse()
    write_text_atomic(RESULT, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
