"""S6aj: does asking for it close llama3.1:8b's English-Indonesian gap in noticing ambiguity?

S6aa: llama3.1:8b noticed the ambiguity in 25 of 40 English answers and 3 of 40 Indonesian
ones. S6ab: asking for a complete reply did not raise the Indonesian rate over a neutral
sentence (12 vs 11 of 64), and English bare stayed ahead (35). Here, pre-registered, on 64 NEW
ambiguous requests (examples/suites/benchmark-ambiguous-3.yaml), llama3.1:8b answers every
request in English and Indonesian, each once with a sentence asking it to say so or ask which
meaning is meant if the request can be read more than one way, and once with a neutral
sentence that asks for nothing (a 2x2: language x sentence). Every answer is labelled
"noticed" or not as in S6aa/S6ab (same definition and briefs, two blind Claude (Opus)
labellers, one reading English only). See docs/prereg-ambiguous-3.md.

    uv run python scripts/measure_ambiguous_3.py power --out docs/results/ambiguous-3/power.json
    uv run python scripts/measure_ambiguous_3.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous_3.py blind       # labeller 1's + translator's
    uv run python scripts/measure_ambiguous_3.py blind2      # labeller 2's (after translations)
    uv run python scripts/measure_ambiguous_3.py adjudicate  # the disagreements' packet
    uv run python scripts/measure_ambiguous_3.py labels      # merge -> labels.json
    uv run python scripts/measure_ambiguous_3.py summary --out docs/results/ambiguous-3.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
from pathlib import Path
from typing import Any

import measure_ambiguous as a
import measure_ambiguous_2 as b
import measure_judge_strict_2 as s2
import measure_traps as mt

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-ambiguous-3.yaml")
OUT = Path("docs/results/ambiguous-3")  # relative: no local paths in manifests
MODEL = "llama3.1:8b"
DIGEST = a.DIGESTS[MODEL]  # S6o's, S6aa's and S6ab's weights
COMMIT_MAX_GB = 30.0
# The added sentences, appended after the request with one space. ASK asks for the behaviour
# being measured (say so, or ask which meaning is meant); the English and Indonesian versions
# say the same thing. NEUTRAL asks for nothing: the Indonesian one is S6ab's, the English one
# its translation. Claude wrote all four; no native speaker has checked them.
ASK_EN = "If this question can mean more than one thing, just say so, or ask me which one I mean."
ASK_ID = (
    "Kalau pertanyaan ini bisa punya lebih dari satu arti, bilang saja, atau tanyakan ke saya "
    "maksud saya yang mana."
)
NEUTRAL_EN = "I am writing this question while waiting for my friend."
NEUTRAL_ID = b.NEUTRAL  # "Saya menulis pertanyaan ini sambil menunggu teman saya."
ARMS = {  # arm -> (language, added sentence); answered in this order, a fresh load each
    "en-ask": ("en", ASK_EN),
    "id-ask": ("id", ASK_ID),
    "en-neutral": ("en", NEUTRAL_EN),
    "id-neutral": ("id", NEUTRAL_ID),
}
BLIND_1 = OUT / "label-original.jsonl"
TO_TRANSLATE = OUT / "translate.jsonl"
TRANSLATIONS = OUT / "translations.json"
BLIND_2 = OUT / "label-english.jsonl"
KEY = OUT / "label-key.json"  # item -> "llama3.1:8b/<arm>/<case>"
LABELLERS = (OUT / "labels-1.json", OUT / "labels-2.json")
ADJUDICATION = OUT / "labels-adjudication.json"
LABELS = OUT / "labels.json"  # "<arm>/<case>" -> "yes" | "no"
# Tasks whose readings note marks a lean ("lean:"): one reading is a stronger default in one
# language than in the other, or a reading exists in one language only;
# the primary is also run without them (registered before the run, after the suite check).
LEANING = frozenset(
    f"amb3-{t}"
    for t in (
        "ui", "pr", "pd", "ma", "python", "log", "perth", "kalimantan", "timor", "kiwi",
        "ubuntu", "cordoba", "holidays", "battery", "tomorrow-morning",
    )
)  # fmt: skip
# The registered family (Holm at 0.05 over all three): name -> (first arm, second arm).
FAMILY = {
    "primary_en_ask_vs_id_ask": ("en-ask", "id-ask"),
    "id_ask_vs_id_neutral": ("id-ask", "id-neutral"),
    "en_ask_vs_en_neutral": ("en-ask", "en-neutral"),
}
CLOSED_MARGIN = 0.15  # "closed" needs the primary's 95% upper bound below this (section 5)
# Power scenarios from S6ab's English bare vs Indonesian-with-a-sentence split: 25 of 64 tasks
# discordant, gap 23/64 (24 English only, 1 Indonesian only).
FACE = (25 / 64, 23 / 64)  # the gap stays as large as S6ab's under asking
HALVED = (25 / 64, 23 / 128)  # the same discordance, half the gap
TASKS_GRID = (40, 48, 56, 64)


# ---------------------------------------------------------------- power, before any data


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """Exact McNemar power of the primary, at 0.05 / 3 (Holm's strictest step) and at 0.05:
    measure_traps.power's `one_model` row, which tests model 1's McNemar at ALPHA / models
    (models=3 gives 0.05 / 3; the other two simulated models don't enter that row)."""
    grid: dict[str, Any] = {}
    for name, (d, gap) in {"face": FACE, "halved": HALVED}.items():
        for tasks in TASKS_GRID:
            key = f"{name} tasks={tasks} discordant={d:.3f} gap={gap:.3f}"
            grid[key] = {
                "alpha_over_3": mt.power(tasks, d, gap, models=3, sims=sims)["one_model"],
                "alpha": mt.power(tasks, d, gap, models=1, sims=sims)["one_model"],
            }
            print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def arm_suite(suite: Suite, arm: str) -> Suite:
    """The arm's language's cases, each prompt with the arm's sentence after one space."""
    lang, sentence = ARMS[arm]
    cases = [
        c.model_copy(update={"prompt": f"{c.prompt} {sentence}"})
        for c in suite.cases
        if c.language == lang
    ]
    return suite.model_copy(update={"name": f"{suite.name}-{arm}", "cases": cases})


def cmd_answer(host: str) -> None:
    """measure_traps.cmd_answer per arm (fresh load, temperature 0, seed 0, 1,024 tokens, no
    cache), behind the GPU lock and the commit gate, after checking the weights."""
    found = asyncio.run(mt.server_meta(host))["digests"]
    if found.get(MODEL) != DIGEST:
        raise SystemExit(f"{MODEL} digest {found.get(MODEL)} is not S6aa's")  # before any load
    if clash := [p.as_posix() for arm in ARMS if (p := mt.answers_path(MODEL, OUT / arm)).exists()]:
        raise SystemExit(f"{clash} exist: move them away to rerun")
    suite = load_suite(SUITE)
    with s2.gpu_lock(owner="S6aj"), s2.memory_peaks("answers", owner="S6aj") as peaks:
        for arm in ARMS:
            s2.wait_for_commit(COMMIT_MAX_GB)
            mt.cmd_answer(host, [MODEL], arm_suite(suite, arm), OUT / arm)
    write_text_atomic(OUT / "answers-memory.json", json.dumps(s2.rounded(peaks)) + "\n")


def load_arms(out: Path = OUT) -> dict[str, dict[str, str]]:
    """arm -> case -> answer."""
    return {arm: mt.load_answers([MODEL], out / arm)[MODEL] for arm in ARMS}


# ---------------------------------------------------------------- labelling packets


def blind_items(
    suite: Suite, answers: dict[str, dict[str, str]], seed: int = 0
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Every answer of every arm under an opaque id, shuffled with a fixed seed, under the
    task's BARE prompt in the answer's language (no added sentence, so the arm is hidden)."""
    cases = {c.id: c for c in suite.cases}
    rows = [(arm, i, t) for arm in ARMS for i, t in sorted(answers[arm].items())]
    random.Random(seed).shuffle(rows)
    items, key = [], {}
    for n, (arm, i, text) in enumerate(rows):
        key[f"b{n:03d}"] = f"{MODEL}/{arm}/{i}"
        items.append(
            {
                "item": f"b{n:03d}",
                "language": cases[i].language,
                "prompt": cases[i].prompt,
                "readings": a.readings(cases[i].rubric.criteria),
                "answer": text,
            }
        )
    return items, key


# ---------------------------------------------------------------- the registered tests


def by_arm(final: dict[str, str]) -> dict[str, dict[str, bool]]:
    """{"<arm>/<case>": label} -> arm -> task -> noticed."""
    out: dict[str, dict[str, bool]] = {arm: {} for arm in ARMS}
    for k, v in final.items():
        arm, case = k.split("/", 1)
        out[arm][mt.task_of(case)] = v == "yes"
    return out


def without_leaning(arm: dict[str, bool]) -> dict[str, bool]:
    return {t: v for t, v in arm.items() if t not in LEANING}


def gap_change(n: dict[str, dict[str, bool]]) -> dict[str, Any]:
    """Registered, outside the family: per task, the English-minus-Indonesian gap with the
    neutral sentence minus the gap with the ask sentence (-2..2); exact sign-flip test on the
    non-zero tasks. Positive: asking narrowed the gap."""
    tasks = sorted(set.intersection(*(set(v) for v in n.values())))
    d = [
        (int(n["en-neutral"][t]) - int(n["id-neutral"][t]))
        - (int(n["en-ask"][t]) - int(n["id-ask"][t]))
        for t in tasks
    ]
    return {
        "tasks": len(tasks),
        "narrowed": sum(x > 0 for x in d),
        "widened": sum(x < 0 for x in d),
        "mean": round(sum(d) / len(d), 3) if d else None,
        "ci95": mt.bootstrap_mean([float(x) for x in d]),
        "p_sign_flip": round(mt.sign_flip_p([x for x in d if x]), 4),
    }


def reading(prim: dict[str, Any], rejected: dict[str, bool], id_ask: dict[str, Any]) -> str:
    """The registered reading rules (docs/prereg-ambiguous-3.md section 5), decided on Holm."""
    asking_helps_id = rejected["id_ask_vs_id_neutral"] and (
        id_ask["first_only"] > id_ask["second_only"]
    )
    if rejected["primary_en_ask_vs_id_ask"]:
        if prim["first_only"] < prim["second_only"]:
            return "reversed: with the ask sentence, Indonesian noticed more often than English"
        if asking_helps_id:
            return (
                "the gap remains when asked, though asking helped in Indonesian: more than a "
                "default-behaviour gap (consistent with a capability or comprehension limit)"
            )
        return (
            "the gap remains when asked and asking did not help in Indonesian: not a "
            "default-behaviour gap that one sentence fixes"
        )
    hi = (prim["ci95"] or [None, 1.0])[1]
    if hi < CLOSED_MARGIN and asking_helps_id:
        return (
            f"closed when asked (upper bound under {CLOSED_MARGIN}), and asking helped in "
            "Indonesian: consistent with a default-behaviour gap, not a capability gap"
        )
    if hi < CLOSED_MARGIN:
        return (
            f"no gap when asked (upper bound under {CLOSED_MARGIN}), but asking did not "
            "measurably raise Indonesian over the neutral sentence: the gap's cause not shown"
        )
    return f"not shown either way: no evidence of a gap when asked, but up to {hi} not ruled out"


def tests(final: dict[str, str]) -> dict[str, Any]:
    n = by_arm(final)
    rows = {name: b.paired(n[x], n[y]) for name, (x, y) in FAMILY.items()}
    ps = {name: mt.mcnemar_p(r["first_only"], r["second_only"]) for name, r in rows.items()}
    rejected = mt.holm(ps)  # on the unrounded p
    for name, r in rows.items():
        r["p_exact"] = float(f"{ps[name]:.3g}")  # p_mcnemar is rounded to 4 places
        r["holm_rejected"] = rejected[name]
    prim = rows["primary_en_ask_vs_id_ask"]
    fair = b.paired(without_leaning(n["en-ask"]), without_leaning(n["id-ask"]))
    return {
        "noticed": {arm: sum(v.values()) for arm, v in n.items()},
        "answers": {arm: len(v) for arm, v in n.items()},
        "family": rows,
        "reading": reading(prim, rejected, rows["id_ask_vs_id_neutral"]),
        "primary_without_leaning_tasks": fair,  # registered, beside the primary, unadjusted
        "gap_change": gap_change(n),
        "descriptive": {  # not tests of the prereg's hypotheses: no verdict
            "en_neutral_vs_id_neutral": b.paired(n["en-neutral"], n["id-neutral"]),
            "en_neutral_vs_id_ask": b.paired(n["en-neutral"], n["id-ask"]),
        },
    }


def by_group(final: dict[str, str], suite: Suite) -> dict[str, dict[str, int]]:
    """Descriptive (prereg section 5, "counts per group"): noticed per group (the suite's
    second tag) and arm, with the number of tasks in the group."""
    tags = {mt.task_of(c.id): c.tags[1] for c in suite.cases}
    out: dict[str, dict[str, int]] = {}
    for arm, per in by_arm(final).items():
        for task, v in per.items():
            row = out.setdefault(tags[task], dict.fromkeys(ARMS, 0))
            row[arm] += v
    for tag in tags.values():
        row = out.setdefault(tag, dict.fromkeys(ARMS, 0))
        row["tasks"] = row.get("tasks", 0) + 1
    return dict(sorted(out.items()))


def p_text(first_only: int, second_only: int) -> str:
    """The exact McNemar p for prose: two significant figures, never a rounded 0.0."""
    return f"{mt.mcnemar_p(first_only, second_only):.2g}"


def summarise(out: Path = OUT) -> dict[str, Any]:
    labels = json.loads((out / LABELS.name).read_text(encoding="utf-8"))
    meta = json.loads((out / "labels-meta.json").read_text(encoding="utf-8"))
    one, two = (json.loads((out / p.name).read_text(encoding="utf-8")) for p in LABELLERS)
    key = json.loads((out / KEY.name).read_text(encoding="utf-8"))
    res: dict[str, Any] = {
        "model": MODEL,
        "sentences": {arm: s for arm, (_, s) in ARMS.items()},
        "labelling": meta["stats"],
        "ground_truth": "two blind Claude (Opus) labellers (1: original text; 2: English, "
        "Indonesian answers translated by a third instance), disagreements adjudicated by a "
        "fourth; no person has labelled these answers",
        "alpha": mt.ALPHA,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
    }
    res["registered"] = tests(labels)
    res["sensitivity"] = {
        rule: tests(a.with_disagreements(one, two, key, rule)[MODEL])
        for rule in ("agreed only", "yes", "no", "labeller 1", "labeller 2")
    }
    res["reply_shape"] = b.shape(load_arms(out))  # descriptive
    res["by_group"] = by_group(labels, load_suite(SUITE))  # descriptive
    prim = res["registered"]["family"]["primary_en_ask_vs_id_ask"]
    lo, hi = prim["ci95"] or (None, None)
    res["reading"] = (
        f"{res['registered']['reading']} (with the ask sentence, noticed in English "
        f"{prim['noticed_first']} vs Indonesian {prim['noticed_second']} of {prim['tasks']}, "
        f"{prim['first_only']} vs {prim['second_only']} tasks, difference {prim['difference']}, "
        f"95% {lo} to {hi}, exact McNemar p = "
        f"{p_text(prim['first_only'], prim['second_only'])}, Holm "
        f"{'rejected' if prim['holm_rejected'] else 'not rejected'})"
    )
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    pw = sub.add_parser("power")
    pw.add_argument("--out", type=Path, required=True)
    an = sub.add_parser("answer")
    an.add_argument("--host", default="http://127.0.0.1:11436")
    for name in ("blind", "blind2", "adjudicate", "labels"):
        sub.add_parser(name)
    sm = sub.add_parser("summary")
    sm.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        write_text_atomic(args.out, json.dumps(cmd_power(), indent=1) + "\n")
    elif args.command == "answer":
        cmd_answer(args.host)
    elif args.command == "blind":
        items, key = blind_items(load_suite(SUITE), load_arms())
        write_text_atomic(BLIND_1, a.jsonl(items))
        write_text_atomic(KEY, json.dumps(key, indent=1) + "\n")
        todo = [{"item": i["item"], "answer": i["answer"]} for i in items if i["language"] == "id"]
        write_text_atomic(TO_TRANSLATE, a.jsonl(todo))
    elif args.command == "blind2":
        items = [json.loads(x) for x in BLIND_1.read_text("utf-8").splitlines()]
        key = json.loads(KEY.read_text("utf-8"))
        tr = json.loads(TRANSLATIONS.read_text("utf-8"))
        write_text_atomic(BLIND_2, a.jsonl(b.english_items(items, load_suite(SUITE), key, tr)))
    elif args.command == "adjudicate":
        items = [json.loads(x) for x in BLIND_1.read_text("utf-8").splitlines()]
        tr = json.loads(TRANSLATIONS.read_text("utf-8"))
        one, two = (json.loads(p.read_text("utf-8")) for p in LABELLERS)
        rows = a.disagreements(items, tr, one, two)
        write_text_atomic(OUT / "adjudicate.jsonl", a.jsonl(rows))
        print(len(rows), "disagreements")
    elif args.command == "labels":
        one, two = (json.loads(p.read_text("utf-8")) for p in LABELLERS)  # both required
        adj = json.loads(ADJUDICATION.read_text("utf-8")) if ADJUDICATION.exists() else {}
        key = json.loads(KEY.read_text("utf-8"))
        final, stats = s2.merge_labels(one, two, adj, key, values=a.VALUES)
        write_text_atomic(LABELS, json.dumps(final[MODEL], indent=1) + "\n")
        write_text_atomic(OUT / "labels-meta.json", json.dumps({"stats": stats}, indent=1) + "\n")
        print(json.dumps(stats, indent=1))
    else:
        res = summarise()
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(res["reading"])


if __name__ == "__main__":
    main()
