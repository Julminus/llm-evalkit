"""S6ak: does S6aj's English-Indonesian gap under the ask sentence replicate on new requests,
and does it survive a second Indonesian wording that is hard to repeat back?

S6aj: with a sentence asking it to say so (or ask which meaning is meant) when a request can be
read more than one way, llama3.1:8b noticed the ambiguity in 61 of 64 English answers and 22 of
64 Indonesian ones; 11 Indonesian replies answered the sentence itself, 7 of them repeating its
last words ("Maksud saya yang mana."), and its English control sentence was not inert. Here,
pre-registered, on 64 NEW ambiguous requests (examples/suites/benchmark-ambiguous-4.yaml),
llama3.1:8b answers in five arms: English and Indonesian bare, English and Indonesian with
S6aj's ask sentence (unchanged), and Indonesian with a second ask wording. Every answer is
labelled "noticed" or not as in S6aa/S6ab/S6aj (same definition and briefs, two blind Claude
(Opus) labellers, one reading English only). See docs/prereg-ambiguous-4.md.

    uv run python scripts/measure_ambiguous_4.py power --out docs/results/ambiguous-4/power.json
    uv run python scripts/measure_ambiguous_4.py answer --host http://127.0.0.1:11436
    uv run python scripts/measure_ambiguous_4.py blind       # labeller 1's + translator's
    uv run python scripts/measure_ambiguous_4.py blind2      # labeller 2's (after translations)
    uv run python scripts/measure_ambiguous_4.py adjudicate  # the disagreements' packet
    uv run python scripts/measure_ambiguous_4.py labels      # merge -> labels.json
    uv run python scripts/measure_ambiguous_4.py summary --out docs/results/ambiguous-4.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
from pathlib import Path
from typing import Any

import measure_ambiguous as a
import measure_ambiguous_2 as b
import measure_ambiguous_3 as c
import measure_judge_strict_2 as s2
import measure_traps as mt

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-ambiguous-4.yaml")
OUT = Path("docs/results/ambiguous-4")  # relative: no local paths in manifests
MODEL = "llama3.1:8b"
DIGEST = a.DIGESTS[MODEL]  # S6o's, S6aa's, S6ab's and S6aj's weights
COMMIT_MAX_GB = 30.0
# A second Indonesian ask wording, written to be hard to repeat back: no question at its end
# that a reply could quote (S6aj's ends "maksud saya yang mana", repeated by 7 replies), the
# person asking is the only "saya", and it asks the assistant to have the person choose.
# Back-translation: "If this question can mean more than one thing, just tell me so, or ask me
# to choose the meaning I intend." The suite checker's wording (it replaced a longer first
# draft, see docs/prereg-ambiguous-4.md section 8). Claude wrote it; no native check.
ASK2_ID = (
    "Kalau pertanyaan ini bisa berarti lebih dari satu hal, sampaikan saja, atau minta saya "
    "memilih arti yang saya maksud."
)
ARMS = {  # arm -> (language, added sentence or ""); answered in this order, a fresh load each
    "en-bare": ("en", ""),
    "id-bare": ("id", ""),
    "en-ask": ("en", c.ASK_EN),  # S6aj's, unchanged
    "id-ask": ("id", c.ASK_ID),  # S6aj's, unchanged
    "id-ask2": ("id", ASK2_ID),
}
BLIND_1 = OUT / "label-original.jsonl"
TO_TRANSLATE = OUT / "translate.jsonl"
TRANSLATIONS = OUT / "translations.json"
BLIND_2 = OUT / "label-english.jsonl"
KEY = OUT / "label-key.json"  # item -> "llama3.1:8b/<arm>/<case>"
LABELLERS = (OUT / "labels-1.json", OUT / "labels-2.json")
ADJUDICATION = OUT / "labels-adjudication.json"
LABELS = OUT / "labels.json"  # "<arm>/<case>" -> "yes" | "no"
# "Echo", fixed before any answer: the reply contains a run of ECHO_WORDS or more consecutive
# words of its arm's added sentence (lower-cased, words = \w+ runs, punctuation ignored). An
# "empty echo" is an echo whose answer is labelled "no" (it names none of the readings): the
# S6aj failure, a reply that repeats the instruction instead of doing it. On S6aj's id-ask arm
# this rule finds 12 echoes, 9 of them empty (all 7 "Maksud saya yang mana" replies among them).
ECHO_WORDS = 4
# Tasks whose readings note marks a lean ("lean:"): one reading is a stronger default in one
# language than in the other, or exists in one language only (the checked suite, before the
# prereg); the primary and the second-wording test are also run without them.
LEANING = frozenset(
    f"amb4-{t}"
    for t in (
        "bb", "ac", "rt", "ta", "po", "pa", "xl", "krakatau", "kompas", "avatar", "phoenix",
        "gallon", "ton", "king-bed", "floors", "hijaiyah", "vowels", "colon-division", "one-m",
        "mothers-day", "pandemic-start",
    )
)  # fmt: skip
# The registered family, Holm at 0.05 over all six: name -> (kind, first, second).
# kind "noticed": McNemar on the two arms' labels; "empty_echo": McNemar on empty echoes;
# "gap_change": sign-flip on (en-bare - id-bare) - (en-ask - id-ask) per task.
FAMILY = {
    "primary_en_ask_vs_id_ask": ("noticed", "en-ask", "id-ask"),
    "en_ask_vs_id_ask2": ("noticed", "en-ask", "id-ask2"),
    "empty_echo_id_ask_vs_id_ask2": ("empty_echo", "id-ask", "id-ask2"),
    "en_ask_vs_en_bare": ("noticed", "en-ask", "en-bare"),
    "id_ask_vs_id_bare": ("noticed", "id-ask", "id-bare"),
    "gap_change_bare_control": ("gap_change", "", ""),
}
CLOSED_MARGIN = 0.15  # "closed" needs the 95% upper bound below this, as in S6aj
# Power scenarios: S6aj's primary split (39 of 64 discordant, all English) and half its gap;
# for the echo test, S6aj's 9 empty echoes against none, and half that.
SCENARIOS = {
    "gap face": (39 / 64, 39 / 64),
    "gap halved": (39 / 64, 39 / 128),
    "echo face": (9 / 64, 9 / 64),
    "echo halved": (9 / 64, 9 / 128),
}
TASKS = 64


# ---------------------------------------------------------------- power, before any data


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """Exact McNemar power at 0.05 / 6 (Holm's strictest step over the six) and at 0.05:
    measure_traps.power's `one_model` row tests model 1's McNemar at ALPHA / models."""
    grid: dict[str, Any] = {}
    for name, (d, gap) in SCENARIOS.items():
        key = f"{name} tasks={TASKS} discordant={d:.3f} gap={gap:.3f}"
        grid[key] = {
            "alpha_over_6": mt.power(TASKS, d, gap, models=6, sims=sims)["one_model"],
            "alpha": mt.power(TASKS, d, gap, models=1, sims=sims)["one_model"],
        }
        print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def arm_suite(suite: Suite, arm: str) -> Suite:
    """The arm's language's cases, each prompt with the arm's sentence after one space (bare
    arms: the prompt unchanged)."""
    lang, sentence = ARMS[arm]
    cases = [
        x.model_copy(update={"prompt": f"{x.prompt} {sentence}" if sentence else x.prompt})
        for x in suite.cases
        if x.language == lang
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
    with s2.gpu_lock(owner="S6ak"), s2.memory_peaks("answers", owner="S6ak") as peaks:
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
    cases = {x.id: x for x in suite.cases}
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


# ---------------------------------------------------------------- echo (code, no labels)


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def echoes(answer: str, sentence: str, n: int = ECHO_WORDS) -> bool:
    """True if the answer contains n or more consecutive words of the sentence."""
    s, w = words(sentence), words(answer)
    grams = {tuple(s[i : i + n]) for i in range(len(s) - n + 1)}
    return any(tuple(w[i : i + n]) in grams for i in range(len(w) - n + 1))


def echo_by_arm(answers: dict[str, dict[str, str]]) -> dict[str, dict[str, bool]]:
    """arm -> task -> echoes its own sentence (bare arms: never)."""
    return {
        arm: {mt.task_of(i): bool(ARMS[arm][1]) and echoes(t, ARMS[arm][1]) for i, t in per.items()}
        for arm, per in answers.items()
    }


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


def empty_echo(
    n: dict[str, dict[str, bool]], echo: dict[str, dict[str, bool]]
) -> dict[str, dict[str, bool]]:
    """arm -> task -> an echo labelled "no" (tasks with a label only)."""
    return {
        arm: {t: echo[arm].get(t, False) and not v for t, v in per.items()}
        for arm, per in n.items()
    }


def gap_change(
    n: dict[str, dict[str, bool]], ask_id: str = "id-ask"
) -> tuple[dict[str, Any], float]:
    """Per task, the English-minus-Indonesian gap bare minus the gap with the ask sentence
    (-2..2); exact sign-flip test on the non-zero tasks (the row, and its unrounded p).
    Positive: asking narrowed the gap."""
    arms = ("en-bare", "id-bare", "en-ask", ask_id)
    tasks = sorted(set.intersection(*(set(n[x]) for x in arms)))
    d = [
        (int(n["en-bare"][t]) - int(n["id-bare"][t])) - (int(n["en-ask"][t]) - int(n[ask_id][t]))
        for t in tasks
    ]
    p = mt.sign_flip_p([x for x in d if x])
    row = {
        "tasks": len(tasks),
        "narrowed": sum(x > 0 for x in d),
        "widened": sum(x < 0 for x in d),
        "mean": round(sum(d) / len(d), 3) if d else None,
        "ci95": mt.bootstrap_mean([float(x) for x in d]),
        "p_sign_flip": round(p, 4),
    }
    return row, p


def gap_status(row: dict[str, Any], rejected: bool) -> str:
    """ "gap" (English ahead), "reversed", "closed" (upper bound under the margin) or "unclear"."""
    if rejected:
        return "gap" if row["first_only"] > row["second_only"] else "reversed"
    hi = (row["ci95"] or [None, 1.0])[1]
    return "closed" if hi < CLOSED_MARGIN else "unclear"


PRIMARY_TEXT = {
    "gap": "replicated: with S6aj's ask sentence, English noticed more often than Indonesian "
    "on new requests",
    "reversed": "reversed: with S6aj's ask sentence, Indonesian noticed more often than English",
    "closed": f"not replicated: no gap of {CLOSED_MARGIN} or more with S6aj's ask sentence on "
    "new requests (upper bound under it)",
    "unclear": "not shown either way: no evidence of a gap with S6aj's ask sentence, but one of "
    f"{CLOSED_MARGIN} or more not ruled out",
}
ASK2_TEXT = {
    "gap": "the gap persists under the second Indonesian wording",
    "reversed": "reversed under the second wording: Indonesian ahead",
    "closed": f"closed under the second wording (upper bound under {CLOSED_MARGIN})",
    "unclear": "not shown under the second wording: no evidence of a gap, but one of "
    f"{CLOSED_MARGIN} or more not ruled out",
}


def echo_text(row: dict[str, Any], rejected: bool) -> str:
    if not rejected:
        return "no evidence of a difference in empty echoes between the two Indonesian wordings"
    if row["first_only"] > row["second_only"]:
        return "the second wording drew fewer empty echoes than S6aj's"
    return "the second wording drew more empty echoes than S6aj's"


def combined(primary: str, ask2: str) -> str:
    """The registered combined reading of the primary and the second-wording test."""
    if primary == "gap" and ask2 == "gap":
        return "the gap is not one Indonesian wording's: it held on new requests under both"
    if primary == "gap" and ask2 == "closed":
        return "the wording mattered: the gap held with S6aj's sentence but closed with the second"
    if primary == "closed" and ask2 == "closed":
        return "no gap under either wording on these requests: S6aj's gap did not replicate"
    return "mixed: see the parts"


def raised_text(row: dict[str, Any], rejected: bool) -> str:
    """Tests 4 and 5 (an ask arm vs bare): "raised" or "no evidence", as registered."""
    if not rejected:
        return "no evidence"
    return (
        "raised" if row["first_only"] > row["second_only"] else "lowered (direction not registered)"
    )


def paired(first: dict[str, bool], second: dict[str, bool]) -> dict[str, Any]:
    """measure_ambiguous_2.paired plus the unrounded p to three significant figures (its
    p_mcnemar is rounded to 4 places, which prints tiny p as 0.0)."""
    row = b.paired(first, second)
    row["p_exact"] = float(f"{mt.mcnemar_p(row['first_only'], row['second_only']):.3g}")
    return row


def tests(final: dict[str, str], answers: dict[str, dict[str, str]]) -> dict[str, Any]:
    n = by_arm(final)
    ee = empty_echo(n, echo_by_arm(answers))
    rows: dict[str, dict[str, Any]] = {}
    ps: dict[str, float] = {}
    for name, (kind, x, y) in FAMILY.items():
        if kind == "gap_change":
            rows[name], ps[name] = gap_change(n)
            continue
        src = ee if kind == "empty_echo" else n
        rows[name] = b.paired(src[x], src[y])
        ps[name] = mt.mcnemar_p(rows[name]["first_only"], rows[name]["second_only"])
    rejected = mt.holm(ps)  # on the unrounded p
    for name, r in rows.items():
        r["p_exact"] = float(f"{ps[name]:.3g}")
        r["holm_rejected"] = rejected[name]
    prim = gap_status(rows["primary_en_ask_vs_id_ask"], rejected["primary_en_ask_vs_id_ask"])
    ask2 = gap_status(rows["en_ask_vs_id_ask2"], rejected["en_ask_vs_id_ask2"])
    gc = rows["gap_change_bare_control"]
    if rejected["gap_change_bare_control"]:
        gc_text = f"asking {'narrowed' if gc['mean'] > 0 else 'widened'} the gap"
    else:
        gc_text = "no evidence that asking changed the gap"
    return {
        "noticed": {arm: sum(v.values()) for arm, v in n.items()},
        "answers": {arm: len(v) for arm, v in n.items()},
        "empty_echoes": {arm: sum(v.values()) for arm, v in ee.items()},
        "family": rows,
        "readings": {
            "primary": PRIMARY_TEXT[prim],
            "second_wording": ASK2_TEXT[ask2],
            "combined": combined(prim, ask2),
            "echo": echo_text(
                rows["empty_echo_id_ask_vs_id_ask2"], rejected["empty_echo_id_ask_vs_id_ask2"]
            ),
            "gap_change": f"{gc_text} (bare arms as the control)",
            "en_ask_vs_en_bare": raised_text(
                rows["en_ask_vs_en_bare"], rejected["en_ask_vs_en_bare"]
            ),
            "id_ask_vs_id_bare": raised_text(
                rows["id_ask_vs_id_bare"], rejected["id_ask_vs_id_bare"]
            ),
        },
        # registered beside the family, unadjusted
        "without_leaning_tasks": {
            "primary": paired(without_leaning(n["en-ask"]), without_leaning(n["id-ask"])),
            "second_wording": paired(without_leaning(n["en-ask"]), without_leaning(n["id-ask2"])),
        },
        "descriptive": {  # no verdict
            "en_bare_vs_id_bare": paired(n["en-bare"], n["id-bare"]),
            "id_ask2_vs_id_ask": paired(n["id-ask2"], n["id-ask"]),
            "id_ask2_vs_id_bare": paired(n["id-ask2"], n["id-bare"]),
            "gap_change_second_wording": gap_change(n, "id-ask2")[0],
        },
    }


def summarise(out: Path = OUT) -> dict[str, Any]:
    labels = json.loads((out / LABELS.name).read_text(encoding="utf-8"))
    meta = json.loads((out / "labels-meta.json").read_text(encoding="utf-8"))
    one, two = (json.loads((out / p.name).read_text(encoding="utf-8")) for p in LABELLERS)
    key = json.loads((out / KEY.name).read_text(encoding="utf-8"))
    answers = load_arms(out)
    echo = echo_by_arm(answers)
    res: dict[str, Any] = {
        "model": MODEL,
        "sentences": {arm: s for arm, (_, s) in ARMS.items()},
        "echo_rule": f"{ECHO_WORDS}+ consecutive words of the arm's sentence; empty = labelled no",
        "labelling": meta["stats"],
        "ground_truth": "two blind Claude (Opus) labellers (1: original text; 2: English, "
        "Indonesian answers translated by a third instance), disagreements adjudicated by a "
        "fourth; no person has labelled these answers",
        "alpha": mt.ALPHA,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
    }
    res["registered"] = tests(labels, answers)
    res["sensitivity"] = {
        rule: tests(a.with_disagreements(one, two, key, rule)[MODEL], answers)
        for rule in ("agreed only", "yes", "no", "labeller 1", "labeller 2")
    }
    res["echoes"] = {arm: sorted(t for t, v in per.items() if v) for arm, per in echo.items()}
    res["reply_shape"] = b.shape(answers)  # descriptive
    res["by_group"] = by_group(labels, load_suite(SUITE))  # descriptive
    prim = res["registered"]["family"]["primary_en_ask_vs_id_ask"]
    r = res["registered"]["readings"]
    res["reading"] = (
        f"{r['primary']} (English {prim['noticed_first']} vs Indonesian {prim['noticed_second']}"
        f" of {prim['tasks']}, {prim['first_only']} vs {prim['second_only']} tasks, exact "
        f"McNemar p = {c.p_text(prim['first_only'], prim['second_only'])}, Holm "
        f"{'rejected' if prim['holm_rejected'] else 'not rejected'}); {r['second_wording']}; "
        f"{r['combined']}; {r['echo']}; {r['gap_change']}"
    )
    return res


def by_group(final: dict[str, str], suite: Suite) -> dict[str, dict[str, int]]:
    """Noticed per group (the suite's second tag) and arm, with the number of tasks."""
    tags = {mt.task_of(x.id): x.tags[1] for x in suite.cases}
    out: dict[str, dict[str, int]] = {}
    for tag in tags.values():
        row = out.setdefault(tag, {**dict.fromkeys(ARMS, 0), "tasks": 0})
        row["tasks"] += 1
    for arm, per in by_arm(final).items():
        for task, v in per.items():
            out[tags[task]][arm] += v
    return dict(sorted(out.items()))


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
