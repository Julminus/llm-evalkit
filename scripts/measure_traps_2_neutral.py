"""S6w: the control arm for S6v. Is it the working sentence, or any added sentence, that moved
llama3.1:8b's Indonesian trap score? S6p's suite with a neutral sentence of about the same
length in the same place; S6v's saved answers (with the working asked for) are the paired
comparison, and S6v's prompts are answered again in the same session as a check on drift.
See docs/prereg-traps-2-neutral.md.

    uv run python scripts/measure_traps_2_neutral.py power                     # no model
    uv run python scripts/measure_traps_2_neutral.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2_neutral.py summary --out docs/results/traps-2-neutral.json

`answer` is measure_traps' (fresh load, temperature 0, seed 0, 1,024 tokens, no cache), as in
S6p and S6v, first on S6v's prompts again, then with the neutral sentence; no judge.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
from pathlib import Path
from typing import Any

import measure_traps as mt
import measure_traps_2 as m2
import measure_traps_2_working as w
from measure_benchmark import final_answer_lenient

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

OUT = Path("docs/results/benchmark-traps-2-neutral")  # relative: no local paths in manifests
RERUN = Path("docs/results/benchmark-traps-2-working-rerun")  # S6v's prompts, same session
MODEL, DIGEST = w.MODEL, w.DIGEST  # llama3.1:8b, S6p's and S6v's weights
# The one change from S6v: this sentence in place of the working one. Polite, content-free:
# it asks for nothing (no working, no format, no care). The Indonesian is Claude's rendering;
# no native speaker has checked it.
NEUTRAL = {
    "en": "Thank you very much for the time you gave today.",
    "id": "Terima kasih banyak atas waktu yang Anda berikan hari ini.",
}
# a reply that answers the thanks (counted, descriptive): it may cue a short, chatty reply
THANKS = re.compile(r"thank|welcome|my pleasure|terima kasih|sama-sama|kembali kasih", re.I)


def neutral(suite: Suite) -> Suite:
    return w.with_working(suite, NEUTRAL, "neutral")


def versus(working: dict, neutral_: dict, lang: str) -> dict[str, Any]:
    """S6v's paired test, working (after) against neutral (before), keys renamed."""
    r = w.paired(working, neutral_, lang)
    return {
        "tasks": r["tasks"],
        "right_with_working": r["right_after"],
        "right_with_neutral": r["right_before"],
        "working_only": r["gained"],
        "neutral_only": r["lost"],
        "working_minus_neutral": r["change"],
        "ci95": r["ci95"],
        "p_mcnemar": r["p_mcnemar"],
    }


def verdict(row: dict[str, Any]) -> str:
    """The pre-registered reading, from the primary row (p recomputed from the counts)."""
    p = mt.mcnemar_p(row["working_only"], row["neutral_only"])
    if p < mt.ALPHA and row["working_only"] > row["neutral_only"]:
        return "the working sentence beats a neutral one"
    if p < mt.ALPHA:
        return "a neutral sentence beats the working one"
    if row["right_with_neutral"] >= row["right_with_working"]:
        return (
            "no evidence the working sentence does more than a neutral sentence, which scored "
            "at least as many"
        )
    return "unclear: the working sentence scored more than the neutral one, but not significantly"


def found_verdict(row: dict[str, Any]) -> str:
    """The pre-registered reading of the stated-answer test (Indonesian, working = a)."""
    p = mt.mcnemar_p(row["a_only"], row["b_only"])
    if p < mt.ALPHA and row["a_only"] > row["b_only"]:
        return (
            "the working sentence gets the Indonesian answer stated more often than a neutral one"
        )
    if p < mt.ALPHA:
        return (
            "a neutral sentence gets the Indonesian answer stated more often than the working one"
        )
    if row["found_b"] >= row["found_a"]:
        return (
            "no evidence the working sentence gets the answer stated more often than a neutral "
            "sentence, which got at least as many stated"
        )
    return "unclear: more answers stated with the working sentence, but not significantly"


def found(answers: dict[str, str], lang: str) -> dict[str, bool]:
    """Per task: does the lenient rule find an answer in this language's reply?"""
    p = f"{lang}-"
    return {
        i[len(p) :]: final_answer_lenient(t) is not None
        for i, t in answers.items()
        if i.startswith(p)
    }


def found_test(a: dict[str, bool], b: dict[str, bool]) -> dict[str, Any]:
    """Answer found in arm a against arm b, the tasks with this language's reply in both (a
    task missing only the other language's case stays in): exact McNemar, interval."""
    tasks = sorted(set(a) & set(b))
    d = [int(a[t]) - int(b[t]) for t in tasks]
    return {
        "tasks": len(tasks),
        "found_a": sum(a[t] for t in tasks),
        "found_b": sum(b[t] for t in tasks),
        "a_only": d.count(1),
        "b_only": d.count(-1),
        "ci95": mt.bootstrap_mean([float(x) for x in d]),
        "p_mcnemar": round(mt.mcnemar_p(d.count(1), d.count(-1)), 4),
    }


def tests(working: mt.Correct, neutral_: mt.Correct, s6p: mt.Correct) -> dict[str, Any]:
    wk, nt, s6 = working[MODEL], neutral_[MODEL], s6p[MODEL]
    primary = versus(wk, nt, "id")
    vs_s6p = w.tests({MODEL: nt}, {MODEL: s6})  # S6v's tests with neutral as "after"
    del vs_s6p["verdict"]  # S6v's wording is about the working sentence, not this arm
    return {
        "verdict": verdict(primary),
        "indonesian_working_vs_neutral": primary,
        "english_working_vs_neutral": versus(wk, nt, "en"),
        "neutral_vs_s6p": vs_s6p,  # indonesian, english, gap_after (= gap with neutral), ...
    }


def summarise(
    suite: Suite,
    working: dict[str, str],
    neutral_: dict[str, str],
    s6p: dict[str, str],
    rerun: dict[str, str] | None = None,
    truncated: list[str] | None = None,
    tokens: dict[str, int] | None = None,
) -> dict[str, Any]:
    res: dict[str, Any] = {"model": MODEL, "neutral": NEUTRAL, "working": w.WORKING}
    res["deciding_rule"] = "lenient"
    res["resamples"], res["seed"], res["alpha"] = mt.RESAMPLES, mt.SEED, mt.ALPHA
    arms = {"s6p": s6p, "working": working, "neutral": neutral_}
    for rule in m2.RULES:  # lenient decides; strict is reported beside it
        c = {k: w.correct(suite, v, rule) for k, v in arms.items()}
        res[rule] = tests(c["working"], c["neutral"], c["s6p"])
    shapes = {k: w.shape(v) for k, v in arms.items()}
    nid = shapes["neutral"]["id"]
    res["neutral_changed_layout"] = nid["bare"] < nid["replies"] / 2
    row = res["lenient"]["indonesian_working_vs_neutral"]
    lo, hi = row["ci95"] or (None, None)
    res["reading"] = (
        f"{res['lenient']['verdict']} (working minus neutral {row['working_minus_neutral']}, "
        f"95% {lo} to {hi}, p = {row['p_mcnemar']})"
    )
    if res["neutral_changed_layout"]:  # pre-registered qualifier
        res["reading"] += (
            "; the neutral sentence also got most Indonesian replies laid out in steps, so it "
            "did not leave the layout as in S6p"
        )
    f = {k: {lg: found(v, lg) for lg in ("en", "id")} for k, v in arms.items()}
    res["answer_found"] = {  # lenient rule; a = the first arm named
        "counts": {k: {lg: sum(v[lg].values()) for lg in v} for k, v in f.items()},
        "id_working_vs_neutral": found_test(f["working"]["id"], f["neutral"]["id"]),
        "id_neutral_vs_s6p": found_test(f["neutral"]["id"], f["s6p"]["id"]),
        "en_neutral_vs_s6p": found_test(f["neutral"]["en"], f["s6p"]["en"]),
    }
    res["answer_found"]["reading"] = found_verdict(res["answer_found"]["id_working_vs_neutral"])
    res["replies_answering_the_thanks"] = {  # descriptive: thanks in the first 100 characters
        k: {
            lg: sum(bool(THANKS.search(t[:100])) for i, t in v.items() if i[:2] == lg)
            for lg in ("en", "id")
        }
        for k, v in arms.items()
    }
    # secondary: tasks with a truncated reply in either sentence arm dropped
    cut = {mt.task_of(i) for i in truncated or []}
    keep = {
        k: {MODEL: {t: v for t, v in w.correct(suite, a)[MODEL].items() if t not in cut}}
        for k, a in arms.items()
    }
    res["truncated_ids"] = sorted(truncated or [])
    res["without_truncated_tasks"] = tests(keep["working"], keep["neutral"], keep["s6p"])
    if rerun is not None:  # the same-session check on S6v's answers
        rr = w.correct(suite, rerun)
        res["rerun"] = {
            "identical_to_s6v": sum(rerun.get(i) == t for i, t in working.items()),
            "replies": len(working),
            "primary_against_rerun": versus(rr[MODEL], w.correct(suite, neutral_)[MODEL], "id"),
        }
        res["rerun"]["verdict_against_rerun"] = again = verdict(
            res["rerun"]["primary_against_rerun"]
        )
        if again != res["lenient"]["verdict"]:  # pre-registered: say the reading moved
            res["reading"] += (
                f"; sensitive to the baseline (against the same-session rerun: {again})"
            )
    res["shape"] = shapes
    res["input_tokens"] = tokens or {}
    res["no_answer"] = {k: m2.summarise(suite, {MODEL: v})["no_answer"] for k, v in arms.items()}
    res["trap_answers"] = m2.summarise(suite, {MODEL: neutral_})["trap_answers"][MODEL]
    return res


def power_vs(target: int, flip: float, sims: int = 2000, right: int = 22, total: int = 40) -> float:
    """Power of a paired test with S6v's working arm fixed (primary: 22 of 40 Indonesian right;
    the stated-answer test: right=37, answers found): each miss is a hit with the neutral
    sentence with probability `flip`, each hit a miss with the probability that makes the
    expected neutral count `target`. A hit is the test finding the working sentence ahead."""
    wrong = total - right
    lose = (right + wrong * flip - target) / right
    if not 0 <= lose <= 1:
        raise ValueError("target not reachable")
    rng = random.Random(mt.SEED)
    hits = 0
    for _ in range(sims):
        working_only = sum(rng.random() < lose for _ in range(right))
        neutral_only = sum(rng.random() < flip for _ in range(wrong))
        hits += working_only > neutral_only and mt.mcnemar_p(working_only, neutral_only) < mt.ALPHA
    return hits / sims


def cmd_power() -> dict[str, Any]:
    grid: dict[str, Any] = {}
    for flip in (0.1, 0.3):
        for target in (10, 13, 16, 19, 22):
            key = f"primary, S6v's 22/40 fixed: flip={flip} expected neutral={target}/40"
            grid[key] = power_vs(target, flip)
            print(key, grid[key], flush=True)
        for target in (27, 30, 33):
            key = f"stated answer, S6v's 37/40 fixed: flip={flip} expected neutral={target}/40"
            grid[key] = power_vs(target, flip, right=37)
            print(key, grid[key], flush=True)
    return grid


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("power")
    a = sub.add_parser("answer")
    a.add_argument("--host", default="http://127.0.0.1:11436")
    s = sub.add_parser("summary")
    s.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        cmd_power()
    elif args.command == "answer":
        found_digest = asyncio.run(mt.server_meta(args.host))["digests"].get(MODEL)
        if found_digest != DIGEST:  # before any load: the prereg fixes S6p's weights
            raise SystemExit(f"{MODEL} digest {found_digest}, not S6p's {DIGEST}")
        suite = load_suite(w.SUITE)
        mt.cmd_answer(args.host, [MODEL], w.with_working(suite), RERUN)  # S6v's prompts first
        mt.cmd_answer(args.host, [MODEL], neutral(suite), OUT)
    else:
        suite = load_suite(w.SUITE)  # references and ids are unchanged by the sentence
        dirs = {
            "neutral": OUT,
            "working": w.OUT,
            "working_rerun": RERUN,
            "s6p": m2.OUT,
            "s6p_rerun": w.RERUN,
        }
        metas = {
            k: json.loads((d / "answers-meta.json").read_text("utf-8")) for k, d in dirs.items()
        }
        if any(m["digests"].get(MODEL) != DIGEST for m in metas.values()):
            raise SystemExit(f"a run's {MODEL} digest is not S6p's {DIGEST}")
        runs = {k: m["answers"][MODEL] for k, m in metas.items()}
        res = summarise(
            suite,
            mt.load_answers([MODEL], w.OUT)[MODEL],
            mt.load_answers([MODEL], OUT)[MODEL],
            mt.load_answers([MODEL], m2.OUT)[MODEL],
            mt.load_answers([MODEL], RERUN)[MODEL],
            runs["working"]["truncated_ids"] + runs["neutral"]["truncated_ids"],
            {k: r["counts"]["input_tokens"] for k, r in runs.items()},
        )
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(json.dumps({"reading (lenient, deciding)": res["reading"]}, indent=1))
        print(json.dumps({"strict (beside it)": res["strict"]["verdict"]}, indent=1))


if __name__ == "__main__":
    main()
