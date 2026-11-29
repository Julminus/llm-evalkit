"""Run the Indonesian audit suite on two local models and measure the judge on it.

Steps (needs Ollama with the models pulled and an idle GPU), each from a fresh load,
temperature 0, seed 0, at most 1024 tokens, one request at a time unless said otherwise:

1. qwen2.5:7b and llama3.1:8b answer ``examples/suites/id-audit.yaml``; the answers go to
   ``examples/responses/id-audit-<model>.jsonl``.
2. qwen2.5:14b judges them (prompt v1), into ``docs/results/audit-s32/judged-<model>/``.
3. Known answers: the same judge grades the 54 known-good answers
   (``tests/fixtures/id_audit_answers.yaml``, ``good``) and the 54 planted wrong ones
   (``tests/fixtures/id_audit_planted.yaml``). Both sets pass every check, so this shows
   what the judge adds to the checks.
4. Self-consistency: the judge grades every model answer 5 times at temperature 0.7,
   sample i with seed i.

The answers, judgments and known answers go to the results file and the repeats to a JSONL
next to it (``audit-s32-repeats.jsonl``); ``scripts/audit_report.py`` builds
``docs/sample-audit/`` from them with no model.

Usage, from the repository root:
    uv run python scripts/measure_audit.py --out docs/results/audit-s32.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml
from measure_benchmark import JUDGE, MODELS, PARAMS, fresh_load, generate, judge_all, run_meta

from evalkit.files import write_text_atomic
from evalkit.judge import Judge
from evalkit.providers import GenerationParams, OllamaProvider
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/id-audit.yaml")
WORK = Path("runs/s32")  # caches only
OUT = Path("docs/results/audit-s32")
GOOD = Path("tests/fixtures/id_audit_answers.yaml")
PLANTED = Path("tests/fixtures/id_audit_planted.yaml")
SAMPLES = 5
SAMPLE_PARAMS = GenerationParams(temperature=0.7, seed=0, max_tokens=1024)


async def grade(
    suite: Suite,
    sets: dict[str, dict[str, str]],
    host: str,
    *,
    params: GenerationParams = PARAMS,
    samples: int = 1,
) -> dict[str, Any]:
    """The judge's records for each set of answers, from one fresh load and with no cache."""
    out = {}
    async with OllamaProvider(JUDGE, host=host) as provider:
        await fresh_load(provider, host)
        judge = Judge(provider, params=params, concurrency=1)
        for name, answers in sets.items():
            items = [(c, answers[c.id]) for c in suite.cases]
            records = await judge.judge_all(items, samples=samples)
            print(f"  {name}: {len(records)} judgments", file=sys.stderr)
            out[name] = [r.model_dump(mode="json") for r in records]
    return out


async def measure(host: str) -> dict[str, Any]:
    suite = load_suite(SUITE)
    shutil.rmtree(WORK, ignore_errors=True)
    meta = await run_meta(host, SUITE)
    generated = await generate(suite, host, work=WORK)
    judged = await judge_all(suite, generated, host, path=SUITE, work=WORK, out_dir=OUT)
    good = yaml.safe_load(GOOD.read_text(encoding="utf-8"))
    known = {
        "good": {case_id: answers["good"] for case_id, answers in good.items()},
        "planted": yaml.safe_load(PLANTED.read_text(encoding="utf-8")),
    }
    answers = {m: {r["id"]: r["response"] for r in generated[m]["records"]} for m in MODELS}
    return {
        "meta": {**meta, "sample_params": SAMPLE_PARAMS.explicit(), "samples": SAMPLES},
        "generated": generated,
        "judged": judged,
        "known_answers": known,
        "known": await grade(suite, known, host),
        "consistency": await grade(suite, answers, host, params=SAMPLE_PARAMS, samples=SAMPLES),
    }


def repeats_path(results: Path) -> Path:
    return results.with_name(f"{results.stem}-repeats.jsonl")


def save(data: dict[str, Any], out: Path) -> None:
    """The results, and the 5 repeats as JSONL next to them: their raw reply text (it only
    repeats the rationale) is left out, so the files stay under the 500 KB commit hook."""
    rows = [
        {"model": model, **{k: v for k, v in record.items() if k != "replies"}}
        for model, records in data["consistency"].items()
        for record in records
    ]
    # The repeats first: a crash between the two writes must not lose the 540 judgments.
    write_text_atomic(
        repeats_path(out), "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    )
    main_part = {k: v for k, v in data.items() if k != "consistency"}
    write_text_atomic(out, json.dumps(main_part, ensure_ascii=False, indent=1) + "\n")


def load(results: Path) -> dict[str, Any]:
    """What :func:`save` wrote, with the repeats back under ``consistency`` by model."""
    data: dict[str, Any] = json.loads(results.read_text(encoding="utf-8"))
    data["consistency"] = {}
    # On "\n" only: a rationale may hold U+2028, which splitlines() would split on too.
    for line in repeats_path(results).read_text(encoding="utf-8").split("\n"):
        if not line:
            continue
        record = json.loads(line)
        data["consistency"].setdefault(record.pop("model"), []).append({**record, "replies": []})
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True, help="write the results here")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    args = parser.parse_args()
    save(asyncio.run(measure(args.host)), args.out)


if __name__ == "__main__":
    main()
