"""S6p: 40 fresh EN/ID traps to test, pre-registered, the hypothesis S6o found post hoc:
llama3.1:8b answers Indonesian traps wrong more often than the same English ones once an
answer stated off the "Answer:" line counts (the lenient rule). See docs/prereg-traps-2.md.

    uv run python scripts/measure_traps_2.py power                     # no model
    uv run python scripts/measure_traps_2.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2.py summary --out docs/results/traps-2.json  # no model

`answer` is measure_traps' (fresh load per model, temperature 0, seed 0, 1,024 tokens, no
cache); no judge: trap accuracy needs none. `summary` scores the saved answers with both
rules and runs the pre-registered tests; it also re-scores S6o's answers with the lenient
rule (descriptive: the post hoc estimate the hypothesis came from).
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import measure_traps as mt
from measure_benchmark import final_answer, final_answer_lenient

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-traps-2.yaml")
OUT = Path("docs/results/benchmark-traps-2")  # relative, so manifests hold no local paths
PRIMARY = "llama3.1:8b"
SECONDARY = ["qwen2.5:7b", "gemma3:12b"]
MODELS = [PRIMARY, *SECONDARY]  # answered in this order
RULES: dict[str, Callable[[str], str | None]] = {
    "lenient": final_answer_lenient,  # primary for S6p
    "strict": final_answer,  # S6o's pre-registered rule, also reported
}


# Post hoc (Claude's reading of every trap answer the lenient rule marked wrong, 2026-12-14,
# after the run): answers whose last sentence states the right value as the answer with no
# label or box ("Jadi, jawabannya adalah 32."). Descriptive only; the primary test does not use
# them. See docs/results/benchmark-traps-2/claude-reading.md.
BY_READING: dict[str, list[str]] = {
    "llama3.1:8b": [
        "id-trap-seating",
        "id-trap-paper-fold",
        "id-trap-temperature",
        "id-trap-reading-pages",
    ],
}


def verdict(en_only: int, id_only: int, p: float) -> str:
    if p < mt.ALPHA and en_only > id_only:
        return "supported: Indonesian traps answered wrong more often than the same English ones"
    if p < mt.ALPHA and en_only < id_only:
        return "reversed: English traps answered wrong more often than the same Indonesian ones"
    return "not supported: no evidence of a gap at this size"


def tests(correct: mt.Correct) -> dict[str, Any]:
    """The pre-registered tests on one rule's scores: McNemar for the primary model alone at
    alpha 0.05; McNemar for each secondary model, Holm across those two; the pooled sign-flip
    test over all three models as a secondary."""
    stats = mt.trap_stats(correct)
    raw = {m: mt.mcnemar_p(r["en_only"], r["id_only"]) for m, r in stats["per_model"].items()}
    rejected = mt.holm({m: raw[m] for m in SECONDARY if m in raw})
    for m, row in stats["per_model"].items():
        row["holm_rejected"] = rejected.get(m)  # None for the primary model: tested alone
        row["verdict"] = verdict(row["en_only"], row["id_only"], raw[m])  # unrounded p
    per_model = stats["per_model"]
    return {"primary": per_model.get(PRIMARY), "pooled": stats["primary"], "per_model": per_model}


def summarise(suite: Suite, answers: dict[str, dict[str, str]]) -> dict[str, Any]:
    res: dict[str, Any] = {"models": list(answers), "primary_model": PRIMARY}
    res["resamples"], res["seed"], res["alpha"] = mt.RESAMPLES, mt.SEED, mt.ALPHA
    correct = {rule: mt.correctness(suite, answers, f) for rule, f in RULES.items()}
    for rule in RULES:
        res[rule] = tests(correct[rule])
    read = {m: {t: dict(v) for t, v in rows.items()} for m, rows in correct["lenient"].items()}
    for m, ids in BY_READING.items():
        for i in ids:
            lang, task = i.split("-", 1)
            if lang in read.get(m, {}).get(task, {}):  # only answers that exist
                read[m][task][lang] = True
    res["post_hoc_by_reading"] = tests(read)  # lenient + BY_READING, descriptive
    traps = [c for c in suite.cases if "reasoning-trap" in c.tags]
    res["trap_answers"] = {
        m: {
            c.id: {
                **{f"answer_{rule}": f(texts[c.id]) for rule, f in RULES.items()},
                **{
                    f"right_{rule}": correct[rule][m][mt.task_of(c.id)][c.language]
                    for rule in RULES
                },
            }
            for c in traps
            if c.id in texts
        }
        for m, texts in answers.items()
    }
    res["no_answer"] = {  # replies where the rule finds no answer at all, per language
        rule: {
            m: {
                lang: sum(
                    v[f"answer_{rule}"] is None for i, v in rows.items() if i.startswith(f"{lang}-")
                )
                for lang in ("en", "id")
            }
            for m, rows in res["trap_answers"].items()
        }
        for rule in RULES
    }
    return res


def s6o_lenient() -> dict[str, Any]:
    """S6o's saved answers re-scored with the lenient rule: where the hypothesis came from."""
    answers = mt.load_answers(mt.MODELS, mt.OUT)
    return mt.trap_stats(mt.correctness(load_suite(mt.SUITE), answers, final_answer_lenient))


def cmd_power() -> dict[str, Any]:
    """One model's McNemar at alpha 0.05 (models=1), and the pooled test over three models."""
    grid: dict[str, Any] = {}
    for tasks in (30, 40):
        for discordant, gap in ((0.27, 0.27), (0.27, 0.2), (0.27, 0.15), (0.27, 0.1)):
            key = f"one model: tasks={tasks} discordant={discordant} gap={gap}"
            grid[key] = mt.power(tasks, discordant, gap, models=1)["one_model"]
            print(key, grid[key], flush=True)
        for gap in (0.05, 0.1):
            key = f"pooled, 3 models: tasks={tasks} discordant=0.2 gap={gap}"
            grid[key] = mt.power(tasks, 0.2, gap)["pooled"]
            print(key, grid[key], flush=True)
    return grid


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("power")
    a = sub.add_parser("answer")
    a.add_argument("--host", default="http://127.0.0.1:11436")
    a.add_argument("--models", nargs="+", default=MODELS, choices=MODELS)
    s = sub.add_parser("summary")
    s.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        cmd_power()
    elif args.command == "answer":
        mt.cmd_answer(args.host, args.models, load_suite(SUITE), OUT)
    else:
        res = summarise(load_suite(SUITE), mt.load_answers(MODELS, OUT))
        res["s6o_lenient"] = s6o_lenient()
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(json.dumps({r: {"primary": res[r]["primary"]} for r in RULES}, indent=1))


if __name__ == "__main__":
    main()
