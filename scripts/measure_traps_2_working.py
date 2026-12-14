"""S6v: does asking for the working close llama3.1:8b's English/Indonesian trap gap? S6p's
suite with one added sentence per prompt asking for step-by-step working first; S6p's saved
llama3.1:8b answers are the paired baseline, and the unchanged prompts are answered again in
the same session as a check on drift. See docs/prereg-traps-2-working.md.

    uv run python scripts/measure_traps_2_working.py power                     # no model
    uv run python scripts/measure_traps_2_working.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_2_working.py summary --out docs/results/traps-2-working.json

`answer` is measure_traps' (fresh load, temperature 0, seed 0, 1,024 tokens, no cache), as in
S6p, first on the unchanged prompts, then with the sentence; no judge. `summary` scores the
answers with both of S6p's rules and runs the pre-registered tests.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
from pathlib import Path
from statistics import median
from typing import Any

import measure_traps as mt
import measure_traps_2 as m2
from measure_benchmark import final_answer_lenient

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = m2.SUITE  # S6p's suite; the prompts are changed in memory by with_working
OUT = Path("docs/results/benchmark-traps-2-working")  # relative: no local paths in manifests
RERUN = Path("docs/results/benchmark-traps-2-rerun")  # the unchanged prompts, same session
MODEL = m2.PRIMARY  # llama3.1:8b
DIGEST = "46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e"  # S6p's
# The one change: a sentence before the answer-format sentence. It asks for the working and
# does not mention the answer line (the format sentence after it already does). The
# Indonesian is Claude's rendering; no native speaker has checked it.
WORKING = {
    "en": "Show your working step by step first.",
    "id": "Tunjukkan cara pengerjaannya langkah demi langkah terlebih dahulu.",
}
LEAD = {  # the start of S6p's answer-format sentence in each language
    "en": "End your reply with a line of the form",
    "id": "Akhiri jawaban dengan baris berbentuk",
}
BARE_LINES = 2  # a reply with at most this many non-blank lines is not laid out in steps
MANIPULATION_FAILED = 20  # Indonesian bare replies (of 40) at which the instruction failed
CLOSED = 0.10  # "closes" needs the remaining gap's point estimate at or below this
# shortcut: a word count, not language ID; enough to flag Indonesian replies worked in English
EN_WORDS = {"the", "and", "is", "of", "to", "we", "so", "then", "step", "first"}
ID_WORDS = {"yang", "dan", "adalah", "dengan", "jadi", "maka", "untuk", "kita", "dari", "langkah"}
WORD = re.compile(r"[a-z]+")


def with_working(suite: Suite, sentence: dict[str, str] = WORKING, tag: str = "working") -> Suite:
    """S6p's suite with `sentence` (WORKING; S6w passes its neutral one) inserted before each
    prompt's answer-format sentence."""
    cases = []
    for c in suite.cases:
        head, lead, tail = c.prompt.partition(LEAD[c.language])
        if not lead or LEAD[c.language] in tail or not head.endswith(" "):
            raise ValueError(f"{c.id}: no single answer-format sentence after a space")
        prompt = f"{head}{sentence[c.language]} {lead}{tail}"
        cases.append(c.model_copy(update={"prompt": prompt}))
    return suite.model_copy(update={"name": f"{suite.name}-{tag}", "cases": cases})


def both(*runs: dict[str, dict[str, bool]]) -> list[str]:
    """Tasks with both languages answered in every run (a task with a missing case is dropped)."""
    return sorted(t for t in runs[0] if all(len(r.get(t, {})) == 2 for r in runs))


def paired(after: dict[str, dict[str, bool]], before: dict[str, dict[str, bool]], lang: str):
    """One language, the same tasks before and after: exact McNemar on the tasks that changed,
    and a bootstrap interval of the mean change (right after minus right before)."""
    tasks = both(after, before)
    d = [int(after[t][lang]) - int(before[t][lang]) for t in tasks]
    gained, lost = d.count(1), d.count(-1)
    return {
        "tasks": len(tasks),
        "right_before": sum(before[t][lang] for t in tasks),
        "right_after": sum(after[t][lang] for t in tasks),
        "gained": gained,
        "lost": lost,
        "change": round(sum(d) / len(d), 3) if d else None,
        "ci95": mt.bootstrap_mean([float(x) for x in d]),
        "p_mcnemar": round(mt.mcnemar_p(gained, lost), 4),
    }


def gap_change(after: dict[str, dict[str, bool]], before: dict[str, dict[str, bool]]):
    """Per task, (EN - ID after) - (EN - ID before); exact sign-flip test, interval."""
    tasks = both(after, before)
    dd = [(after[t]["en"] - after[t]["id"]) - (before[t]["en"] - before[t]["id"]) for t in tasks]
    return {
        "tasks": len(tasks),
        "change": round(sum(dd) / len(dd), 3) if dd else None,
        "ci95": mt.bootstrap_mean([float(x) for x in dd]),
        "p_sign_flip": round(mt.sign_flip_p([x for x in dd if x]), 4),
    }


def verdict(id_row: dict[str, Any], gap_row: dict[str, Any]) -> str:
    """The pre-registered reading, from the Indonesian test and the gap test with working
    (p values recomputed from the counts, so no rounding decides)."""
    id_p = mt.mcnemar_p(id_row["gained"], id_row["lost"])
    id_up = id_p < mt.ALPHA and id_row["gained"] > id_row["lost"]
    id_down = id_p < mt.ALPHA and id_row["gained"] < id_row["lost"]
    gap_p = mt.mcnemar_p(gap_row["en_only"], gap_row["id_only"])
    gap_en = gap_p < mt.ALPHA and gap_row["en_only"] > gap_row["id_only"]
    gap_id = gap_p < mt.ALPHA and gap_row["en_only"] < gap_row["id_only"]
    if id_down:
        return "worse: Indonesian traps answered right less often with the working asked for"
    if id_up and gap_id:
        return "reverses: Indonesian better with the working, now ahead of English"
    if id_up and (gap_en or gap_row["gap_en_minus_id"] > CLOSED):
        return "narrows: Indonesian better with the working, but a gap remains or isn't ruled out"
    if id_up:
        return "closes: Indonesian better with the working, no evidence of a remaining gap"
    if gap_en:
        return "doesn't close: no evidence the working helps Indonesian, and the gap remains"
    if gap_id:
        return "English fell: Indonesian ahead with the working, without improving on S6p"
    return "unclear: no evidence the working helps Indonesian, nor of a gap with it"


def shape(answers: dict[str, str]) -> dict[str, Any]:
    """Per language: bare replies (at most BARE_LINES non-blank lines), median length, and
    replies with more of the English marker words than the Indonesian ones."""
    res: dict[str, Any] = {}
    for lg in ("en", "id"):
        texts = [t for i, t in answers.items() if i.startswith(f"{lg}-trap-")]
        lines = [sum(bool(x.strip()) for x in t.splitlines()) for t in texts]
        words = [WORD.findall(t.lower()) for t in texts]
        res[lg] = {
            "replies": len(texts),
            "bare": sum(n <= BARE_LINES for n in lines),
            "median_chars": median(len(t) for t in texts) if texts else None,
            "median_lines": median(lines) if lines else None,
            "mostly_english_words": sum(
                sum(x in EN_WORDS for x in w) > sum(x in ID_WORDS for x in w) for w in words
            ),
        }
    return res


def labelling(after: dict[str, str], before: dict[str, str], gained: list[str]) -> dict:
    """Indonesian, lenient rule: replies with an answer found, before and after, and how many
    of the tasks gained had no answer found before (a gain that may be only the label)."""
    ids = [i for i in after if i.startswith("id-trap-") and i in before]
    return {
        "answer_found_before": sum(final_answer_lenient(before[i]) is not None for i in ids),
        "answer_found_after": sum(final_answer_lenient(after[i]) is not None for i in ids),
        "gained": len(gained),
        "gained_with_no_answer_before": sum(
            final_answer_lenient(before[f"id-{t}"]) is None for t in gained
        ),
    }


def tests(after: mt.Correct, before: mt.Correct) -> dict[str, Any]:
    a, b = after[MODEL], before[MODEL]
    id_row = paired(a, b, "id")
    gap = mt.trap_stats({MODEL: a})["per_model"][MODEL]  # McNemar EN vs ID, after
    drop = {"holm_rejected"}
    return {
        "verdict": verdict(id_row, gap),
        "indonesian": id_row,
        "gap_after": {k: v for k, v in gap.items() if k not in drop},
        "gap_before": {
            k: v for k, v in mt.trap_stats({MODEL: b})["per_model"][MODEL].items() if k not in drop
        },
        "gap_change": gap_change(a, b),
        "english": paired(a, b, "en"),
    }


def correct(suite: Suite, answers: dict[str, str], rule: str = "lenient") -> mt.Correct:
    return mt.correctness(suite, {MODEL: answers}, m2.RULES[rule])


def summarise(
    suite: Suite,
    after: dict[str, str],
    before: dict[str, str],
    rerun: dict[str, str] | None = None,
    truncated: list[str] | None = None,
) -> dict[str, Any]:
    res: dict[str, Any] = {"model": MODEL, "working": WORKING, "deciding_rule": "lenient"}
    res["resamples"], res["seed"], res["alpha"] = mt.RESAMPLES, mt.SEED, mt.ALPHA
    for rule in m2.RULES:  # lenient decides; strict is reported beside it
        res[rule] = tests(correct(suite, after, rule), correct(suite, before, rule))
    shapes = {"working": shape(after), "s6p": shape(before)}
    failed = shapes["working"]["id"]["bare"] >= MANIPULATION_FAILED
    res["manipulation_failed"] = failed
    res["reading"] = (
        "the instruction did not produce the working in most Indonesian replies, so this run "
        "does not test whether working closes the gap; verdict: " + res["lenient"]["verdict"]
        if failed
        else res["lenient"]["verdict"]
    )
    a, b = correct(suite, after)[MODEL], correct(suite, before)[MODEL]
    gained = [t for t in both(a, b) if a[t]["id"] and not b[t]["id"]]
    res["labelling"] = lab = labelling(after, before, gained)
    if 2 * lab["gained_with_no_answer_before"] > lab["gained"]:  # pre-registered qualifier
        res["reading"] += (
            "; most Indonesian tasks gained had no answer found in S6p, so the gain may be the "
            "answer now being stated, not better reasoning"
        )
    # secondary: S6p's 4 post hoc by-reading Indonesian answers counted right
    by_reading = correct(suite, before)
    for i in m2.BY_READING[MODEL]:
        lang, task = i.split("-", 1)
        by_reading[MODEL][task][lang] = True
    res["indonesian_vs_s6p_by_reading"] = paired(a, by_reading[MODEL], "id")
    # secondary: tasks with a truncated reply (with working) dropped
    cut = {mt.task_of(i) for i in truncated or []}
    keep = {t: v for t, v in a.items() if t not in cut}
    res["truncated_ids"] = sorted(truncated or [])
    res["without_truncated_tasks"] = tests({MODEL: keep}, {MODEL: b})
    if rerun is not None:  # the same-session check on the baseline
        res["rerun"] = {
            "identical_to_s6p": sum(rerun.get(i) == t for i, t in before.items()),
            "replies": len(before),
            "shape": shape(rerun),
            "lenient_vs_s6p": tests({MODEL: correct(suite, rerun)[MODEL]}, {MODEL: b}),
            "working_vs_rerun": tests({MODEL: a}, correct(suite, rerun)),
        }
    res["shape"] = shapes
    res["no_answer"] = {
        "working": m2.summarise(suite, {MODEL: after})["no_answer"],
        "s6p": m2.summarise(suite, {MODEL: before})["no_answer"],
    }
    res["trap_answers"] = m2.summarise(suite, {MODEL: after})["trap_answers"][MODEL]
    return res


def power_fixed(target: int, lose: float, sims: int = 2000) -> float:
    """Power of the primary test with S6p's baseline fixed (16 right, 24 wrong in Indonesian):
    each right one turns wrong with probability `lose`, each wrong one right with the
    probability that makes the expected Indonesian score `target`."""
    right, wrong = 16, 24
    gain = (target - right + right * lose) / wrong
    if not 0 <= gain <= 1:
        raise ValueError("target not reachable")
    rng = random.Random(mt.SEED)
    hits = 0
    for _ in range(sims):
        g = sum(rng.random() < gain for _ in range(wrong))
        lo = sum(rng.random() < lose for _ in range(right))
        hits += g > lo and mt.mcnemar_p(g, lo) < mt.ALPHA
    return hits / sims


def cmd_power() -> dict[str, Any]:
    grid: dict[str, Any] = {}
    for lose in (0.1, 0.2):
        for target in (31, 28, 24, 20):
            key = f"primary, S6p's 16/40 fixed: lose={lose} expected Indonesian={target}/40"
            grid[key] = power_fixed(target, lose)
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
        found = asyncio.run(mt.server_meta(args.host))["digests"].get(MODEL)
        if found != DIGEST:  # before any load: the prereg fixes S6p's weights
            raise SystemExit(f"{MODEL} digest {found}, not S6p's {DIGEST}")
        suite = load_suite(SUITE)
        mt.cmd_answer(args.host, [MODEL], suite, RERUN)  # unchanged prompts first
        mt.cmd_answer(args.host, [MODEL], with_working(suite), OUT)
    else:
        suite = load_suite(SUITE)  # references and ids are unchanged by with_working
        metas = [json.loads((d / "answers-meta.json").read_text("utf-8")) for d in (OUT, RERUN)]
        if any(m["digests"].get(MODEL) != DIGEST for m in metas):
            raise SystemExit(f"a run's {MODEL} digest is not S6p's {DIGEST}")
        res = summarise(
            suite,
            mt.load_answers([MODEL], OUT)[MODEL],
            mt.load_answers([MODEL], m2.OUT)[MODEL],
            mt.load_answers([MODEL], RERUN)[MODEL],
            metas[0]["answers"][MODEL]["truncated_ids"],
        )
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(json.dumps({"reading (lenient, deciding)": res["reading"]}, indent=1))
        print(json.dumps({"strict (beside it)": res["strict"]["verdict"]}, indent=1))


if __name__ == "__main__":
    main()
