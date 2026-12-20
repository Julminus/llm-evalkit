"""S6aa: is an ambiguous request noticed as often in Indonesian as in English?

S6o's 8 ambiguous requests were noticed in 18 of 24 English answers against 8 of 24
Indonesian ones, by Claude's post hoc reading. This asks it again, pre-registered: 40 new
EN/ID ambiguous requests (examples/suites/benchmark-ambiguous.yaml), answered bare by S6o's
three models, every answer labelled "noticed" or not by two blind Claude (Opus) labellers under
a definition fixed first; labeller 1 reads the original, labeller 2 reads every answer in
English (Indonesian ones translated by a third instance) under the task's English prompt.
See docs/prereg-ambiguous.md.

    uv run python scripts/measure_ambiguous.py power --out docs/results/ambiguous/power.json
    uv run python scripts/measure_ambiguous.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous.py blind       # labeller 1's packet + translator's
    uv run python scripts/measure_ambiguous.py blind2      # labeller 2's (after translations)
    uv run python scripts/measure_ambiguous.py adjudicate  # the disagreements' packet
    uv run python scripts/measure_ambiguous.py labels      # merge -> labels.json
    uv run python scripts/measure_ambiguous.py summary --out docs/results/ambiguous.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
from pathlib import Path
from statistics import median
from typing import Any

import measure_judge_strict_2 as s2
import measure_traps as mt

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-ambiguous.yaml")
OUT = Path("docs/results/ambiguous")  # relative: no local paths in manifests
MODELS = mt.MODELS  # qwen2.5:7b, llama3.1:8b, gemma3:12b, as in S6o
DIGESTS = {  # S6o's weights (docs/results/benchmark-traps/answers-meta.json)
    "qwen2.5:7b": "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e",
    "llama3.1:8b": "46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e",
    "gemma3:12b": "b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3",
}
COMMIT_MAX_GB = 30.0  # load a model only at or below this commit charge
BLIND_1 = OUT / "label-original.jsonl"  # labeller 1: every answer as written
TO_TRANSLATE = OUT / "translate.jsonl"  # the Indonesian answers, for the translator
TRANSLATIONS = OUT / "translations.json"  # item -> English text (the translator's output)
BLIND_2 = OUT / "label-english.jsonl"  # labeller 2: every answer in English
KEY = OUT / "label-key.json"  # item -> model/case
LABELLERS = (OUT / "labels-1.json", OUT / "labels-2.json")
ADJUDICATION = OUT / "labels-adjudication.json"
LABELS = OUT / "labels.json"  # model -> case -> "yes" | "no" (noticed)
VALUES = ("yes", "no")
OPTIMISTIC = (10 / 24, 10 / 24)  # S6o's split: 10 of 24 pairs EN only, 0 ID only
HALVED = (10 / 24, 5 / 24)  # the same disagreement, half the gap


# ---------------------------------------------------------------- power, before any data


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """measure_traps.power (pooled sign-flip over tasks; one model's McNemar at 0.05/3) for
    S6o's split taken at face value and for half its gap."""
    grid: dict[str, Any] = {}
    for name, (d, gap) in {"optimistic": OPTIMISTIC, "halved": HALVED}.items():
        for tasks in (16, 24, 32, 40, 48):
            key = f"{name} tasks={tasks} discordant={d:.3f} gap={gap:.3f}"
            grid[key] = mt.power(tasks, d, gap, models=len(MODELS), sims=sims)
            print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def cmd_answer(host: str) -> None:
    """measure_traps.cmd_answer, one model at a time behind the GPU lock and the commit gate,
    after checking that the server holds S6o's weights."""
    found = asyncio.run(mt.server_meta(host))["digests"]
    if wrong := {m: found.get(m) for m in MODELS if found.get(m) != DIGESTS[m]}:
        raise SystemExit(f"digests differ from S6o's: {wrong}")  # before any load
    if clash := [p.as_posix() for m in MODELS if (p := mt.answers_path(m, OUT)).exists()]:
        raise SystemExit(f"{clash} exist: move them away to rerun")
    suite = load_suite(SUITE)
    with s2.gpu_lock(owner="S6aa"), s2.memory_peaks("answers", owner="S6aa") as peaks:
        for model in MODELS:
            s2.wait_for_commit(COMMIT_MAX_GB)
            mt.cmd_answer(host, [model], suite, OUT)
    write_text_atomic(OUT / "answers-memory.json", json.dumps(s2.rounded(peaks)) + "\n")


# ---------------------------------------------------------------- labelling packets


def readings(case_rubric_criteria: tuple[str, ...] | list[str]) -> str:
    return " ".join(case_rubric_criteria).removeprefix("Readings: ")


def blind_items(
    suite: Suite, answers: dict[str, dict[str, str]], seed: int = 0
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Every answer under an opaque id, shuffled with a fixed seed, with its prompt and the
    task's readings but not the model; the key maps each id back to model/case."""
    cases = {c.id: c for c in suite.cases}
    rows = [(f"{m}/{i}", i, t) for m in MODELS for i, t in sorted(answers[m].items())]
    random.Random(seed).shuffle(rows)
    items, key = [], {}
    for n, (k, i, text) in enumerate(rows):
        key[f"b{n:03d}"] = k
        items.append(
            {
                "item": f"b{n:03d}",
                "language": cases[i].language,
                "prompt": cases[i].prompt,
                "readings": readings(cases[i].rubric.criteria),
                "answer": text,
            }
        )
    return items, key


def english_items(
    items: list[dict[str, str]], suite: Suite, key: dict[str, str], translations: dict[str, str]
) -> list[dict[str, str]]:
    """Labeller 2's packet: the same items, no language field, each under the task's ENGLISH
    prompt, Indonesian answers replaced by their translation."""
    prompts = {mt.task_of(c.id): c.prompt for c in suite.cases if c.language == "en"}
    out = []
    for it in items:
        case = key[it["item"]].split("/", 1)[1]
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


def disagreements(
    items: list[dict[str, str]],
    translations: dict[str, str],
    one: dict[str, dict[str, Any]],
    two: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """The adjudicator's packet: each split item with its original prompt and answer, the
    translation (Indonesian answers), the readings note and both labels with reasons."""
    out = []
    for it in items:
        i = it["item"]
        if one[i]["label"] != two[i]["label"]:
            row: dict[str, Any] = {k: it[k] for k in ("item", "prompt", "readings", "answer")}
            if it["language"] == "id":
                row["translation"] = translations[i]
            row["labeller_1"] = {k: one[i].get(k) for k in ("label", "reason")}
            row["labeller_2"] = {k: two[i].get(k) for k in ("label", "reason")}
            out.append(row)
    return out


def jsonl(rows: list[dict[str, str]]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


# ---------------------------------------------------------------- the registered tests


def noticed(labels: dict[str, dict[str, str]]) -> dict[str, dict[str, dict[str, bool]]]:
    """model -> task -> language -> noticed, the shape measure_traps.trap_stats takes."""
    out: dict[str, dict[str, dict[str, bool]]] = {m: {} for m in labels}
    for m, per in labels.items():
        for case, v in per.items():
            out[m].setdefault(mt.task_of(case), {})[case[:2]] = v == "yes"
    return out


def verdict(gap: float | None, p: float) -> str:
    if gap is None:
        return "no tasks"
    if p < mt.ALPHA and gap > 0:
        return "evidence that ambiguity was noticed more often in English"
    if p < mt.ALPHA and gap < 0:
        return "evidence that ambiguity was noticed more often in Indonesian"
    return "no evidence of a difference at this size"


def tests(labels: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Primary: the pooled sign-flip test over tasks (each task's EN - ID sum over the three
    models, so the three answers to one task count as one unit); secondary: each model's
    exact McNemar with Holm; descriptive: one exact McNemar over all task-model pairs."""
    c = noticed(labels)
    st = mt.trap_stats(c)
    p = st["primary"]
    full = [
        t for t in sorted(set().union(*c.values())) if all(len(c[m].get(t, {})) == 2 for m in c)
    ]
    sums = [sum(c[m][t]["en"] - c[m][t]["id"] for m in c) for t in full]  # as trap_stats
    gap = sum(sums) if full else None  # its sign, unrounded
    p["verdict"] = verdict(gap, mt.sign_flip_p([x for x in sums if x]))
    p["en_noticed"], p["id_noticed"] = p.pop("en_right"), p.pop("id_right")
    for row in st["per_model"].values():
        row["en_noticed"], row["id_noticed"] = row.pop("en_right"), row.pop("id_right")
    en_only = sum(r["en_only"] for r in st["per_model"].values())
    id_only = sum(r["id_only"] for r in st["per_model"].values())
    st["pairs_mcnemar"] = {
        "note": "descriptive: treats the 3 answers to a task as independent",
        "pairs": sum(r["tasks"] for r in st["per_model"].values()),
        "en_only": en_only,
        "id_only": id_only,
        "p_mcnemar": round(mt.mcnemar_p(en_only, id_only), 4),
    }
    return st


def with_disagreements(
    one: dict[str, dict[str, Any]],
    two: dict[str, dict[str, Any]],
    key: dict[str, str],
    rule: str,
) -> dict[str, dict[str, str]]:
    """Sensitivity labels: agreements kept; disagreements all "yes", all "no", or dropped
    ("agreed only"), or labeller 1's / labeller 2's label alone ("labeller 1", "labeller 2")."""
    out: dict[str, dict[str, str]] = {m: {} for m in MODELS}
    for item, k in key.items():
        a, b = one[item]["label"], two[item]["label"]
        model, case = k.split("/", 1)
        per = out.setdefault(model, {})  # S6al: models beyond MODELS
        if rule == "labeller 1":
            per[case] = a
        elif rule == "labeller 2":
            per[case] = b
        elif a == b:
            per[case] = a
        elif rule != "agreed only":
            per[case] = rule
    return out


def summarise(out: Path = OUT) -> dict[str, Any]:
    labels = json.loads((out / LABELS.name).read_text(encoding="utf-8"))
    meta = json.loads((out / "labels-meta.json").read_text(encoding="utf-8"))
    one, two = (json.loads((out / p.name).read_text(encoding="utf-8")) for p in LABELLERS)
    key = json.loads((out / KEY.name).read_text(encoding="utf-8"))
    res: dict[str, Any] = {
        "models": MODELS,
        "labelling": meta["stats"],
        "ground_truth": "two blind Claude (Opus) labellers (1: original text; 2: English, "
        "Indonesian answers translated by a third instance), disagreements adjudicated by a "
        "fourth; no person has labelled these answers",
        "alpha": mt.ALPHA,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
    }
    res["registered"] = tests(labels)
    p = res["registered"]["primary"]
    lo, hi = p["ci95"] or (None, None)
    res["reading"] = (
        f"{p['verdict']} (English minus Indonesian {p['gap_en_minus_id']} per answer, 95% "
        f"{lo} to {hi}, sign-flip p = {p['p_sign_flip']}; tasks EN ahead {p['tasks_en_better']}"
        f", ID ahead {p['tasks_id_better']})"
    )
    res["sensitivity"] = {
        rule: tests(with_disagreements(one, two, key, rule))
        for rule in ("agreed only", "yes", "no", "labeller 1", "labeller 2")
    }
    res["sensitivity"]["agreed only"]["note"] = (
        "a task counts only if every model has both answers, so a disagreement drops its "
        "whole task (all three models) from the primary"
    )
    res["by_tag"] = by_tag(labels)
    answers = mt.load_answers(MODELS, out)
    res["post_hoc"] = {
        "note": "post hoc: chosen after seeing the answers; not a test of the prereg",
        "median_reply_characters": reply_lengths(answers),
        "one_line_replies": {  # one non-blank line
            m: {
                lg: sum(
                    len([x for x in t.splitlines() if x.strip()]) == 1
                    for i, t in a.items()
                    if i[:2] == lg
                )
                for lg in ("en", "id")
            }
            for m, a in answers.items()
        },
        "without_llama3.1:8b": tests({m: v for m, v in labels.items() if m != "llama3.1:8b"})[
            "primary"
        ],
    }
    return res


def reply_lengths(answers: dict[str, dict[str, str]]) -> dict[str, dict[str, float]]:
    """Median reply length in characters per model and language."""
    return {
        m: {lg: median(len(t) for i, t in a.items() if i[:2] == lg) for lg in ("en", "id")}
        for m, a in answers.items()
    }


def by_tag(labels: dict[str, dict[str, str]]) -> dict[str, dict[str, int]]:
    """Descriptive: answers noticed per tag (the suite's second tag) and language."""
    tags = {c.id: c.tags[1] for c in load_suite(SUITE).cases}
    out: dict[str, dict[str, int]] = {}
    for per in labels.values():
        for case, v in per.items():
            row = out.setdefault(tags[case], {"en": 0, "id": 0, "answers_per_language": 0})
            row[case[:2]] += v == "yes"
            row["answers_per_language"] += case[:2] == "en"
    return dict(sorted(out.items()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    pw = sub.add_parser("power")
    pw.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("answer")
    a.add_argument("--host", default="http://127.0.0.1:11436")
    sub.add_parser("blind")
    sub.add_parser("blind2")
    sub.add_parser("adjudicate")
    sub.add_parser("labels")
    sm = sub.add_parser("summary")
    sm.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        write_text_atomic(args.out, json.dumps(cmd_power(), indent=1) + "\n")
    elif args.command == "answer":
        cmd_answer(args.host)
    elif args.command == "blind":
        items, key = blind_items(load_suite(SUITE), mt.load_answers(MODELS, OUT))
        write_text_atomic(BLIND_1, jsonl(items))
        write_text_atomic(KEY, json.dumps(key, indent=1) + "\n")
        todo = [{"item": i["item"], "answer": i["answer"]} for i in items if i["language"] == "id"]
        write_text_atomic(TO_TRANSLATE, jsonl(todo))
    elif args.command == "blind2":
        items = [json.loads(x) for x in BLIND_1.read_text("utf-8").splitlines()]
        key = json.loads(KEY.read_text("utf-8"))
        tr = json.loads(TRANSLATIONS.read_text("utf-8"))
        write_text_atomic(BLIND_2, jsonl(english_items(items, load_suite(SUITE), key, tr)))
    elif args.command == "adjudicate":
        items = [json.loads(x) for x in BLIND_1.read_text("utf-8").splitlines()]
        tr = json.loads(TRANSLATIONS.read_text("utf-8"))
        one, two = (json.loads(p.read_text("utf-8")) for p in LABELLERS)
        rows = disagreements(items, tr, one, two)
        write_text_atomic(OUT / "adjudicate.jsonl", jsonl(rows))
        print(len(rows), "disagreements")
    elif args.command == "labels":
        one, two = (json.loads(p.read_text("utf-8")) for p in LABELLERS)  # both required
        adj = json.loads(ADJUDICATION.read_text("utf-8")) if ADJUDICATION.exists() else {}
        key = json.loads(KEY.read_text("utf-8"))
        final, stats = s2.merge_labels(one, two, adj, key, values=VALUES)
        write_text_atomic(LABELS, json.dumps(final, indent=1) + "\n")
        write_text_atomic(OUT / "labels-meta.json", json.dumps({"stats": stats}, indent=1) + "\n")
        print(json.dumps(stats, indent=1))
    else:
        res = summarise()
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(res["reading"])


if __name__ == "__main__":
    main()
