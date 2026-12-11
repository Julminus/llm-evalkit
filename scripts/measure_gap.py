"""The Indonesian gap per model, as pre-registered in docs/prereg-sailor2.md, from a saved
benchmark results file (no model is called).

    uv run python scripts/measure_gap.py docs/results/benchmark-sea.json --out <file>

Each task is asked in English (`en-<task>`) and Indonesian (`id-<task>`). Per model and judged
dimension, the gap is the Indonesian score minus the English one, on tasks where both have a
usable score; "sailor2 vs qwen" is sailor2:8b's gap minus qwen2.5:7b's on the tasks where all
four scores exist. Intervals: seeded percentile bootstrap over tasks.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from statistics import mean
from typing import Any

DIMENSIONS = ("instruction_following", "reasoning_quality", "faithfulness", "helpfulness")
RESAMPLES, SEED = 1000, 7


def per_task(records: list[dict[str, Any]], dim: str) -> dict[str, float]:
    """task -> Indonesian minus English score, where both versions were scored on `dim`."""
    ids = [r["id"] for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError("one sample per case expected; several would overwrite each other")
    scores = {
        r["id"]: r["scores"][dim]
        for r in records
        if (r.get("scores") or {}).get(dim) is not None and not r.get("error")
    }
    tasks = {i.split("-", 1)[1] for i in scores}
    return {
        t: scores[f"id-{t}"] - scores[f"en-{t}"]
        for t in sorted(tasks)
        if f"id-{t}" in scores and f"en-{t}" in scores
    }


def levels(records: list[dict[str, Any]], dim: str, lang: str) -> dict[str, float]:
    """task -> score of its `lang` version on `dim`, where scored."""
    return {
        r["id"].split("-", 1)[1]: r["scores"][dim]
        for r in records
        if r["id"].startswith(f"{lang}-")
        and (r.get("scores") or {}).get(dim) is not None
        and not r.get("error")
    }


def summary(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"tasks": 0}
    rng = random.Random(SEED)
    boots = sorted(mean(rng.choices(values, k=len(values))) for _ in range(RESAMPLES))
    return {
        "tasks": len(values),
        "mean": round(mean(values), 3),
        "ci95": [
            round(boots[int(0.025 * RESAMPLES)], 3),
            round(boots[int(0.975 * RESAMPLES) - 1], 3),
        ],
    }


def measure(
    judged: dict[str, Any], model: str = "sailor2:8b", base: str = "qwen2.5:7b"
) -> dict[str, Any]:
    gaps = {m: {d: per_task(v["records"], d) for d in DIMENSIONS} for m, v in judged.items()}
    out: dict[str, Any] = {
        "resamples": RESAMPLES,
        "seed": SEED,
        "gap": {m: {d: summary(list(g[d].values())) for d in DIMENSIONS} for m, g in gaps.items()},
    }
    if model in gaps and base in gaps:
        out[f"{model} minus {base}"] = {
            d: summary(
                [gaps[model][d][t] - gaps[base][d][t] for t in gaps[model][d] if t in gaps[base][d]]
            )
            for d in DIMENSIONS
        }
        # Each language's own level, paired on the tasks both models were scored on there.
        out[f"{model} minus {base}, per language"] = {
            lang: {
                d: summary([a[t] - b[t] for t in sorted(a) if t in b])
                for d in DIMENSIONS
                for a, b in [
                    (
                        levels(judged[model]["records"], d, lang),
                        levels(judged[base]["records"], d, lang),
                    )
                ]
            }
            for lang in ("en", "id")
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    res = measure(json.loads(args.results.read_text(encoding="utf-8"))["judged"])
    args.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
