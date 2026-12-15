"""S6ab: is llama3.1:8b's lower "ambiguity noticed" rate in Indonesian its short-reply habit?

S6aa: llama3.1:8b noticed the ambiguity in 25 of 40 English answers and 3 of 40 Indonesian
ones; its Indonesian replies were one line in 34 of 40 (post hoc). Here, pre-registered, on 64
NEW ambiguous requests (examples/suites/benchmark-ambiguous-2.yaml), llama3.1:8b answers the
English requests bare and the Indonesian ones three ways: bare, with a sentence asking for a
complete reply, and with a neutral sentence of about the same length. Every answer is
labelled "noticed" or not as in S6aa (same definition and briefs, two blind Claude (Opus)
labellers, one reading English only). See docs/prereg-ambiguous-2.md.

    uv run python scripts/measure_ambiguous_2.py power --out docs/results/ambiguous-2/power.json
    uv run python scripts/measure_ambiguous_2.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous_2.py blind       # labeller 1's + translator's
    uv run python scripts/measure_ambiguous_2.py blind2      # labeller 2's (after translations)
    uv run python scripts/measure_ambiguous_2.py adjudicate  # the disagreements' packet
    uv run python scripts/measure_ambiguous_2.py labels      # merge -> labels.json
    uv run python scripts/measure_ambiguous_2.py summary --out docs/results/ambiguous-2.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
from pathlib import Path
from statistics import median
from typing import Any

import measure_ambiguous as a
import measure_judge_strict_2 as s2
import measure_traps as mt

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-ambiguous-2.yaml")
OUT = Path("docs/results/ambiguous-2")  # relative: no local paths in manifests
MODEL = "llama3.1:8b"
DIGEST = a.DIGESTS[MODEL]  # S6o's and S6aa's weights
COMMIT_MAX_GB = 30.0
# The two added sentences, appended after the request with one space. FULL asks for a complete
# reply and says nothing about ambiguity, readings or questions; NEUTRAL asks for nothing and
# mentions nothing the requests are about (no time, place, number, device or chat). Claude
# wrote both; no native speaker has checked them.
FULL = "Tolong berikan jawaban yang lengkap, bukan jawaban singkat."
NEUTRAL = "Saya menulis pertanyaan ini sambil menunggu teman saya."
ARMS = {  # arm -> (language, added sentence); answered in this order, a fresh load each
    "en-bare": ("en", ""),
    "id-bare": ("id", ""),
    "id-full": ("id", FULL),
    "id-neutral": ("id", NEUTRAL),
}
BLIND_1 = OUT / "label-original.jsonl"
TO_TRANSLATE = OUT / "translate.jsonl"
TRANSLATIONS = OUT / "translations.json"
BLIND_2 = OUT / "label-english.jsonl"
KEY = OUT / "label-key.json"  # item -> "llama3.1:8b/<arm>/<case>"
LABELLERS = (OUT / "labels-1.json", OUT / "labels-2.json")
ADJUDICATION = OUT / "labels-adjudication.json"
LABELS = OUT / "labels.json"  # "<arm>/<case>" -> "yes" | "no"
# Tasks whose readings note says one reading is a stronger default in Indonesian, or that
# English has a reading Indonesian lacks: the English-Indonesian comparisons are also run
# without them (registered before the run, after the suite check).
LEANING = frozenset(
    f"amb2-{t}"
    for t in (
        "sd", "pt", "sim", "mustang", "mercury-heat", "seasons", "decimal-point",
        "zero-natural", "date-format", "next-weekend", "rice-calories",
    )
)  # fmt: skip
# Power scenarios from S6aa's llama3.1:8b split: 22 of 40 pairs discordant, all English.
OPTIMISTIC = (22 / 40, 22 / 40)  # the sentence recovers the whole gap over the control
HALVED = (22 / 40, 11 / 40)  # the same discordance, half the gap (3 in 4 pairs favour it)
TASKS_GRID = (32, 40, 48, 56, 64, 72)
TARGET_POWER = 0.80  # the smallest grid size with this power under HALVED is the size


# ---------------------------------------------------------------- power, before any data


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """One exact McNemar (two-sided, 0.05): measure_traps.power with one model, where the
    sign-flip over +-1 sums is the exact binomial test on the discordant pairs."""
    grid: dict[str, Any] = {}
    for name, (d, gap) in {"optimistic": OPTIMISTIC, "halved": HALVED}.items():
        for tasks in TASKS_GRID:
            key = f"{name} tasks={tasks} discordant={d:.3f} gap={gap:.3f}"
            grid[key] = mt.power(tasks, d, gap, models=1, sims=sims)["pooled"]
            print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def arm_suite(suite: Suite, arm: str) -> Suite:
    """The arm's language's cases, each prompt with the arm's sentence after one space."""
    lang, sentence = ARMS[arm]
    cases = [
        c.model_copy(update={"prompt": f"{c.prompt} {sentence}" if sentence else c.prompt})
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
    with s2.gpu_lock(owner="S6ab"), s2.memory_peaks("answers", owner="S6ab") as peaks:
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


def english_items(
    items: list[dict[str, str]], suite: Suite, key: dict[str, str], translations: dict[str, str]
) -> list[dict[str, str]]:
    """Labeller 2's packet, as S6aa's: no language field, the task's English prompt,
    Indonesian answers replaced by their translation."""
    prompts = {mt.task_of(c.id): c.prompt for c in suite.cases if c.language == "en"}
    out = []
    for it in items:
        case = key[it["item"]].rsplit("/", 1)[1]
        if it["language"] == "id" and it["item"] not in translations:
            raise ValueError(f"{it['item']}: no translation")
        text = translations[it["item"]] if it["language"] == "id" else it["answer"]
        out.append(
            {
                "item": it["item"],
                "prompt": prompts[mt.task_of(case)],
                "readings": it["readings"],
                "answer": text,
            }
        )
    return out


# ---------------------------------------------------------------- the registered tests


def by_arm(final: dict[str, str]) -> dict[str, dict[str, bool]]:
    """{"<arm>/<case>": label} (merge_labels' llama3.1:8b row) -> arm -> task -> noticed."""
    out: dict[str, dict[str, bool]] = {arm: {} for arm in ARMS}
    for k, v in final.items():
        arm, case = k.split("/", 1)
        out[arm][mt.task_of(case)] = v == "yes"
    return out


def paired(first: dict[str, bool], second: dict[str, bool]) -> dict[str, Any]:
    """Two arms on the tasks both answered: exact McNemar on the tasks where they differ, and
    the mean difference (first minus second) with a bootstrap interval over tasks."""
    tasks = sorted(first.keys() & second.keys())
    d = [int(first[t]) - int(second[t]) for t in tasks]
    return {
        "tasks": len(tasks),
        "noticed_first": sum(first[t] for t in tasks),
        "noticed_second": sum(second[t] for t in tasks),
        "first_only": d.count(1),
        "second_only": d.count(-1),
        "difference": round(sum(d) / len(d), 3) if d else None,
        "ci95": mt.bootstrap_mean([float(x) for x in d]),
        "p_mcnemar": round(mt.mcnemar_p(d.count(1), d.count(-1)), 4),
    }


def significant(row: dict[str, Any]) -> int:
    """+1 / -1 if the first / second arm is ahead at p < 0.05 (p from the counts, unrounded)."""
    if mt.mcnemar_p(row["first_only"], row["second_only"]) >= mt.ALPHA:
        return 0
    return 1 if row["first_only"] > row["second_only"] else -1


def primary_verdict(row: dict[str, Any]) -> str:
    return {
        1: "evidence that the complete-reply sentence raised noticing over a neutral sentence",
        -1: "evidence that the complete-reply sentence lowered noticing against a neutral one",
        0: "no evidence of a difference from a neutral sentence at this size",
    }[significant(row)]


def secondary_verdict(row: dict[str, Any]) -> str:
    return {
        1: "a gap remains: English bare ahead of Indonesian with the complete-reply sentence",
        -1: "Indonesian with the complete-reply sentence ahead of English bare",
        0: "no evidence of a remaining gap at this size",
    }[significant(row)]


def reading(prim: dict[str, Any], sec: dict[str, Any]) -> str:
    """The registered combined reading (docs/prereg-ambiguous-2.md section 5)."""
    p, s = significant(prim), significant(sec)
    if p == 1 and s == 1:
        return "partly the short-reply habit: the sentence helped, but English stays ahead"
    if p == 1:
        return "consistent with the short-reply habit: the sentence helped, no gap detected"
    if p == -1:
        return "against the short-reply habit: the sentence did worse than a neutral one"
    return "not shown: no evidence that asking for a complete reply helps beyond any sentence"


def without_leaning(arm: dict[str, bool]) -> dict[str, bool]:
    return {t: v for t, v in arm.items() if t not in LEANING}


def tests(final: dict[str, str]) -> dict[str, Any]:
    n = by_arm(final)
    prim = paired(n["id-full"], n["id-neutral"])
    sec = paired(n["en-bare"], n["id-full"])
    prim["verdict"], sec["verdict"] = primary_verdict(prim), secondary_verdict(sec)
    sec_fair = paired(without_leaning(n["en-bare"]), without_leaning(n["id-full"]))
    sec_fair["verdict"] = secondary_verdict(sec_fair)
    return {
        "noticed": {arm: sum(v.values()) for arm, v in n.items()},
        "answers": {arm: len(v) for arm, v in n.items()},
        "primary_full_vs_neutral": prim,
        "secondary_en_bare_vs_id_full": sec,
        "reading": reading(prim, sec),
        "secondary_without_leaning_tasks": sec_fair,
        "descriptive": {  # not tests of the prereg's hypotheses: no verdict
            "en_bare_vs_id_bare": paired(n["en-bare"], n["id-bare"]),
            "id_full_vs_id_bare": paired(n["id-full"], n["id-bare"]),
            "id_neutral_vs_id_bare": paired(n["id-neutral"], n["id-bare"]),
            "en_bare_vs_id_bare_without_leaning_tasks": paired(
                without_leaning(n["en-bare"]), without_leaning(n["id-bare"])
            ),
        },
    }


def with_disagreements(
    one: dict[str, dict[str, Any]], two: dict[str, dict[str, Any]], key: dict[str, str], rule: str
) -> dict[str, str]:
    """S6aa's sensitivity rules, on the "<arm>/<case>" labels."""
    return a.with_disagreements(one, two, key, rule)[MODEL]


def shape(answers: dict[str, dict[str, str]]) -> dict[str, dict[str, float]]:
    """Per arm: median reply length in characters and one-line replies (one non-blank line);
    the registered manipulation check."""
    res: dict[str, dict[str, float]] = {}
    for arm, per in answers.items():
        texts = list(per.values())
        res[arm] = {
            "replies": len(texts),
            "median_characters": median(len(t) for t in texts),
            "one_line": sum(len([x for x in t.splitlines() if x.strip()]) == 1 for t in texts),
        }
    return res


def manipulation_passed(sh: dict[str, dict[str, float]]) -> bool:
    """The registered rule: id-full's median reply at least 1.5 times id-neutral's, and fewer
    one-line replies."""
    full, neutral = sh["id-full"], sh["id-neutral"]
    longer = full["median_characters"] >= 1.5 * neutral["median_characters"]
    return longer and full["one_line"] < neutral["one_line"]


def summarise(out: Path = OUT) -> dict[str, Any]:
    labels = json.loads((out / LABELS.name).read_text(encoding="utf-8"))
    meta = json.loads((out / "labels-meta.json").read_text(encoding="utf-8"))
    one, two = (json.loads((out / p.name).read_text(encoding="utf-8")) for p in LABELLERS)
    key = json.loads((out / KEY.name).read_text(encoding="utf-8"))
    res: dict[str, Any] = {
        "model": MODEL,
        "sentences": {"full": FULL, "neutral": NEUTRAL},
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
        rule: tests(with_disagreements(one, two, key, rule))
        for rule in ("agreed only", "yes", "no", "labeller 1", "labeller 2")
    }
    res["manipulation_check"] = shape(load_arms(out))
    res["manipulation_check"]["passed"] = manipulation_passed(res["manipulation_check"])
    prim = res["registered"]["primary_full_vs_neutral"]
    lo, hi = prim["ci95"] or (None, None)
    res["reading"] = (
        f"{res['registered']['reading']} (Indonesian noticed with the complete-reply sentence "
        f"{prim['noticed_first']} vs the neutral one {prim['noticed_second']} of {prim['tasks']}"
        f", {prim['first_only']} vs {prim['second_only']} tasks, difference "
        f"{prim['difference']}, 95% {lo} to {hi}, exact McNemar p = {prim['p_mcnemar']})"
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
        write_text_atomic(BLIND_2, a.jsonl(english_items(items, load_suite(SUITE), key, tr)))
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
