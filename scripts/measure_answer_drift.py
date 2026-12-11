"""The warm-server answer drift, as pre-registered in docs/prereg-answer-drift.md: compares the
four saved runs in docs/results/answer-drift/ (no model is called) and writes
docs/results/answer-drift.json.

    uv run python scripts/measure_answer_drift.py

F1, W1: fresh then warm on the PC's own Ollama 0.40.18 server (default 8,192 MiB prompt cache).
F0, W0: the same on a private server started with LLAMA_ARG_CACHE_RAM=0. The log counts below
were read from the two servers' logs (not in the repository): each "found better prompt" line
charged to the /api/chat request that finished next, per run of 40 requests.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

RUNS = Path("docs/results/answer-drift")
OUT = Path("docs/results/answer-drift.json")
PAIRS = [("F1", "W1"), ("F0", "W0"), ("F0", "F1")]
LOG = {
    "F1": {"requests": 40, "restores": 1, "restores of an identical prompt (f_sim 1.000)": 0},
    "W1": {"requests": 40, "restores": 31, "restores of an identical prompt (f_sim 1.000)": 30},
    "F0": {"requests": 40, "restores": 0, "note": "prompt cache is disabled"},
    "W0": {"requests": 40, "restores": 0, "note": "prompt cache is disabled"},
}


def answers(run: str) -> dict[str, str]:
    lines = (RUNS / run / "responses.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["id"]: r.get("response") or "" for r in map(json.loads, lines)}


def compare(a: dict[str, str], b: dict[str, str]) -> dict[str, Any]:
    different = [i for i in a if a[i] != b.get(i)]
    return {"cases": len(a), "identical": len(a) - len(different), "different": different}


def main() -> None:
    runs = {r: answers(r) for r in ("F1", "W1", "F0", "W0")}
    assert compare(runs["F1"], runs["F1"])["identical"] == len(runs["F1"]) == 40
    out = {
        "what": (
            "evalkit run examples/suites/benchmark.yaml -p ollama:qwen2.5:7b, temperature 0, "
            "seed 0, max 1,024 tokens, -c 1, --no-cache, 2026-12-12 02:18-02:20; F1 then W1 on "
            "the main Ollama 0.40.18 server (default 8,192 MiB prompt cache), F1 after unloading "
            "every model; F0 then W0 on a private server with LLAMA_ARG_CACHE_RAM=0, F0 after "
            "unloading. Raw runs in docs/results/answer-drift/."
        ),
        "pairs": {f"{a} vs {b}": compare(runs[a], runs[b]) for a, b in PAIRS},
        "server log, per run": LOG,
        "answers (sha256, first 16)": {
            r: {i: hashlib.sha256(t.encode()).hexdigest()[:16] for i, t in ans.items()}
            for r, ans in runs.items()
        },
    }
    OUT.write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(out["pairs"], indent=1))


if __name__ == "__main__":
    main()
