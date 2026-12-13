"""S6s: does S6p's llama3.1:8b gap (Indonesian traps answered wrong more often than the same
English ones, lenient rule) show up in three smaller models, one from the same family? Same
suite and scorers as S6p, unchanged. See docs/prereg-traps-2-small.md.

    uv run python scripts/measure_traps_2_small.py power                     # no model
    uv run python scripts/measure_traps_2_small.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2_small.py summary --out docs/results/traps-2-small.json

`answer` is measure_traps' (fresh load per model, temperature 0, seed 0, 1,024 tokens, no
cache); no judge. `summary` scores the saved answers with both of S6p's rules, runs the
pre-registered tests (McNemar per model, Holm across the three) and counts boxed answers per
language, here and in S6p's saved answers.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import measure_traps as mt
import measure_traps_2 as m2
from measure_benchmark import final_answer, final_answer_lenient

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = m2.SUITE  # S6p's suite, unchanged
OUT = Path("docs/results/benchmark-traps-2-small")  # relative: no local paths in manifests
SAME_FAMILY = "llama3.2:3b"
MODELS = [SAME_FAMILY, "qwen2.5:3b", "gemma3:4b"]  # answered in this order
BOX = re.compile(r"\\boxed\{")
NUMBER = re.compile(r"\d[\d.,:]*")  # shortcut: "3,4" is one number, words aren't seen


def verdict(row: dict[str, Any]) -> str:
    """Holm-adjusted: a direction only when the model's McNemar test is rejected by Holm."""
    if row["holm_rejected"] and row["en_only"] > row["id_only"]:
        return "gap: Indonesian traps answered wrong more often than the same English ones"
    if row["holm_rejected"] and row["en_only"] < row["id_only"]:
        return "reversed: English traps answered wrong more often than the same Indonesian ones"
    return "no evidence of a gap at this size"


def family_reading(per_model: dict[str, Any]) -> str:
    """The pre-registered answer to the question, from the three Holm-adjusted verdicts."""
    gap = {m for m, row in per_model.items() if verdict(row).startswith("gap")}
    others = gap - {SAME_FAMILY}
    if SAME_FAMILY in gap and not others:
        return "consistent with a llama-family pattern: the other llama shows it, the others don't"
    if SAME_FAMILY in gap:
        return "not llama-specific: the other llama and another family show it"
    if others:
        return "not a llama-family pattern: another family shows it, the other llama doesn't"
    return "not shown beyond llama3.1:8b: no model here shows a gap (see the power)"


def tests(correct: mt.Correct) -> dict[str, Any]:
    stats = mt.trap_stats(correct)  # McNemar per model, Holm across all of them
    for row in stats["per_model"].values():
        row["verdict"] = verdict(row)
    return {
        "per_model": stats["per_model"],
        "family_reading": family_reading(stats["per_model"]),
        # not a pre-registered test here, so no verdict
        "pooled_descriptive": {k: v for k, v in stats["primary"].items() if k != "verdict"},
    }


def format_counts(suite: Suite, answers: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Per model and language: trap replies, replies with a \\boxed{}, and replies with no
    "Answer:"/"Jawaban:" line of their own (the strict rule finds nothing)."""
    lang = {c.id: c.language for c in suite.cases if "reasoning-trap" in c.tags}
    res: dict[str, Any] = {}
    for m, texts in answers.items():
        res[m] = {}
        for lg in ("en", "id"):
            ids = [i for i in texts if lang.get(i) == lg]
            res[m][lg] = {
                "replies": len(ids),
                "boxed": sum(bool(BOX.search(texts[i])) for i in ids),
                "no_answer_line": sum(final_answer(texts[i]) is None for i in ids),
            }
    return res


def summarise(suite: Suite, answers: dict[str, dict[str, str]]) -> dict[str, Any]:
    res: dict[str, Any] = {"models": list(answers), "same_family": SAME_FAMILY}
    res["resamples"], res["seed"], res["alpha"] = mt.RESAMPLES, mt.SEED, mt.ALPHA
    correct = {rule: mt.correctness(suite, answers, f) for rule, f in m2.RULES.items()}
    for rule in m2.RULES:
        res[rule] = tests(correct[rule])
    res["format"] = format_counts(suite, answers)
    res["trap_answers"] = m2.summarise(suite, answers)["trap_answers"]  # per answer, both rules
    extracted = {"lenient": final_answer_lenient, "strict": final_answer}
    # S6p's check, mechanical here: a right-scored answer line with more than one number may be
    # a hedge or a chain that passes through the reference
    res["right_with_several_numbers"] = {
        rule: sorted(
            f"{m}/{c.id}"
            for m, texts in answers.items()
            for c in suite.cases
            if "reasoning-trap" in c.tags
            and c.id in texts
            and correct[rule][m][mt.task_of(c.id)][c.language]
            and len(NUMBER.findall(extracted[rule](texts[c.id]) or "")) > 1
        )
        for rule in m2.RULES
    }
    return res


def cmd_power() -> dict[str, Any]:
    """One model's McNemar at alpha 0.05 / 3 (Holm's strictest step), 40 tasks."""
    grid: dict[str, Any] = {}
    for discordant, gap in (
        (0.425, 0.375),
        (0.425, 0.3),
        (0.425, 0.2),
        (0.425, 0.1),
        (0.27, 0.2),
        (0.27, 0.1),
    ):
        key = f"one model, alpha/3: tasks=40 discordant={discordant} gap={gap}"
        grid[key] = mt.power(40, discordant, gap, models=3)["one_model"]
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
        suite = load_suite(SUITE)
        res = summarise(suite, mt.load_answers(MODELS, OUT))
        res["s6p_format"] = format_counts(suite, mt.load_answers(m2.MODELS, m2.OUT))
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(json.dumps({r: res[r]["family_reading"] for r in m2.RULES}, indent=1))


if __name__ == "__main__":
    main()
