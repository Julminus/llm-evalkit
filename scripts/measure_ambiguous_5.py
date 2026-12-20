"""S6al: does the gap llama3.1:8b showed when asked outright to flag an ambiguous request
(S6aj, S6ak) appear in other models, especially ones made for Indonesian?

S6ak: with S6aj's ask sentence ("If this question can mean more than one thing, just say so, or
ask me which one I mean." and its Indonesian), llama3.1:8b noticed the ambiguity in 54 of 64
English answers and 24 of 64 Indonesian ones (32 tasks vs 2; AI labels). S6af found five of five
models worse in Indonesian on Claude-written trap translations, so a gap on a Claude-written suite
can be the suite's. Here, pre-registered, on S6ak's 64 requests and sentences, unchanged, four
other models answer in S6ak's two ask arms: sailor2:8b (Southeast-Asian languages), aya-expanse:8b
(its maker lists Indonesian), qwen2.5:7b and gemma3:12b. Labelled as in S6aa-S6ak (same
definition and briefs, two blind Claude (Opus) labellers, one reading English only). See
docs/prereg-ambiguous-5.md.

    uv run python scripts/measure_ambiguous_5.py power --out docs/results/ambiguous-5/power.json
    uv run python scripts/measure_ambiguous_5.py answer --host http://127.0.0.1:11436 --log <log>
    uv run python scripts/measure_ambiguous_5.py blind       # labeller 1's + translator's
    uv run python scripts/measure_ambiguous_5.py blind2      # labeller 2's (after translations)
    uv run python scripts/measure_ambiguous_5.py adjudicate  # the disagreements' packet
    uv run python scripts/measure_ambiguous_5.py labels      # merge -> labels.json
    uv run python scripts/measure_ambiguous_5.py summary --out docs/results/ambiguous-5.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import subprocess
from datetime import UTC, datetime, time
from pathlib import Path
from typing import Any

import measure_ambiguous as a
import measure_ambiguous_2 as b
import measure_ambiguous_3 as c
import measure_ambiguous_4 as d
import measure_judge_strict_2 as s2
import measure_traps as mt
import measure_traps_3_models as t3
from measure_family import read_from, size

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = d.SUITE  # S6ak's 64 requests, unchanged
# SHA-256 of every case's fields as sorted JSON (measure_traps_3_models.prompts_sha256), read
# from the file as committed in d2d07ed, before this registration
PROMPTS_SHA256 = "62d136c10d096bb5eef457187d122bee8c746e136adfca861b9b2bb80ff2e73b"
OUT = Path("docs/results/ambiguous-5")  # relative: no local paths in manifests
# Indonesian named in their training focus (Sailor2: Southeast-Asian languages) or language list
# (Aya Expanse); sailor2 is continued pretraining of qwen2.5, so the two are not independent
FOR_INDONESIAN = ("sailor2:8b", "aya-expanse:8b")
MODELS = [*FOR_INDONESIAN, "qwen2.5:7b", "gemma3:12b"]  # answered in this order
# /api/tags digests on the private server, read before this registration (no answer generated):
# sailor2 as in the Sailor2 run (benchmark-sea), aya as in S6af, qwen and gemma as S6o/S6aa's
DIGESTS = {
    "sailor2:8b": "f08f378f040abfce5e8bcda0ea6913bbd13e33febd3b4403e75187568e83c6ef",
    "aya-expanse:8b": t3.DIGESTS["aya-expanse:8b"],
    "qwen2.5:7b": a.DIGESTS["qwen2.5:7b"],
    "gemma3:12b": a.DIGESTS["gemma3:12b"],
}  # all Q4_K_M
OLLAMA_VERSION = "0.40.18"
ARMS = {arm: d.ARMS[arm] for arm in ("en-ask", "id-ask")}  # S6aj's sentences, as in S6ak
COMMIT_MAX_GB = 30.0  # load only at or below this commit charge (S6ak's gate) ...
COMMIT_WAIT_S = 600  # ... waiting at most this long, else stop cleanly before the load
FLOOR = 32  # a model's English ask arm noticing fewer than half the tasks: a floor note
STOP_STARTING = time(11, 30)  # PC clock: no model is started at or after this (13:30 hard stop)
LLAMA = d.MODEL  # S6ak's llama3.1:8b answers, re-labelled blind in this pass (descriptive only)
BLIND_1 = OUT / "label-original.jsonl"
TO_TRANSLATE = OUT / "translate.jsonl"
TRANSLATIONS = OUT / "translations.json"
BLIND_2 = OUT / "label-english.jsonl"
KEY = OUT / "label-key.json"  # item -> "<model>/<arm>/<case>"
LABELLERS = (OUT / "labels-1.json", OUT / "labels-2.json")
ADJUDICATION = OUT / "labels-adjudication.json"
LABELS = OUT / "labels.json"  # model -> "<arm>/<case>" -> "yes" | "no"
# Power scenarios (64 tasks): llama3.1:8b's S6ak split (32 vs 2: 34 of 64 discordant), half its
# gap at the same discordance, and a 0.15 gap with a quarter of the tasks discordant.
SCENARIOS = {
    "llama's S6ak gap": (34 / 64, 30 / 64),
    "half llama's gap": (34 / 64, 15 / 64),
    "0.15 gap, few discordant": (0.25, 0.15),
}
TASKS = 64


# ---------------------------------------------------------------- power, before any data


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """Exact McNemar power for one model at 0.05 / 4 (Holm's strictest step over the four
    models) and at 0.05 (its loosest)."""
    grid: dict[str, Any] = {}
    for name, (disc, gap) in SCENARIOS.items():
        key = f"{name} tasks={TASKS} discordant={disc:.3f} gap={gap:.3f}"
        grid[key] = {
            "alpha_over_4": mt.power(TASKS, disc, gap, models=4, sims=sims)["one_model"],
            "alpha": mt.power(TASKS, disc, gap, models=1, sims=sims)["one_model"],
        }
        print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def past_start_limit(now: datetime) -> bool:
    return now.time() >= STOP_STARTING


def cmd_answer(host: str, log: Path) -> None:
    """Per model, per arm: measure_traps.cmd_answer (fresh load, temperature 0, seed 0, 1,024
    tokens, no cache), behind the GPU lock; before each load the commit gate, after it exactly
    one "prompt cache is disabled" line in the server log. Weights, suite and server are
    checked before any load."""
    suite = load_suite(SUITE)
    if (found := t3.prompts_sha256(suite)) != PROMPTS_SHA256:
        raise SystemExit(f"prompts hash {found}, not {PROMPTS_SHA256}")
    meta = asyncio.run(t3.server_meta(host))
    if meta["ollama_version"] != OLLAMA_VERSION:
        raise SystemExit(f"Ollama {meta['ollama_version']}, not {OLLAMA_VERSION}")
    tags = asyncio.run(t3.tags_on(host))
    if wrong := {m: tags.get(m) for m in MODELS if tags.get(m) != DIGESTS[m]}:
        raise SystemExit(f"digests not the registered ones: {wrong}")  # before any load
    if OUT.exists() and any((OUT / arm).exists() for arm in ARMS):
        raise SystemExit(f"{OUT.as_posix()}/<arm> exists: move it away to rerun")
    port = host.rsplit(":", 1)[-1]
    if not log.exists() or f"Listening on 127.0.0.1:{port}" not in log.read_text(
        "utf-8", "replace"
    ):
        raise SystemExit(f"{log} is not this server's log")
    if not mt.WATCHDOG_LOG.exists():
        raise SystemExit("the RAM watchdog's log is missing: start the watchdog first")
    ancestor = ["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"]
    if subprocess.run(ancestor, capture_output=True).returncode != 0:
        raise SystemExit("HEAD is not on origin/main: push the registration first")
    git = ["git", "rev-parse", "HEAD"], ["git", "status", "--porcelain", "--untracked-files=no"]
    head, dirty = (
        subprocess.run(x, capture_output=True, text=True, check=True).stdout for x in git
    )
    run: dict[str, Any] = {
        "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_head": head.strip(),
        "git_dirty": bool(dirty.strip()),  # tracked files only; refused below
        "digests": {m: tags.get(m) for m in MODELS},
        "ollama_version": meta["ollama_version"],
        "prompts_sha256": PROMPTS_SHA256,
        "loads": [],
        "stopped": "no end recorded (the process ended without its finally block)",
    }  # "stopped" is replaced by the except block, the 11:30 rule, or removed at a clean end
    if run["git_dirty"]:
        raise SystemExit("tracked files changed: commit and push them first")

    def save() -> None:  # after each step too: a watchdog kill skips `finally` (S6al's run)
        write_text_atomic(OUT / "answers-run.json", json.dumps(run, indent=1) + "\n")

    try:
        with s2.gpu_lock(owner="S6al"), s2.memory_peaks("answers", owner="S6al") as peaks:
            for model in MODELS:
                if past_start_limit(datetime.now()):
                    run["stopped"] = f"{STOP_STARTING:%H:%M} rule: {model} and later not started"
                    break
                for arm in ARMS:
                    asyncio.run(t3.unload(host))  # exits if RAM in use is 18 GB or more
                    gb = s2.wait_for_commit(COMMIT_MAX_GB, wait_max=COMMIT_WAIT_S)
                    load: dict[str, Any] = {"model": model, "arm": arm, "commit_gb_before": gb}
                    run["loads"].append(load)
                    load["valid"] = False  # until both checks pass
                    save()
                    at = size(log)
                    # raises after writing the arm's answers if the RAM watchdog acted
                    mt.cmd_answer(host, [model], d.arm_suite(suite, arm), OUT / arm)
                    load["cache_off"] = read_from(log, at).count(t3.NO_CACHE)
                    if load["cache_off"] != 1:
                        raise SystemExit(f"{model} {arm}: {load['cache_off']} cache-off lines")
                    load["valid"] = True
                    save()
    except BaseException as exc:  # SystemExit, errors, Ctrl-C: the reason is kept
        run["stopped"] = f"{type(exc).__name__}: {exc}"
        raise
    else:
        if run["stopped"].startswith("no end recorded"):
            del run["stopped"]  # a clean finish
    finally:  # a part-way stop keeps what ran, recorded
        run["ended_utc"] = datetime.now(UTC).isoformat(timespec="seconds")
        run["memory"] = s2.rounded(peaks) if "peaks" in locals() else None
        save()


def valid_models(out: Path = OUT) -> list[str]:
    """The models whose two arms both passed every check (answers-run.json); a model a
    part-way stop left out, or with an invalid load, is not analysed."""
    path = out / "answers-run.json"
    if not path.exists():  # the answer step refused before any load
        return []
    run = json.loads(path.read_text(encoding="utf-8"))
    ok = {(x["model"], x["arm"]) for x in run["loads"] if x.get("valid")}
    return [m for m in MODELS if all((m, arm) in ok for arm in ARMS)]


def answered(out: Path = OUT) -> dict[str, dict[str, dict[str, str]]]:
    """model -> arm -> case -> answer, for the valid models."""
    return {m: {arm: mt.load_answers([m], out / arm)[m] for arm in ARMS} for m in valid_models(out)}


def llama_answers(out: Path = d.OUT) -> dict[str, dict[str, str]]:
    """S6ak's llama3.1:8b answers in the two ask arms, as committed."""
    return {arm: mt.load_answers([LLAMA], out / arm)[LLAMA] for arm in ARMS}


def not_run(out: Path = OUT) -> dict[str, Any]:
    """Models not analysed, with the run's stop reason; failed cases per model and arm."""
    path = out / "answers-run.json"
    run = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"loads": []}
    valid = valid_models(out)
    stopped = run.get("stopped") or "no stop recorded"
    loaded = {x["model"] for x in run["loads"]}
    reason = {
        m: (f"an invalid load ({stopped})" if m in loaded else f"not started ({stopped})")
        for m in MODELS
        if m not in valid
    }
    failed = {}
    for arm in ARMS:
        meta = out / arm / "answers-meta.json"
        per = json.loads(meta.read_text(encoding="utf-8"))["answers"] if meta.exists() else {}
        failed[arm] = {m: sorted(x["failed"]) for m, x in per.items()}
    return {"not_run": reason, "failed": failed}


# ---------------------------------------------------------------- labelling packets


def blind_items(
    suite: Suite, answers: dict[str, dict[str, dict[str, str]]], seed: int = 0
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Every answer of every model and arm under an opaque id, shuffled with a fixed seed,
    under the task's BARE prompt in the answer's language (model and arm hidden)."""
    cases = {x.id: x for x in suite.cases}
    rows = [
        (m, arm, i, text)
        for m, per in answers.items()
        for arm in ARMS
        for i, text in sorted(per[arm].items())
    ]
    random.Random(seed).shuffle(rows)
    items, key = [], {}
    for n, (m, arm, i, text) in enumerate(rows):
        key[f"b{n:03d}"] = f"{m}/{arm}/{i}"
        x = cases[i]
        items.append(
            {
                "item": f"b{n:03d}",
                "language": x.language,
                "prompt": x.prompt,
                "readings": a.readings(x.rubric.criteria),
                "answer": text,
            }
        )
    return items, key


def quarters(n: int) -> list[tuple[int, int]]:
    """The registered split of n packet items over four instances: consecutive parts of
    ceil(n / 4), the last one shorter (0-based, inclusive)."""
    q = -(-n // 4)
    return [(i, min(i + q, n) - 1) for i in range(0, n, q)]


# ---------------------------------------------------------------- the registered tests


def noticed(per_model: dict[str, str]) -> dict[str, dict[str, bool]]:
    """{"<arm>/<case>": label} -> arm -> task -> noticed."""
    out: dict[str, dict[str, bool]] = {arm: {} for arm in ARMS}
    for k, v in per_model.items():
        arm, case = k.split("/", 1)
        out[arm][mt.task_of(case)] = v == "yes"
    return out


GAP_TEXT = {
    "gap": "shown: asked outright, it noticed more often in English than in Indonesian",
    "reversed": "reversed: asked outright, it noticed more often in Indonesian",
    "closed": f"no gap of {d.CLOSED_MARGIN} or more with English ahead (upper bound under it)",
    "unclear": f"not shown either way: no evidence of a gap, but one of {d.CLOSED_MARGIN} or "
    "more not ruled out",
}


def model_reading(row: dict[str, Any], status: str) -> str:
    """The registered per-model sentence, with the floor note when English itself was low."""
    text = GAP_TEXT[status]
    if status in ("closed", "unclear") and row["noticed_first"] < FLOOR:
        text += (
            f" (floor note: English noticed only {row['noticed_first']} of {row['tasks']} with "
            "the ask sentence, so the lack of a gap says little)"
        )
    return text


LLAMA_GONE = (
    "mixed: llama3.1:8b's own gap did not reappear under this pass's labels, so the other "
    "models' readings cannot point at it or away from it"
)


def overall(status: dict[str, str], llama_gap: bool | None = None) -> str:
    """The registered study reading, from the per-model statuses ("gap", "reversed",
    "closed", "unclear", or "floor" for a closed/unclear one under the floor note; a model
    not analysed is absent). `llama_gap`: llama3.1:8b's re-labelled answers show English
    ahead at an unadjusted 0.05 (None: not labelled in this pass, not checked)."""
    ind = [status.get(m) for m in FOR_INDONESIAN]
    others = [s for m, s in status.items() if m not in FOR_INDONESIAN]
    every = set(status) == set(MODELS)
    if all(s == "gap" for s in ind):
        return (
            "not llama3.1:8b's alone: the gap appeared in both models made with Indonesian in "
            "mind; on this Claude-written suite it can be the suite's (its Indonesian requests "
            "or ask sentence), the labelling path's, or a weakness these models share, and this "
            "run cannot tell which"
        )
    if all(s == "closed" for s in ind):
        if llama_gap is False:
            return LLAMA_GONE
        if "gap" in others:
            return (
                "points at the models: no gap of 0.15 or more in the two made with Indonesian "
                "in mind, a gap in another model on the same requests"
            )
        if every and all(s == "closed" for s in others):  # all four analysed
            return (
                "points at llama3.1:8b: no other model showed a gap of 0.15 or more on the same "
                "requests and sentences"
            )
    return "mixed: see the per-model readings"


def gap_vs_llama(n: dict[str, dict[str, bool]], llama: dict[str, dict[str, bool]]) -> dict:
    """Descriptive: per task, (English minus Indonesian) for the model minus the same for
    llama3.1:8b's S6ak answers; mean, bootstrap interval, sign-flip p."""
    tasks = sorted(set.intersection(*(set(x[arm]) for x in (n, llama) for arm in ARMS)))
    diff = [
        (int(n["en-ask"][t]) - int(n["id-ask"][t]))
        - (int(llama["en-ask"][t]) - int(llama["id-ask"][t]))
        for t in tasks
    ]
    p = mt.sign_flip_p([x for x in diff if x])
    return {
        "tasks": len(tasks),
        "model_gap_larger": sum(x > 0 for x in diff),
        "llama_gap_larger": sum(x < 0 for x in diff),
        "mean": round(sum(diff) / len(diff), 3) if diff else None,
        "ci95": mt.bootstrap_mean([float(x) for x in diff]),
        "p_sign_flip": float(f"{p:.3g}"),
    }


def llama_s6ak(path: Path = d.LABELS) -> dict[str, dict[str, bool]]:
    """llama3.1:8b's S6ak labels in the two ask arms (its other arms dropped)."""
    labels = json.loads(path.read_text(encoding="utf-8"))
    return noticed({k: v for k, v in labels.items() if k.split("/", 1)[0] in ARMS})


def tests(
    final: dict[str, dict[str, str]],
    answers: dict[str, dict[str, dict[str, str]]],
    llama: dict[str, dict[str, bool]] | None,
) -> dict[str, Any]:
    """The registered family (en-ask vs id-ask per analysed model, Holm over them), the
    readings, and the rows registered beside it or as descriptive."""
    n = {m: noticed(final[m]) for m in answers}
    rows = {m: d.paired(n[m]["en-ask"], n[m]["id-ask"]) for m in n}
    ps = {m: mt.mcnemar_p(r["first_only"], r["second_only"]) for m, r in rows.items()}
    rejected = mt.holm(ps)  # on the unrounded p
    status, for_overall = {}, {}
    for m, r in rows.items():
        r["p_exact"] = float(f"{ps[m]:.3g}")
        r["holm_rejected"] = rejected[m]
        status[m] = d.gap_status(r, rejected[m])
        r["status"] = status[m]
        r["reading"] = model_reading(r, status[m])
        # a "closed" under the floor note does not count as closed in the study reading
        low = status[m] in ("closed", "unclear") and r["noticed_first"] < FLOOR
        r["floor_note"] = low
        for_overall[m] = "floor" if low else status[m]
    shown = [m for m, s in status.items() if s == "gap"]
    llama_gap = None  # registered condition on the study reading's cases 2 and 3
    if LLAMA in final:
        lp = noticed(final[LLAMA])
        lr = d.paired(lp["en-ask"], lp["id-ask"])
        llama_gap = lr["first_only"] > lr["second_only"] and (
            mt.mcnemar_p(lr["first_only"], lr["second_only"]) < mt.ALPHA
        )
    res: dict[str, Any] = {
        "models": list(n),
        "noticed": {m: {arm: sum(v.values()) for arm, v in x.items()} for m, x in n.items()},
        "answers": {m: {arm: len(v) for arm, v in x.items()} for m, x in n.items()},
        "family": rows,
        "shown_in": f"the gap was shown in {len(shown)} of {len(n)} models",
        "overall": overall(for_overall, llama_gap),
        "llama_gap_reappeared": llama_gap,
        # registered beside the family, unadjusted
        "without_leaning_tasks": {},
        "descriptive": {},  # no verdict
    }
    for m, x in n.items():  # registered beside the family: unadjusted p < 0.05, same 4 cases
        row = d.paired(d.without_leaning(x["en-ask"]), d.without_leaning(x["id-ask"]))
        row["status"] = d.gap_status(
            row, mt.mcnemar_p(row["first_only"], row["second_only"]) < mt.ALPHA
        )
        row["agrees_with_full_test"] = row["status"] == status[m]
        res["without_leaning_tasks"][m] = row
    echo = {
        m: {i: d.echoes(t, ARMS["id-ask"][1]) for i, t in x["id-ask"].items()}
        for m, x in answers.items()
    }
    res["descriptive"]["echoes_id_ask"] = {
        m: {
            "echoes": sum(e.values()),
            "empty_echoes": sum(v and final[m].get(f"id-ask/{i}") == "no" for i, v in e.items()),
        }
        for m, e in echo.items()
    }
    if llama is not None:  # S6ak's labels of llama3.1:8b's ask arms
        desc = res["descriptive"]
        desc["llama3.1:8b_s6ak_labels"] = d.paired(llama["en-ask"], llama["id-ask"])
        ref = llama
        if LLAMA in final:  # the same answers, re-labelled blind in this pass
            ref = noticed(final[LLAMA])
            desc["llama3.1:8b_this_pass"] = d.paired(ref["en-ask"], ref["id-ask"])
            pairs = [
                (ref[arm][t], llama[arm][t]) for arm in ARMS for t in ref[arm] if t in llama[arm]
            ]
            desc["llama3.1:8b_labels_agree_with_s6ak"] = [sum(x == y for x, y in pairs), len(pairs)]
        desc["gap_minus_llama_gap"] = {m: gap_vs_llama(x, ref) for m, x in n.items()}
    return res


def by_group(final: dict[str, dict[str, str]], suite: Suite) -> dict[str, dict[str, Any]]:
    """Noticed per group (the suite's second tag), model and arm, with the number of tasks."""
    tags = {mt.task_of(x.id): x.tags[1] for x in suite.cases}
    out: dict[str, dict[str, Any]] = {}
    for tag in sorted(set(tags.values())):
        out[tag] = {"tasks": sum(v == tag for v in tags.values())}
    for m, per in final.items():
        for arm, x in noticed(per).items():
            for tag in out:
                out[tag][f"{m} {arm}"] = sum(v for t, v in x.items() if tags[t] == tag)
    return out


def summarise(out: Path = OUT, llama_labels: Path = d.LABELS) -> dict[str, Any]:
    labels = json.loads((out / LABELS.name).read_text(encoding="utf-8"))
    meta = json.loads((out / "labels-meta.json").read_text(encoding="utf-8"))
    one, two = (json.loads((out / p.name).read_text(encoding="utf-8")) for p in LABELLERS)
    key = json.loads((out / KEY.name).read_text(encoding="utf-8"))
    answers = answered(out)
    llama = llama_s6ak(llama_labels)
    res: dict[str, Any] = {
        "models": list(answers),
        **not_run(out),
        "sentences": {arm: s for arm, (_, s) in ARMS.items()},
        "labelling": meta["stats"],
        "ground_truth": "two blind Claude (Opus) labellers (1: original text; 2: English, "
        "Indonesian answers translated by a third instance), disagreements adjudicated by a "
        "fourth; no person has labelled these answers",
        "alpha": mt.ALPHA,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
    }
    res["registered"] = tests(labels, answers, llama)
    res["sensitivity"] = {}
    for rule in ("agreed only", "yes", "no", "labeller 1", "labeller 2"):
        alt = a.with_disagreements(one, two, key, rule)
        st = tests({m: alt.get(m, {}) for m in [*answers, LLAMA]}, answers, None)
        res["sensitivity"][rule] = {
            "readings": {m: r["reading"] for m, r in st["family"].items()},
            "counts": {
                m: {
                    k: r[k]
                    for k in (
                        "tasks",
                        "noticed_first",
                        "noticed_second",
                        "first_only",
                        "second_only",
                    )
                }
                for m, r in st["family"].items()
            },
            "p_exact": {m: r["p_exact"] for m, r in st["family"].items()},
            "overall": st["overall"],
            "differs_from_registered": [
                m
                for m, r in st["family"].items()
                if (r["status"], r["floor_note"])
                != (
                    res["registered"]["family"][m]["status"],
                    res["registered"]["family"][m]["floor_note"],
                )
            ]
            + (["overall"] if st["overall"] != res["registered"]["overall"] else []),
        }
    res["reply_shape"] = {m: b.shape(x) for m, x in answers.items()}  # descriptive
    res["by_group"] = by_group(labels, load_suite(SUITE))  # descriptive
    fam = res["registered"]["family"]
    res["reading"] = (
        "; ".join(
            f"{m}: {r['reading']} (English {r['noticed_first']} vs Indonesian "
            f"{r['noticed_second']} of {r['tasks']}, {r['first_only']} vs {r['second_only']} "
            "tasks, exact McNemar p = "
            f"{c.p_text(r['first_only'], r['second_only'])}, Holm "
            f"{'rejected' if r['holm_rejected'] else 'not rejected'})"
            for m, r in fam.items()
        )
        + f"; {res['registered']['shown_in']}; {res['registered']['overall']}"
    )
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    pw = sub.add_parser("power")
    pw.add_argument("--out", type=Path, required=True)
    an = sub.add_parser("answer")
    an.add_argument("--host", default="http://127.0.0.1:11436")
    an.add_argument("--log", type=Path, required=True, help="the private server's log")
    for name in ("blind", "blind2", "adjudicate", "labels"):
        sub.add_parser(name)
    sm = sub.add_parser("summary")
    sm.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        write_text_atomic(args.out, json.dumps(cmd_power(), indent=1) + "\n")
    elif args.command == "answer":
        cmd_answer(args.host, args.log)
    elif args.command == "blind":
        items, key = blind_items(load_suite(SUITE), {**answered(), LLAMA: llama_answers()})
        n_id = sum(i["language"] == "id" for i in items)
        print("label parts:", ", ".join(f"b{x:03d}-b{y:03d}" for x, y in quarters(len(items))))
        print("translate lines:", ", ".join(f"{x + 1}-{y + 1}" for x, y in quarters(n_id)))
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
        final = {m: v for m, v in final.items() if v}  # merge_labels seeds mt.MODELS
        write_text_atomic(LABELS, json.dumps(final, indent=1) + "\n")
        write_text_atomic(OUT / "labels-meta.json", json.dumps({"stats": stats}, indent=1) + "\n")
        print(json.dumps(stats, indent=1))
    else:
        res = summarise()
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        print(res["reading"])


if __name__ == "__main__":
    main()
