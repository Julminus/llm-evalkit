"""S6x: the working sentence against a neutral one, on a larger, fresh set of traps. S6v
(working asked for) against S6w (a neutral sentence of the same length) on S6p's 40 traps was
22 against 20 of 40 Indonesian traps right for llama3.1:8b, too few tasks to tell them apart.
This asks the same question on 120 new trap pairs, all three prompt versions (bare, working,
neutral) answered in one session, and re-tests S6p's English/Indonesian gap on the bare
prompts. See docs/prereg-traps-3.md.

    uv run python scripts/measure_traps_3.py power                     # no model
    uv run python scripts/measure_traps_3.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_traps_3.py summary --out docs/results/traps-3.json  # no model

`answer` is measure_traps' (fresh load, temperature 0, seed 0, 1,024 tokens, no cache), once
per prompt version in the order bare, working, neutral; no judge.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

import measure_traps as mt
import measure_traps_2 as m2
import measure_traps_2_neutral as n
import measure_traps_2_working as w

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-traps-3.yaml")
RESULTS = Path("docs/results")  # relative: no local paths in manifests
OUT = {
    "bare": RESULTS / "benchmark-traps-3",
    "working": RESULTS / "benchmark-traps-3-working",
    "neutral": RESULTS / "benchmark-traps-3-neutral",
}
MODEL, DIGEST = w.MODEL, w.DIGEST  # llama3.1:8b, the weights S6p, S6v and S6w used


def arms(suite: Suite) -> dict[str, Suite]:
    """The three prompt versions, in the order they are answered: S6p's bare prompts, S6v's
    working sentence, S6w's neutral sentence (each inserted before the answer-format one)."""
    return {"bare": suite, "working": w.with_working(suite), "neutral": n.neutral(suite)}


def gap(c: dict[str, dict[str, bool]]) -> dict[str, Any]:
    """S6p's test on one arm: exact McNemar, English against Indonesian, with S6p's reading."""
    row = mt.trap_stats({MODEL: c})["per_model"][MODEL]
    del row["holm_rejected"]  # one model, tested alone
    row["verdict"] = m2.verdict(
        row["en_only"], row["id_only"], mt.mcnemar_p(row["en_only"], row["id_only"])
    )  # p from the counts, so no rounding decides
    return row


def tests(c: dict[str, dict[str, dict[str, bool]]]) -> dict[str, Any]:
    """The registered tests on one rule's scores (`c`: arm -> task -> language -> right)."""
    primary = n.versus(c["working"], c["neutral"], "id")
    return {
        "verdict": n.verdict(primary),  # primary: S6w's reading, unchanged
        "indonesian_working_vs_neutral": primary,
        "gap_bare": gap(c["bare"]),  # registered secondary: S6p's question on new traps
        # descriptive
        "english_working_vs_neutral": n.versus(c["working"], c["neutral"], "en"),
        "gap_working": gap(c["working"]),
        "gap_neutral": gap(c["neutral"]),
        "working_vs_bare": {lg: w.paired(c["working"], c["bare"], lg) for lg in ("en", "id")},
        "neutral_vs_bare": {lg: w.paired(c["neutral"], c["bare"], lg) for lg in ("en", "id")},
    }


def summarise(
    suite: Suite,
    answers: dict[str, dict[str, str]],
    truncated: list[str] | None = None,
    tokens: dict[str, int] | None = None,
    s6w: dict[str, dict[str, bool]] | None = None,
) -> dict[str, Any]:
    """`answers`: arm -> case id -> reply. `s6w`: S6w's lenient Indonesian scores per arm
    (working, neutral: task -> right), pooled with this run's as a descriptive figure."""
    res: dict[str, Any] = {"model": MODEL, "working": w.WORKING, "neutral": n.NEUTRAL}
    res["deciding_rule"] = "lenient"
    res["resamples"], res["seed"], res["alpha"] = mt.RESAMPLES, mt.SEED, mt.ALPHA
    for rule in m2.RULES:  # lenient decides; strict is reported beside it
        res[rule] = tests({k: w.correct(suite, v, rule)[MODEL] for k, v in answers.items()})
    lenient = res["lenient"]
    row = lenient["indonesian_working_vs_neutral"]
    lo, hi = row["ci95"] or (None, None)
    res["reading"] = (
        f"{lenient['verdict']} (working minus neutral {row['working_minus_neutral']}, "
        f"95% {lo} to {hi}, p = {row['p_mcnemar']})"
    )
    g = lenient["gap_bare"]
    glo, ghi = g["ci95"] or (None, None)
    res["gap_reading"] = (
        f"{g['verdict']} (English minus Indonesian {g['gap_en_minus_id']}, 95% {glo} to {ghi}, "
        f"p = {g['p_mcnemar']})"
    )
    shapes = {k: w.shape(v) for k, v in answers.items()}
    wid, nid = shapes["working"]["id"], shapes["neutral"]["id"]
    res["working_layout_failed"] = wid["bare"] >= wid["replies"] / 2  # pre-registered
    res["neutral_changed_layout"] = nid["bare"] < nid["replies"] / 2  # pre-registered
    if res["working_layout_failed"]:
        res["reading"] += (
            "; the working sentence did not get most Indonesian replies laid out in steps, so "
            "this does not compare the working given with a neutral sentence"
        )
    if res["neutral_changed_layout"]:
        res["reading"] += (
            "; the neutral sentence also got most Indonesian replies laid out in steps"
        )
    f = {k: {lg: n.found(v, lg) for lg in ("en", "id")} for k, v in answers.items()}
    res["answer_found"] = {  # lenient rule; descriptive here (a = the first arm named)
        "counts": {k: {lg: sum(v[lg].values()) for lg in v} for k, v in f.items()},
        "id_working_vs_neutral": n.found_test(f["working"]["id"], f["neutral"]["id"]),
        "id_working_vs_bare": n.found_test(f["working"]["id"], f["bare"]["id"]),
        "id_neutral_vs_bare": n.found_test(f["neutral"]["id"], f["bare"]["id"]),
    }
    res["answer_found"]["reading"] = n.found_verdict(res["answer_found"]["id_working_vs_neutral"])
    res["replies_answering_the_thanks"] = {  # descriptive: thanks in the first 100 characters
        k: {
            lg: sum(bool(n.THANKS.search(t[:100])) for i, t in v.items() if i[:2] == lg)
            for lg in ("en", "id")
        }
        for k, v in answers.items()
    }
    # descriptive: the lenient tests with every task dropped that has a truncated reply in any arm
    cut = {mt.task_of(i) for i in truncated or []}
    res["truncated_ids"] = sorted(truncated or [])
    res["without_truncated_tasks"] = tests(
        {
            k: {t: v for t, v in w.correct(suite, a)[MODEL].items() if t not in cut}
            for k, a in answers.items()
        }
    )
    if s6w is not None:  # descriptive: S6w's 40 tasks and these, one McNemar over both
        here = {k: w.correct(suite, answers[k])[MODEL] for k in ("working", "neutral")}
        keep = set(w.both(here["working"], here["neutral"]))  # the primary's tasks
        here = {k: {t: v for t, v in c.items() if t in keep} for k, c in here.items()}
        pooled = {
            k: {**{f"s6w:{t}": {"id": r} for t, r in s6w[k].items()}, **here[k]}
            for k in ("working", "neutral")
        }
        res["pooled_with_s6w"] = pooled_id(pooled["working"], pooled["neutral"])
        res["pooled_with_s6w"]["note"] = (
            "descriptive only: includes S6w's 40 tasks, the data that suggested the question"
        )
    res["post_hoc"] = post_hoc(suite, answers)
    res["shape"] = shapes
    res["input_tokens"] = tokens or {}
    res["no_answer"] = {k: m2.summarise(suite, {MODEL: v})["no_answer"] for k, v in answers.items()}
    res["trap_answers"] = {
        k: m2.summarise(suite, {MODEL: v})["trap_answers"][MODEL] for k, v in answers.items()
    }
    return res


def post_hoc(suite: Suite, answers: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Added after the run (not pre-registered), lenient rule, Indonesian: how much of the
    working sentence's lead is tasks where the neutral reply stated no answer, and the
    comparison on the tasks where both replies stated one; and `\\boxed` replies per arm."""
    c = {k: w.correct(suite, answers[k])[MODEL] for k in ("working", "neutral")}
    stated = {k: n.found(answers[k], "id") for k in c}
    tasks = w.both(c["working"], c["neutral"])
    w_only = [t for t in tasks if c["working"][t]["id"] and not c["neutral"][t]["id"]]
    n_only = [t for t in tasks if c["neutral"][t]["id"] and not c["working"][t]["id"]]
    both_stated = [t for t in tasks if stated["working"][t] and stated["neutral"][t]]
    return {
        "note": "post hoc: chosen after seeing the answers; not a test of the prereg",
        "working_only": len(w_only),
        "working_only_with_no_answer_stated_with_neutral": sum(
            not stated["neutral"][t] for t in w_only
        ),
        "neutral_only": len(n_only),
        "neutral_only_with_no_answer_stated_with_working": sum(
            not stated["working"][t] for t in n_only
        ),
        "both_stated": pooled_id(
            {t: c["working"][t] for t in both_stated}, {t: c["neutral"][t] for t in both_stated}
        ),
        "boxed_replies": {
            k: {lg: sum("\\boxed" in t for i, t in v.items() if i[:2] == lg) for lg in ("en", "id")}
            for k, v in answers.items()
        },
        "by_reading": by_reading(c),
        "gap_bare_en_only_with_no_id_answer_stated": gap_format(suite, answers["bare"]),
    }


def gap_format(suite: Suite, bare: dict[str, str]) -> dict[str, int]:
    """Bare prompts: of the tasks right only in English, how many Indonesian replies the
    lenient rule found no answer in (a gap that is partly the answer line, not the value)."""
    c = w.correct(suite, bare)[MODEL]
    stated = n.found(bare, "id")
    en_only = [t for t, v in c.items() if len(v) == 2 and v["en"] and not v["id"]]
    return {"en_only": len(en_only), "no_id_answer_stated": sum(not stated[t] for t in en_only)}


# Post hoc (a fresh Claude reviewer's reading of every Indonesian working/neutral reply the
# lenient rule found no answer in, 2026-12-14, after the run): replies that give the right
# value in a closing sentence with no "Jawaban:" label ("Jadi, 35% karyawan memakai
# kacamata."). Descriptive only; the registered tests do not use them.
BY_READING: dict[str, list[str]] = {
    "working": ["combo-outfit-optional-hat", "units-step-count"],
    "neutral": [
        "geo-block-paint",
        "money-tiered-commission",
        "money-two-phones",  # "Rp -100.000": the sign is not read, as on an answer line
        "pct-glasses-staff",
        "pigeon-birth-month",
        "units-glasses",
    ],
}


def by_reading(c: dict[str, dict[str, dict[str, bool]]]) -> dict[str, Any]:
    """The primary's comparison with BY_READING's Indonesian replies counted right."""
    read = {k: {t: dict(v) for t, v in rows.items()} for k, rows in c.items()}
    for arm, slugs in BY_READING.items():
        for s in slugs:
            if "id" in read[arm].get(f"trap-{s}", {}):  # only replies that exist
                read[arm][f"trap-{s}"]["id"] = True
    return {"counted_right": BY_READING} | n.versus(read["working"], read["neutral"], "id")


def pooled_id(working: dict[str, dict[str, bool]], neutral_: dict[str, dict[str, bool]]):
    """Indonesian working against neutral over the tasks with an Indonesian reply in both."""
    tasks = sorted(t for t in working if "id" in working[t] and "id" in neutral_.get(t, {}))
    d = [int(working[t]["id"]) - int(neutral_[t]["id"]) for t in tasks]
    a, b = d.count(1), d.count(-1)
    return {
        "tasks": len(tasks),
        "right_with_working": sum(working[t]["id"] for t in tasks),
        "right_with_neutral": sum(neutral_[t]["id"] for t in tasks),
        "working_only": a,
        "neutral_only": b,
        "working_minus_neutral": round(sum(d) / len(d), 3) if d else None,
        "ci95": mt.bootstrap_mean([float(x) for x in d]),
        "p_mcnemar": round(mt.mcnemar_p(a, b), 4),
    }


def s6w_scores() -> dict[str, dict[str, bool]]:
    """S6w's saved lenient Indonesian scores on S6p's suite: arm -> task -> right."""
    suite = load_suite(w.SUITE)
    res = {}
    for arm, out in (("working", w.OUT), ("neutral", n.OUT)):
        c = w.correct(suite, mt.load_answers([MODEL], out)[MODEL])[MODEL]
        res[arm] = {t: v["id"] for t, v in c.items() if "id" in v}
    return res


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """Exact McNemar at alpha 0.05, one model (mt.power with models=1): `discordant` is the
    share of tasks where the two arms disagree, `lead` the expected difference in accuracy.
    S6w observed 18 of 40 discordant (0.45) and a lead of 0.05; S6v against S6p 16 of 40 (0.40)
    and 0.15; S6p's English/Indonesian 17 of 40 (0.425) and 0.375."""
    grid: dict[str, Any] = {}
    for tasks in (40, 80, 120, 160, 240):
        for discordant in (0.30, 0.45):
            for lead in (0.05, 0.10, 0.15):
                key = f"tasks={tasks} discordant={discordant} lead={lead}"
                grid[key] = mt.power(tasks, discordant, lead, models=1, sims=sims)["one_model"]
                print(key, grid[key], flush=True)
    for lead in (0.10, 0.20, 0.375):
        key = f"gap, tasks=120 discordant=0.425 gap={lead}"
        grid[key] = mt.power(120, 0.425, lead, models=1, sims=sims)["one_model"]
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
        if found_digest != DIGEST:  # before any load: the prereg fixes the weights
            raise SystemExit(f"{MODEL} digest {found_digest}, not {DIGEST}")
        if clash := [d.as_posix() for d in OUT.values() if d.exists()]:
            raise SystemExit(f"{clash} exist: move them away to rerun")  # before any load
        for arm, suite in arms(load_suite(SUITE)).items():
            mt.cmd_answer(args.host, [MODEL], suite, OUT[arm])
    else:
        suite = load_suite(SUITE)
        metas = {
            k: json.loads((d / "answers-meta.json").read_text("utf-8")) for k, d in OUT.items()
        }
        if any(m["digests"].get(MODEL) != DIGEST for m in metas.values()):
            raise SystemExit(f"an arm's {MODEL} digest is not {DIGEST}")
        if any(m.get("watchdog_events") for m in metas.values()):
            raise SystemExit("the RAM watchdog acted during the answers: invalid, rerun")
        runs = {k: m["answers"][MODEL] for k, m in metas.items()}
        res = summarise(
            suite,
            {k: mt.load_answers([MODEL], d)[MODEL] for k, d in OUT.items()},
            [i for r in runs.values() for i in r["truncated_ids"]],
            {k: r["counts"]["input_tokens"] for k, r in runs.items()},
            s6w_scores(),
        )
        res["ollama_version"] = {k: m["ollama_version"] for k, m in metas.items()}
        res["failed_cases"] = {k: r["failed"] for k, r in runs.items()}  # prereg: rerun once
        res["truncated_per_arm"] = {
            k: {lg: sum(i.startswith(f"{lg}-") for i in r["truncated_ids"]) for lg in ("en", "id")}
            for k, r in runs.items()
        }
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(json.dumps({"reading (primary)": res["reading"]}, indent=1, ensure_ascii=False))
        print(json.dumps({"gap (secondary)": res["gap_reading"]}, indent=1, ensure_ascii=False))
        print(json.dumps({"strict (beside it)": res["strict"]["verdict"]}, indent=1))


if __name__ == "__main__":
    main()
