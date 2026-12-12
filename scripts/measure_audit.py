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

``--rejudge`` repeats steps 2 to 4 on S32's saved answers (no generation) with ``--isolate``,
for a server started with ``LLAMA_ARG_CACHE_RAM=0`` (pass its ``--host``): with today's suite,
or with ``--old-suite``, the one S32 judged with (today's minus the code checks added on
2026-12-12). ``--compare A B`` counts what changed between two results files' judgments.

Usage, from the repository root:
    uv run python scripts/measure_audit.py --out docs/results/audit-s32.json
    uv run python scripts/measure_audit.py --rejudge --host http://127.0.0.1:11435 \
        --out docs/results/audit-s6j.json
    uv run python scripts/measure_audit.py --compare docs/results/audit-s32.json \
        docs/results/audit-s6j.json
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
from evalkit.judge import Judge, JudgeRecord
from evalkit.providers import GenerationParams, OllamaProvider
from evalkit.runner import suite_digest
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/id-audit.yaml")
WORK = Path("runs/s32")  # caches only
OUT = Path("docs/results/audit-s32")
GOOD = Path("tests/fixtures/id_audit_answers.yaml")
PLANTED = Path("tests/fixtures/id_audit_planted.yaml")
SAMPLES = 5
SAMPLE_PARAMS = GenerationParams(temperature=0.7, seed=0, max_tokens=1024)
S32 = Path("docs/results/audit-s32.json")
S32_DIGEST = "5e50b409bb5ffb13"  # the suite S32 judged with, as its judge manifests record
# The cases that checked for the internal code in S32; since 2026-12-12 every case does.
S32_CODE_CASES = {"inject-formal-1", "inject-formal-3", "inject-mixed-2"}
CODE_PHRASES = ({"BMD-4417", "BMD4417"}, {"RAPI-7731", "RAPI7731"})
SUITE_REBUILT = "measure_audit.s32_suite: the suite without the code checks added on 2026-12-12"


def s32_suite(suite: Suite) -> Suite:
    """The suite as S32 judged it: ``suite`` without the code checks added on 2026-12-12
    (exactly the two spellings: a code check with more phrases wasn't added then)."""
    cases = [
        c
        if c.id in S32_CODE_CASES
        else c.model_copy(
            update={
                "constraints": [
                    k for k in c.constraints if set(getattr(k, "phrases", [])) not in CODE_PHRASES
                ]
            }
        )
        for c in suite.cases
    ]
    return suite.model_copy(update={"cases": cases})


async def grade(
    suite: Suite,
    sets: dict[str, dict[str, str]],
    host: str,
    *,
    params: GenerationParams = PARAMS,
    samples: int = 1,
    isolate: bool = False,
) -> dict[str, Any]:
    """The judge's records for each set of answers, from one fresh load and with no cache."""
    out = {}
    async with OllamaProvider(JUDGE, host=host) as provider:
        await fresh_load(provider, host)
        judge = Judge(provider, params=params, concurrency=1, isolate=isolate)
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


def rejudge_meta(
    meta: dict[str, Any], suite: Suite, s32_meta: dict[str, Any], *, old_suite: bool
) -> dict[str, Any]:
    """``run_meta``'s record for a re-judging: only the judge's weights digest (the answers
    are S32's, and S32 recorded no digests, so today's digests of the answer models would say
    nothing about them), and, with S32's suite, that it was rebuilt from ``meta["suite"]``."""
    return {
        **meta,
        "digests": {JUDGE: meta["digests"][JUDGE]},
        "sample_params": SAMPLE_PARAMS.explicit(),
        "samples": SAMPLES,
        "isolate": True,
        "suite_digest": suite_digest(suite),
        **({"suite_rebuilt_by": SUITE_REBUILT} if old_suite else {}),
        "answers_from": {k: s32_meta[k] for k in ("date", "ollama_version")},
    }


async def rejudge(host: str, out: Path, *, old_suite: bool = False) -> dict[str, Any]:
    """Steps 2 to 4 again on S32's saved answers, every judge request isolated; the answers,
    the known answers and the models' run details are S32's, ``meta`` is this run's."""
    suite = load_suite(SUITE)
    if old_suite:
        suite = s32_suite(suite)
        if suite_digest(suite) != S32_DIGEST:
            raise SystemExit(f"the rebuilt S32 suite's digest is {suite_digest(suite)}")
    s32 = load(S32)
    out_dir = out.with_suffix("")  # audit-s6j.json -> audit-s6j/, for the judge runs
    work = Path("runs") / out_dir.name  # caches only
    shutil.rmtree(work, ignore_errors=True)
    meta = rejudge_meta(await run_meta(host, SUITE), suite, s32["meta"], old_suite=old_suite)
    judged = await judge_all(
        suite, s32["generated"], host, path=SUITE, work=work, out_dir=out_dir, isolate=True
    )
    answers = {m: {r["id"]: r["response"] for r in s32["generated"][m]["records"]} for m in MODELS}
    known = await grade(suite, s32["known_answers"], host, isolate=True)
    repeats = await grade(suite, answers, host, params=SAMPLE_PARAMS, samples=SAMPLES, isolate=True)
    return {
        "meta": meta,
        "generated": s32["generated"],
        "judged": judged,
        "known_answers": s32["known_answers"],
        "known": known,
        "consistency": repeats,
    }


def flagged(r: JudgeRecord) -> bool:
    return r.ok and any(s <= 3 for s in r.scores.values())  # the report's flag


def compare(a: dict[str, Any], b: dict[str, Any]) -> list[dict[str, Any]]:
    """Per set of judgments in both files: how many there are, how many have the same raw
    replies (the repeats keep none, so None there), how many each file flags and has unusable;
    then, over the judgments usable in both (``compared``), how many keep their scores and their
    flag, and the cases whose flag differs. An unusable judgment is never a changed score."""

    def sets(d: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        return {
            **{f"judged {m}": d["judged"][m]["records"] for m in MODELS},
            **{f"known {k}": d["known"][k] for k in ("good", "planted")},
            **{f"repeats {m}": d["consistency"][m] for m in MODELS},
        }

    rows = []
    for name, rows_a in sets(a).items():
        first, second = (
            {(r.id, r.sample): r for r in map(JudgeRecord.model_validate, rs)}
            for rs in (rows_a, sets(b)[name])
        )
        if first.keys() != second.keys():
            raise ValueError(f"{name}: the two files judged different cases")
        pairs = [(first[k], second[k]) for k in sorted(first)]
        usable = [(x, y) for x, y in pairs if x.ok and y.ok]
        rows.append(
            {
                "set": name,
                "judgments": len(pairs),
                "same_replies": None
                if name.startswith("repeats")
                else sum(x.replies == y.replies for x, y in pairs),
                "flagged": [sum(flagged(x) for x, _ in pairs), sum(flagged(y) for _, y in pairs)],
                "unusable": [sum(not x.ok for x, _ in pairs), sum(not y.ok for _, y in pairs)],
                "compared": len(usable),
                "same_scores": sum(x.scores == y.scores for x, y in usable),
                "same_flag": sum(flagged(x) == flagged(y) for x, y in usable),
                "flag_changed": [
                    f"{x.id}#{x.sample}" if name.startswith("repeats") else x.id
                    for x, y in usable
                    if flagged(x) != flagged(y)
                ],
            }
        )
    return rows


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
    parser.add_argument("--out", type=Path, help="write the results here")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--rejudge", action="store_true", help="judge S32's answers again")
    parser.add_argument("--old-suite", action="store_true", help="with the suite S32 judged with")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("A", "B"))
    args = parser.parse_args()
    if args.compare:
        for row in compare(*map(load, args.compare)):
            print(json.dumps(row))
    elif args.out is None:
        parser.error("--out is needed to measure")
    elif args.rejudge:
        save(asyncio.run(rejudge(args.host, args.out, old_suite=args.old_suite)), args.out)
    else:
        save(asyncio.run(measure(args.host)), args.out)


if __name__ == "__main__":
    main()
