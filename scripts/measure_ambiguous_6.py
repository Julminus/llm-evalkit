"""S6an: gemma3:12b on S6al's requests and arms, the model S6al's RAM watchdog stopped.

S6al (docs/prereg-ambiguous-5.md) put S6ak's 64 ambiguous requests and S6aj's two ask sentences
to four models; the owner's RAM watchdog killed gemma3:12b's Indonesian arm (20 Dec, 09:38), so
gemma3:12b was dropped and the family was the other three. Here, pre-registered, gemma3:12b runs
alone on the same requests, arms and settings, its answers are labelled as in S6al (same
definition and briefs, two blind Claude (Opus) labellers, one reading English only; llama3.1:8b's
S6ak answers mixed into the packets again), and its test completes S6al's registered family:
Holm over the four models, S6al's three p as committed. The analysis is S6al's code
(measure_ambiguous_5, last changed in 816c9b7), imported, not copied. Run from the repo root
(every path is relative, as in S6al). See docs/prereg-ambiguous-6.md.

    uv run python scripts/measure_ambiguous_6.py power --out docs/results/ambiguous-6/power.json
    uv run python scripts/measure_ambiguous_6.py answer --host http://127.0.0.1:11436 --log <log>
    uv run python scripts/measure_ambiguous_6.py blind       # labeller 1's + translator's
    uv run python scripts/measure_ambiguous_6.py blind2      # labeller 2's (after translations)
    uv run python scripts/measure_ambiguous_6.py adjudicate  # the disagreements' packet
    uv run python scripts/measure_ambiguous_6.py labels      # merge -> labels.json
    uv run python scripts/measure_ambiguous_6.py summary --out docs/results/ambiguous-6.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
from datetime import UTC, datetime, time
from pathlib import Path
from typing import Any

import measure_ambiguous as a
import measure_ambiguous_2 as b
import measure_ambiguous_3 as c
import measure_ambiguous_4 as d
import measure_ambiguous_5 as e
import measure_judge_strict_2 as s2
import measure_traps as mt
import measure_traps_3_models as t3
from measure_family import read_from, size

from evalkit.files import write_text_atomic
from evalkit.schema import load_suite

MODEL = "gemma3:12b"
DIGEST = e.DIGESTS[MODEL]  # S6o's, S6aa's and S6al's weights
SUITE, ARMS, LLAMA = e.SUITE, e.ARMS, e.LLAMA  # S6ak's 64 requests, S6aj's sentences
S6AL = e.OUT  # S6al's committed labels for the other three models
S6AL_MODELS = [m for m in e.MODELS if m != MODEL]
OUT = Path("docs/results/ambiguous-6")  # relative: no local paths in manifests
COMMIT_MAX_GB = 24.0  # S6al's gemma3:12b load added at least 7.5 GB (about 10 by the log)
COMMIT_WAIT_S = 1800  # wait at most 30 minutes for it, else stop cleanly before the load
STOP_STARTING = time(9, 0)  # PC clock: no arm is started at or after this (GPU free by 09:30)
BLIND_1 = OUT / "label-original.jsonl"
TO_TRANSLATE = OUT / "translate.jsonl"
TRANSLATIONS = OUT / "translations.json"
BLIND_2 = OUT / "label-english.jsonl"
KEY = OUT / "label-key.json"  # item -> "<model>/<arm>/<case>"
LABELLERS = (OUT / "labels-1.json", OUT / "labels-2.json")
ADJUDICATION = OUT / "labels-adjudication.json"
LABELS = OUT / "labels.json"  # model -> "<arm>/<case>" -> "yes" | "no"
ONLY = ("first_only", "second_only")


# ---------------------------------------------------------------- power, before any data


def cmd_power(sims: int = 2000) -> dict[str, Any]:
    """S6al's scenarios for one model at 0.05 / 4 and 0.05 / 3: with S6al's three p as
    committed (0.0042, 0.58, 1.0), Holm over four rejects gemma3:12b exactly when its p is
    under 0.05 / 3 (if it is under sailor2:8b's 0.0042 it is also under 0.05 / 4)."""
    grid: dict[str, Any] = {}
    for name, (disc, gap) in e.SCENARIOS.items():
        key = f"{name} tasks={e.TASKS} discordant={disc:.3f} gap={gap:.3f}"
        grid[key] = {
            f"alpha_over_{k}": mt.power(e.TASKS, disc, gap, models=k, sims=sims)["one_model"]
            for k in (4, 3)
        }
        print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def past_start_limit(now: datetime) -> bool:
    return now.time() >= STOP_STARTING


def cmd_answer(host: str, log: Path) -> None:
    """S6al's answer step for gemma3:12b alone: per arm measure_traps.cmd_answer (fresh load,
    temperature 0, seed 0, 1,024 tokens, no cache) behind the GPU lock; before each load the
    commit gate (24 GB), after it exactly one "prompt cache is disabled" line in the server
    log; the run record written after every step."""
    suite = load_suite(SUITE)
    if (found := t3.prompts_sha256(suite)) != e.PROMPTS_SHA256:
        raise SystemExit(f"prompts hash {found}, not {e.PROMPTS_SHA256}")
    meta = asyncio.run(t3.server_meta(host))
    if meta["ollama_version"] != e.OLLAMA_VERSION:
        raise SystemExit(f"Ollama {meta['ollama_version']}, not {e.OLLAMA_VERSION}")
    tags = asyncio.run(t3.tags_on(host))
    if tags.get(MODEL) != DIGEST:
        raise SystemExit(f"{MODEL} digest {tags.get(MODEL)}, not {DIGEST}")  # before any load
    if any((OUT / x).exists() for x in [*ARMS, "answers-run.json"]):
        raise SystemExit(f"{OUT.as_posix()} holds an earlier attempt: move it to attempt-1/")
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
    if dirty.strip():
        raise SystemExit("tracked files changed: commit and push them first")
    run: dict[str, Any] = {
        "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_head": head.strip(),
        "digests": {MODEL: tags.get(MODEL)},
        "ollama_version": meta["ollama_version"],
        "prompts_sha256": e.PROMPTS_SHA256,
        "loads": [],
        "stopped": "no end recorded (the process ended without its finally block)",
    }  # "stopped" is replaced by the except block, the start rule, or removed at a clean end

    def save() -> None:  # after each step: a watchdog kill skips `finally` (S6al's run)
        write_text_atomic(OUT / "answers-run.json", json.dumps(run, indent=1) + "\n")

    try:
        with s2.gpu_lock(owner="S6an"), s2.memory_peaks("answers", owner="S6an") as peaks:
            for arm in ARMS:
                if past_start_limit(datetime.now()):
                    run["stopped"] = f"{STOP_STARTING:%H:%M} rule: {arm} not started"
                    break
                asyncio.run(t3.unload(host))  # exits if RAM in use is 18 GB or more
                gb = s2.wait_for_commit(COMMIT_MAX_GB, wait_max=COMMIT_WAIT_S)
                if past_start_limit(datetime.now()):  # the wait can last 30 minutes
                    run["stopped"] = (
                        f"{STOP_STARTING:%H:%M} rule: {arm} not started (after the commit wait)"
                    )
                    break
                load: dict[str, Any] = {"model": MODEL, "arm": arm, "commit_gb_before": gb}
                run["loads"].append(load)
                load["valid"] = False  # until both checks pass
                save()
                at = size(log)
                # raises after writing the arm's answers if the RAM watchdog acted
                mt.cmd_answer(host, [MODEL], d.arm_suite(suite, arm), OUT / arm)
                load["cache_off"] = read_from(log, at).count(t3.NO_CACHE)
                if load["cache_off"] != 1:
                    raise SystemExit(f"{MODEL} {arm}: {load['cache_off']} cache-off lines")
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


# ---------------------------------------------------------------- labelling packets


def halves(n: int) -> list[tuple[int, int]]:
    """Two instances per role, each on a consecutive half (0-based, inclusive): S6ak's split,
    and for 256 items S6al's load per instance (128)."""
    h = -(-n // 2)
    return [(0, h - 1), (h, n - 1)] if n > 1 else [(0, n - 1)]


def packet_answers(out: Path = OUT) -> dict[str, dict[str, dict[str, str]]]:
    """gemma3:12b's answers if both arms are valid, plus llama3.1:8b's S6ak ask answers."""
    return {**e.answered(out), LLAMA: e.llama_answers()}


# ---------------------------------------------------------------- the registered tests


def arms_row(per_model: dict[str, str]) -> dict[str, Any]:
    n = e.noticed(per_model)
    return d.paired(n["en-ask"], n["id-ask"])


def llama_gap(final: dict[str, dict[str, str]]) -> bool:
    """llama3.1:8b's ask arms show English ahead at an unadjusted exact McNemar p < 0.05."""
    r = arms_row(final[LLAMA])
    return r["first_only"] > r["second_only"] and (
        mt.mcnemar_p(r["first_only"], r["second_only"]) < mt.ALPHA
    )


def four_models(rows: dict[str, dict[str, Any]], llama: bool) -> dict[str, Any]:
    """S6al's registered family completed: Holm over the four models on the unrounded p,
    S6al's per-model reading rules and floor note, the count and the study reading."""
    ps = {m: mt.mcnemar_p(r["first_only"], r["second_only"]) for m, r in rows.items()}
    rejected = mt.holm(ps)
    fam, for_overall = {}, {}
    for m, row in rows.items():
        r = dict(row, p_exact=float(f"{ps[m]:.3g}"), holm_rejected=rejected[m])
        r["status"] = d.gap_status(r, rejected[m])
        r["reading"] = e.model_reading(r, r["status"])
        r["floor_note"] = r["status"] in ("closed", "unclear") and r["noticed_first"] < e.FLOOR
        for_overall[m] = "floor" if r["floor_note"] else r["status"]
        fam[m] = r
    shown = sum(r["status"] == "gap" for r in fam.values())
    return {
        "family": fam,
        "shown_in": f"the gap was shown in {shown} of {len(fam)} models",
        "overall": e.overall(for_overall, llama),
        "llama_gap_reappeared": llama,
    }


def registered(
    final: dict[str, dict[str, str]], s6al_final: dict[str, dict[str, str]]
) -> dict[str, Any]:
    """gemma3:12b's test (this pass's labels) in the four-model family with S6al's three
    (S6al's labels); llama3.1:8b's condition must hold in both passes."""
    rows = {m: arms_row(s6al_final[m]) for m in S6AL_MODELS} | {MODEL: arms_row(final[MODEL])}
    return four_models(rows, llama_gap(final) and llama_gap(s6al_final))


def variant(folder: Path, rule: str) -> dict[str, dict[str, str]]:
    """A sensitivity variant of a pass's labels (S6al's or this one's: same file names)."""
    one, two = (json.loads((folder / p.name).read_text(encoding="utf-8")) for p in LABELLERS)
    key = json.loads((folder / KEY.name).read_text(encoding="utf-8"))
    return a.with_disagreements(one, two, key, rule)


def rerun_identical(out: Path = OUT, s6al: Path = S6AL) -> list[int]:
    """Descriptive: gemma3:12b's en-ask answers here byte-identical to S6al's kept ones."""
    new, old = (mt.load_answers([MODEL], x / "en-ask")[MODEL] for x in (out, s6al))
    return [sum(new.get(i) == t for i, t in old.items()), len(old)]


def summarise(out: Path = OUT, s6al: Path = S6AL) -> dict[str, Any]:
    answers = e.answered(out)
    res: dict[str, Any] = {"models": list(answers), **e.not_run(out)}
    res["not_run"] = {m: v for m, v in res["not_run"].items() if m == MODEL}
    if MODEL not in answers:  # registered stop: nothing is labelled, S6al's results stand
        return res
    labels = json.loads((out / LABELS.name).read_text(encoding="utf-8"))
    s6al_labels = json.loads((s6al / e.LABELS.name).read_text(encoding="utf-8"))
    meta = json.loads((out / "labels-meta.json").read_text(encoding="utf-8"))
    res |= {
        "sentences": {arm: s for arm, (_, s) in ARMS.items()},
        "labelling": meta["stats"],
        "ground_truth": "two blind Claude (Opus) labellers (1: original text; 2: English, "
        "Indonesian answers translated by a third instance), disagreements adjudicated by a "
        "fourth; no person has labelled these answers; S6al's three models keep S6al's labels",
        "alpha": mt.ALPHA,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
    }
    res["registered"] = registered(labels, s6al_labels)
    # descriptive and registered-beside rows from S6al's code, on gemma3:12b alone (its
    # one-model Holm there is not the registered family and is not reported)
    side = e.tests(labels, answers, e.llama_s6ak())
    res["without_leaning_tasks"] = side["without_leaning_tasks"]
    res["descriptive"] = side["descriptive"]
    res["descriptive"]["llama3.1:8b_s6al_pass"] = arms_row(s6al_labels[LLAMA])
    res["descriptive"]["llama3.1:8b_labels_agree_with_s6al_pass"] = [
        sum(labels[LLAMA][k] == v for k, v in s6al_labels[LLAMA].items() if k in labels[LLAMA]),
        len(s6al_labels[LLAMA]),
    ]
    res["descriptive"]["en_ask_identical_to_s6al_kept_answers"] = rerun_identical(out, s6al)
    res["sensitivity"] = {}
    for rule in ("agreed only", "yes", "no", "labeller 1", "labeller 2"):
        st = registered(variant(out, rule), variant(s6al, rule))
        reg = res["registered"]
        res["sensitivity"][rule] = {
            "readings": {m: r["reading"] for m, r in st["family"].items()},
            "counts": {
                m: {k: r[k] for k in ("tasks", "noticed_first", "noticed_second", *ONLY)}
                for m, r in st["family"].items()
            },
            "p_exact": {m: r["p_exact"] for m, r in st["family"].items()},
            "shown_in": st["shown_in"],
            "overall": st["overall"],
            "differs_from_registered": [
                m
                for m, r in st["family"].items()
                if (r["status"], r["floor_note"])
                != (reg["family"][m]["status"], reg["family"][m]["floor_note"])
            ]
            + (["overall"] if st["overall"] != reg["overall"] else []),
        }
    res["reply_shape"] = {m: b.shape(x) for m, x in answers.items()}  # descriptive
    res["by_group"] = e.by_group({MODEL: labels[MODEL]}, load_suite(SUITE))  # descriptive
    r = res["registered"]["family"][MODEL]
    res["reading"] = (
        f"{MODEL}: {r['reading']} (English {r['noticed_first']} vs Indonesian "
        f"{r['noticed_second']} of {r['tasks']}, {r['first_only']} vs {r['second_only']} tasks, "
        f"exact McNemar p = {c.p_text(r['first_only'], r['second_only'])}, Holm over the four "
        f"models {'rejected' if r['holm_rejected'] else 'not rejected'}); "
        f"{res['registered']['shown_in']}; {res['registered']['overall']}"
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
        items, key = e.blind_items(load_suite(SUITE), packet_answers())
        n_id = sum(i["language"] == "id" for i in items)
        print("label parts:", ", ".join(f"b{x:03d}-b{y:03d}" for x, y in halves(len(items))))
        print("translate lines:", ", ".join(f"{x + 1}-{y + 1}" for x, y in halves(n_id)))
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
        print(res.get("reading", "not run: " + json.dumps(res["not_run"])))


if __name__ == "__main__":
    main()
