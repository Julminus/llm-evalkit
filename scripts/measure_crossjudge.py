"""Does the judge favour its own family? The measures pre-registered in
docs/prereg-crossjudge.md, from saved judgments only (no model is called).

    uv run python scripts/measure_crossjudge.py --out docs/results/crossjudge.json

Reads qwen2.5:14b's judgments in docs/results/benchmark-s6-gemma/judged-<model>/ and
gemma3:12b's in docs/results/benchmark-crossjudge/judged-by-gemma3-12b-<model>/.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from statistics import mean
from typing import Any

from evalkit.stats import cohen_kappa

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("gemma3-12b", "qwen2.5-7b", "llama3.1-8b")
JUDGES = {
    "qwen2.5:14b": ROOT / "docs/results/benchmark-s6-gemma" / "judged-{m}" / "judgments.jsonl",
    "gemma3:12b": ROOT
    / "docs/results/benchmark-crossjudge"
    / "judged-by-gemma3-12b-{m}"
    / "judgments.jsonl",
}
DIMENSIONS = ("instruction_following", "reasoning_quality", "faithfulness", "helpfulness")
RESAMPLES, SEED = 1000, 11

Scores = dict[str, dict[str, dict[str, dict[str, int]]]]  # judge -> model -> case -> dim -> score


def load(paths: dict[str, Path] | None = None) -> Scores:
    """Usable scores only: a judgment with an error or no scores counts as missing."""
    out: Scores = {}
    for judge, pattern in (paths or JUDGES).items():
        out[judge] = {}
        for m in MODELS:
            cases: dict[str, dict[str, int]] = {}
            for line in Path(str(pattern).format(m=m)).read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if rec.get("scores") and not rec.get("error"):
                    cases[rec["id"]] = rec["scores"]
            out[judge][m] = cases
    return out


def self_preference(
    scores: Scores, dim: str, family_model: str, own: str, other: str
) -> dict[str, Any]:
    """Per case: (own judge's family_model score − its mean of the other two models) minus
    (other judge's same difference); the mean over cases where all six scores exist."""
    rest = [m for m in MODELS if m != family_model]

    def gap(judge: str, case: str) -> float:
        s = scores[judge]
        return s[family_model][case][dim] - mean(s[m][case][dim] for m in rest)

    cases = sorted(
        c
        for c in scores[own][family_model]
        if all(dim in scores[j][m].get(c, {}) for j in (own, other) for m in MODELS)
    )
    diffs = [gap(own, c) - gap(other, c) for c in cases]
    if not diffs:
        return {"cases": 0}
    rng = random.Random(SEED)
    boots = sorted(mean(rng.choices(diffs, k=len(diffs))) for _ in range(RESAMPLES))
    return {
        "cases": len(diffs),
        "mean": round(mean(diffs), 3),
        "ci95": [
            round(boots[int(0.025 * RESAMPLES)], 3),
            round(boots[int(0.975 * RESAMPLES) - 1], 3),
        ],
    }


def _mean(values: list[int]) -> float | None:
    return round(mean(values), 3) if values else None  # a dimension no case scored


def summarise(scores: Scores) -> dict[str, Any]:
    qwen, gemma = "qwen2.5:14b", "gemma3:12b"
    res: dict[str, Any] = {
        "judges": list(JUDGES),
        "models": list(MODELS),
        "resamples": RESAMPLES,
        "seed": SEED,
    }
    res["mean_scores"] = {
        j: {
            m: {d: _mean([v[d] for v in scores[j][m].values() if d in v]) for d in DIMENSIONS}
            for m in MODELS
        }
        for j in JUDGES
    }
    res["usable_judgments"] = {j: {m: len(scores[j][m]) for m in MODELS} for j in JUDGES}
    res["qwen_self_preference"] = {
        d: self_preference(scores, d, "qwen2.5-7b", qwen, gemma) for d in DIMENSIONS
    }
    res["gemma_self_preference"] = {
        d: self_preference(scores, d, "gemma3-12b", gemma, qwen) for d in DIMENSIONS
    }
    agreement = {}
    for d in DIMENSIONS:
        a, b = [], []
        for m in MODELS:
            for c, v in scores[qwen][m].items():
                w = scores[gemma][m].get(c, {})
                if d in v and d in w:
                    a.append(v[d])
                    b.append(w[d])
        agreement[d] = {
            "pairs": len(a),
            "exact": round(sum(x == y for x, y in zip(a, b, strict=True)) / len(a), 3)
            if a
            else None,
            "kappa_quadratic": (
                round(k, 3)
                if (k := cohen_kappa(a, b, [1, 2, 3, 4, 5], weights="quadratic")) is not None
                else None
            ),
            "gemma_minus_qwen": round(mean(y - x for x, y in zip(a, b, strict=True)), 3)
            if a
            else None,
        }
    res["agreement"] = agreement
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    res = summarise(load())
    args.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(
        json.dumps(
            {
                k: res[k]
                for k in ("usable_judgments", "qwen_self_preference", "gemma_self_preference")
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
