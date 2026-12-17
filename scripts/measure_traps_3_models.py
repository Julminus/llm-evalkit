"""S6af: does the English/Indonesian trap gap show up in four models never used in this repo,
one of them built for multilingual use (aya-expanse:8b)? S6x's 120 bare trap pairs, unchanged,
scored by code with S6p's two rules (lenient decides). See docs/prereg-traps-3-models.md.

    uv run python scripts/measure_traps_3_models.py power                     # no model
    uv run python scripts/measure_traps_3_models.py answer --log <server log>  # 11435
    uv run python scripts/measure_traps_3_models.py summary --out docs/results/traps-3-models.json

`answer` is measure_traps' (fresh load per model, temperature 0, seed 0, 1,024 tokens, no
cache), one model at a time in MODELS' order, refused unless the weights and the prompts are the
registered ones; no judge. `summary` runs the registered tests: McNemar per model, Holm across
the four, and aya-expanse:8b's gap against the other three's.
"""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import hashlib
import json
import random
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from statistics import NormalDist, mean, median
from typing import Any

import measure_traps as mt
import measure_traps_2 as m2
import measure_traps_2_small as s6s
from measure_benchmark import final_answer_lenient
from measure_family import read_from, server_meta, size, watchdog_events

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = Path("examples/suites/benchmark-traps-3.yaml")  # S6x's, unchanged; bare prompts only
OUT = Path("docs/results/benchmark-traps-3-models")  # relative: no local paths in manifests
MULTILINGUAL = "aya-expanse:8b"
MODELS = [MULTILINGUAL, "mistral:7b", "granite3.3:8b", "phi4-mini:3.8b"]  # answered in this order
# /api/tags digests on the private server, read before the registration (no answer generated)
DIGESTS = {
    "aya-expanse:8b": "65f986688a01b456158c57b042bc48afcb85d060646a82d491d1c0a01375b10e",
    "mistral:7b": "6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf",
    "granite3.3:8b": "fd429f23b90980ed1bef53b990894e7b0199331f6ae90c5650240a7d5b70f1f7",
    "phi4-mini:3.8b": "78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753",
}  # all Q4_K_M
# SHA-256 of every case's fields (id, language, prompt, system, rubric with the reference, ...)
# as sorted JSON, so line endings in the file don't matter
PROMPTS_SHA256 = "7310e107223effc014f22edf1703ad9fbb7c859f91d91f6e789c54d263a943c4"
OLLAMA_VERSION = "0.40.18"
MAX_FAILED = 2  # more failed cases than this in any model: the run is invalid
COMMIT_LIMIT_GB = 28.0  # the owner's rule: no model load with more than this committed
LANGS = ("en", "id")
FLOOR = 0.15  # aya's English this far below the others' mean: "smaller" may be a floor
COMMIT_LOG = Path(__file__).resolve().parents[2] / "logs" / "commit-watchdog-evalkit-2.log"
CTX = re.compile(r"llama_context: n_ctx\s+=\s+(\d+)")
NO_CACHE = "prompt cache is disabled"


def prompts_sha256(suite: Suite) -> str:
    rows = [c.model_dump(mode="json") for c in suite.cases]
    text = json.dumps(rows, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verdict(row: dict[str, Any]) -> str:
    """S6s's per-model reading: a direction only when Holm (across the four) rejects."""
    return s6s.verdict(row)


def contrast(correct: mt.Correct) -> dict[str, Any]:
    """aya-expanse:8b's gap minus the other three's mean gap, per task (tasks every model
    answered in both languages): s = 3 * d_aya - sum(d_others), mean(s) / 3. 95% percentile
    bootstrap over tasks (seed 11); registered reading from the interval alone."""
    others = [m for m in correct if m != MULTILINGUAL]
    tasks = sorted(
        t for t in correct[MULTILINGUAL] if all(len(correct[m].get(t, {})) == 2 for m in correct)
    )

    def d(m: str, t: str) -> int:
        return int(correct[m][t]["en"]) - int(correct[m][t]["id"])

    s = [3 * d(MULTILINGUAL, t) - sum(d(m, t) for m in others) for t in tasks]
    diff = [x / 3 for x in s]
    ci = mt.bootstrap_mean(diff)
    if ci is not None and ci[1] < 0:
        reading = "smaller: aya-expanse:8b's gap is smaller than the other three's mean"
    elif ci is not None and ci[0] > 0:
        reading = "larger: aya-expanse:8b's gap is larger than the other three's mean"
    else:
        reading = "not shown: no difference shown between aya-expanse:8b's gap and the others' mean"
    en = {m: sum(correct[m][t]["en"] for t in tasks) for m in correct}
    others_en = sum(en[m] for m in others) / len(others) if others else 0.0
    if reading.startswith("smaller") and en[MULTILINGUAL] < others_en - FLOOR * len(tasks):
        reading += (  # registered: a weak English leaves less room for a gap
            "; but its English is more than 15 points below theirs, so this may be a floor, "
            "not support"
        )
    return {
        "tasks": len(tasks),
        "aya_en_right": en[MULTILINGUAL],
        "others_mean_en_right": round(others_en, 2),
        "aya_gap": round(mean(d(MULTILINGUAL, t) for t in tasks), 3) if tasks else None,
        "others_mean_gap": round(mean(sum(d(m, t) for m in others) / 3 for t in tasks), 3)
        if tasks
        else None,
        "aya_minus_others": round(mean(diff), 3) if diff else None,
        "ci95": ci,
        "reading": reading,
    }


def question_reading(per_model: dict[str, Any]) -> str:
    """The registered answer to the question, from the four Holm-adjusted verdicts."""
    gap = [m for m, row in per_model.items() if row["verdict"].startswith("gap")]
    if not gap:
        return "not shown: no model here shows a gap that survives Holm (see the power)"
    return f"shown in {len(gap)} of {len(per_model)} new models: {', '.join(gap)}"


def tests(correct: mt.Correct) -> dict[str, Any]:
    stats = mt.trap_stats(correct)  # McNemar per model, Holm across all four
    for row in stats["per_model"].values():
        row["verdict"] = verdict(row)
    return {
        "per_model": stats["per_model"],
        "question_reading": question_reading(stats["per_model"]),
        "aya_vs_others": contrast(correct),
        # not a registered test here, so no verdict
        "pooled_descriptive": {k: v for k, v in stats["primary"].items() if k != "verdict"},
    }


def summarise(
    suite: Suite, answers: dict[str, dict[str, str]], truncated: list[str] | None = None
) -> dict[str, Any]:
    """`answers`: model -> case id -> reply; `truncated`: "<model>/<case id>" of cut replies."""
    res: dict[str, Any] = {"models": list(answers), "multilingual": MULTILINGUAL}
    res["deciding_rule"] = "lenient"
    res["resamples"], res["seed"], res["alpha"] = mt.RESAMPLES, mt.SEED, mt.ALPHA
    correct = {rule: mt.correctness(suite, answers, f) for rule, f in m2.RULES.items()}
    for rule in m2.RULES:  # lenient decides; strict is reported beside it
        res[rule] = tests(correct[rule])
    res["format"] = s6s.format_counts(suite, answers)
    res["trap_answers"] = m2.summarise(suite, answers)["trap_answers"]  # per answer, both rules
    res["right_with_several_numbers"] = s6s.summarise(suite, answers)["right_with_several_numbers"]
    # descriptive: the lenient tests without every task that has a cut reply in any model
    cut = {mt.task_of(i.split("/", 1)[1]) for i in truncated or []}
    res["truncated_ids"] = sorted(truncated or [])
    res["without_truncated_tasks"] = tests(
        {m: {t: v for t, v in c.items() if t not in cut} for m, c in correct["lenient"].items()}
    )
    return res


# ---------------------------------------------------------------- post hoc, after the run

# Post hoc (2026-12-17, after the run; not registered): 41 of phi4-mini:3.8b's 120 Indonesian
# replies use "Jawapan", the Malay word (36 as a "Jawapan:" label), which no rule reads.
JAWAPAN = re.compile(r"\b(?:answer|jawaban|jawapan)[ \t*_]*:([^\n]*)", re.I)
BOXED = re.compile(r"\\boxed\{([^{}]*)\}")
# Post hoc: Claude's reading of the right-scored answer lines that hold several numbers (the
# registered step 9 lists them): the answer each line gives is wrong, and the reference appears
# only in its working (or, for granite, as the numerator of 5/3). Not used by any registered test.
WRONG_BY_READING: dict[str, list[str]] = {
    "granite3.3:8b": ["en-trap-rate-candles-height"],  # 5/3 hours
    "mistral:7b": [
        "id-trap-count-stops-between",  # "9-14"
        "id-trap-digits-sum-nine",  # "4 dan 5"
        "id-trap-geo-cut-perimeter",  # "22 cm ... = 32 cm"
        "id-trap-money-pens-box",  # "45.000"
        "id-trap-rate-phone-charge",  # "60 menit"
        "id-trap-units-tank-bottles",  # "6000 botol"
    ],
}


def lenient_with_jawapan(text: str) -> str | None:
    """The lenient rule with "Jawapan:" also read as a label (post hoc)."""
    found = JAWAPAN.findall(text) or BOXED.findall(text)
    return found[-1].strip(" \t*_") if found else None


def post_hoc(suite: Suite, answers: dict[str, dict[str, str]]) -> dict[str, Any]:
    def row(c: mt.Correct) -> dict[str, Any]:
        keep = (
            "en_right",
            "id_right",
            "en_only",
            "id_only",
            "gap_en_minus_id",
            "ci95",
            "p_mcnemar",
        )
        return {m: {k: r[k] for k in keep} for m, r in mt.trap_stats(c)["per_model"].items()}

    read = mt.correctness(suite, answers, final_answer_lenient)
    for m, ids in WRONG_BY_READING.items():
        for i in ids:
            if m in read and i[3:] in read[m] and i[:2] in read[m][i[3:]]:
                read[m][i[3:]][i[:2]] = False
    return {
        "note": "post hoc: chosen after seeing the answers; not a test of the prereg",
        "jawapan_replies": {
            m: {
                lg: sum("jawapan" in t.lower() for i, t in a.items() if i[:2] == lg)
                for lg in ("en", "id")
            }
            for m, a in answers.items()
        },
        "median_reply_chars": {
            m: {lg: median(len(t) for i, t in a.items() if i[:2] == lg) for lg in LANGS}
            for m, a in answers.items()
        },
        "lenient_with_jawapan": row(mt.correctness(suite, answers, lenient_with_jawapan)),
        "wrong_by_reading": WRONG_BY_READING,
        "lenient_without_wrong_by_reading": row(read),
    }


# ---------------------------------------------------------------- power, before any data


def contrast_power(
    tasks: int, discordant: float, aya_gap: float, other_gap: float, sims: int = 2000
) -> float:
    """Chance the contrast's 95% interval lies below 0 (normal approximation to the
    bootstrap, so a guide only). Each model's EN/ID disagree with probability `discordant` per
    task, independently (shared task difficulty would correlate them)."""
    rng = random.Random(mt.SEED)
    z = NormalDist().inv_cdf(0.975)

    def d(gap: float) -> int:
        if rng.random() >= discordant:
            return 0
        return 1 if rng.random() < (discordant + gap) / (2 * discordant) else -1

    hits = 0
    for _ in range(sims):
        x = [(3 * d(aya_gap) - sum(d(other_gap) for _ in range(3))) / 3 for _ in range(tasks)]
        m = mean(x)
        sd = (sum((v - m) ** 2 for v in x) / (tasks - 1)) ** 0.5
        hits += m + z * sd / tasks**0.5 < 0
    return hits / sims


def cmd_power() -> dict[str, Any]:
    """One model's McNemar at alpha 0.05 / 4 (Holm's strictest step), 120 tasks; and the
    aya contrast."""
    grid: dict[str, Any] = {}
    for discordant in (0.30, 0.41):
        for gap in (0.05, 0.10, 0.15, 0.20, 0.275):
            key = f"one model, alpha/4: tasks=120 discordant={discordant} gap={gap}"
            grid[key] = mt.power(120, discordant, gap, models=4)["one_model"]
            print(key, grid[key], flush=True)
    for gap in (0.15, 0.20, 0.275):  # the suite not used: S6p's 40 tasks
        key = f"one model, alpha/4: tasks=40 discordant=0.41 gap={gap}"
        grid[key] = mt.power(40, 0.41, gap, models=4)["one_model"]
        print(key, grid[key], flush=True)
    for aya, other in ((0.0, 0.20), (0.05, 0.20), (0.0, 0.10), (0.05, 0.15)):
        key = f"contrast below 0: tasks=120 discordant=0.41 aya={aya} others={other}"
        grid[key] = contrast_power(120, 0.41, aya, other)
        print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- runs (need Ollama)


def commit_gb() -> float | None:
    """Committed memory (Windows): what the owner's limit is about; None elsewhere."""
    if sys.platform != "win32":
        return None

    class Status(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong)
            for n in ("total", "avail", "page_total", "page_avail", "v_total", "v_avail", "x")
        ]

    st = Status()
    st.dwLength = ctypes.sizeof(Status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):  # type: ignore[attr-defined]
        return None  # the caller then refuses to load
    return float(st.page_total - st.page_avail) / 2**30


def provenance(server_log: str, commit_log: str, ram_log: str) -> dict[str, Any]:
    """From the logs written during the answers: the context each load got, how many loads had
    the prompt cache off, and every watchdog line other than a peak reading (an action)."""
    return {
        "n_ctx": [int(n) for n in CTX.findall(server_log)],
        "loads_with_prompt_cache_disabled": server_log.count(NO_CACHE),
        "commit_watchdog_events": [
            line for line in commit_log.splitlines() if line.strip() and " peak " not in line
        ],
        "ram_watchdog_events": watchdog_events(ram_log),
    }


def problems(meta: dict[str, Any]) -> list[str]:
    """Why a saved run is invalid under the prereg (empty: valid). Used by `answer` at the end
    and again by `summary`, so an invalid run can't be summarised."""
    run = meta.get("s6af")
    if run is None:
        return ["no s6af block: the answer step did not finish"]
    out = []
    if run["digests"] != DIGESTS or run["prompts_sha256"] != PROMPTS_SHA256:
        out.append("not the registered weights or prompts")
    if run["ollama_version"] != OLLAMA_VERSION:
        out.append(f"Ollama {run['ollama_version']}, not {OLLAMA_VERSION}")
    if sorted(meta.get("answers", {})) != sorted(MODELS):
        out.append(f"models answered: {sorted(meta.get('answers', {}))}")
    loads = len(MODELS)
    if not run["loads_with_prompt_cache_disabled"] == len(run["n_ctx"]) == loads:
        out.append(f"{run['loads_with_prompt_cache_disabled']} cache-off lines, {run['n_ctx']}")
    if run["commit_watchdog_events"] or run["ram_watchdog_events"]:
        out.append("a watchdog acted during the answers")
    for m, a in meta.get("answers", {}).items():
        if len(a["failed"]) > MAX_FAILED:
            out.append(f"{m}: {len(a['failed'])} failed cases (more than {MAX_FAILED})")
    return out


def cmd_answer(host: str, log: Path) -> None:
    suite = load_suite(SUITE)
    if (found := prompts_sha256(suite)) != PROMPTS_SHA256:
        raise SystemExit(f"prompts hash {found}, not {PROMPTS_SHA256}")
    meta = asyncio.run(server_meta(host))
    if meta["ollama_version"] != OLLAMA_VERSION:
        raise SystemExit(f"Ollama {meta['ollama_version']}, not {OLLAMA_VERSION}")
    tags = asyncio.run(tags_on(host))
    if wrong := {m: tags.get(m) for m in MODELS if tags.get(m) != DIGESTS[m]}:
        raise SystemExit(f"digests not the registered ones: {wrong}")  # before any load
    if OUT.exists():
        raise SystemExit(f"{OUT.as_posix()} exists: move it away to rerun")
    port = host.rsplit(":", 1)[-1]
    if not log.exists() or f"Listening on 127.0.0.1:{port}" not in log.read_text(
        "utf-8", "replace"
    ):
        raise SystemExit(f"{log} is not this server's log")
    if not (COMMIT_LOG.exists() and mt.WATCHDOG_LOG.exists()):
        raise SystemExit("a watchdog log is missing: start both watchdogs first")
    log_at, commit_at, ram_at = size(log), size(COMMIT_LOG), size(mt.WATCHDOG_LOG)
    # added after the S6af run (review): the run's own start and code; the top-level "date" and
    # "digests" are measure_traps' per call (the last model's start; measure_family's models)
    started = datetime.now(UTC).isoformat(timespec="seconds")
    git = ["git", "rev-parse", "HEAD"], ["git", "status", "--porcelain"]
    head, dirty = (
        subprocess.run(c, capture_output=True, text=True, check=True).stdout for c in git
    )
    for model in MODELS:
        asyncio.run(unload(host))
        gb = commit_gb()
        if gb is None or gb > COMMIT_LIMIT_GB:
            raise SystemExit(f"commit {gb} GB, not at most {COMMIT_LIMIT_GB}: not loading {model}")
        print(f"{model}: commit before load {gb:.2f} GB", file=sys.stderr, flush=True)
        at = size(log)
        mt.cmd_answer(host, [model], suite, OUT)  # raises if the RAM watchdog acted
        if (n := read_from(log, at).count(NO_CACHE)) != 1:  # stop early, not after all four
            raise SystemExit(f"{model}: {n} cache-off lines in the server log, not 1: invalid")
    out = OUT / "answers-meta.json"
    run = json.loads(out.read_text(encoding="utf-8"))
    run["s6af"] = {
        "digests": {m: tags.get(m) for m in MODELS},
        "ollama_version": meta["ollama_version"],
        "prompts_sha256": PROMPTS_SHA256,
        "started_utc": started,
        "git_head": head.strip(),
        "git_dirty": bool(dirty.strip()),
        **provenance(
            read_from(log, log_at),
            read_from(COMMIT_LOG, commit_at),
            read_from(mt.WATCHDOG_LOG, ram_at),
        ),
    }
    run["models_here"] = MODELS
    run["s6af"]["problems"] = problems(run)
    write_text_atomic(out, json.dumps(run, indent=1) + "\n")
    if run["s6af"]["problems"]:
        raise SystemExit(f"invalid run: {run['s6af']['problems']}")


async def tags_on(host: str) -> dict[str, str]:
    import httpx

    async with httpx.AsyncClient(base_url=host, timeout=10) as client:
        tags = (await client.get("/api/tags")).json().get("models") or []
    return {t["name"]: t.get("digest") for t in tags}


async def unload(host: str) -> None:
    from measure_family import fresh

    await fresh(host)  # unloads everything; refuses at 18 GB of RAM in use


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("power")
    a = sub.add_parser("answer")
    a.add_argument("--host", default="http://127.0.0.1:11435")
    a.add_argument("--log", type=Path, required=True, help="the private server's log")
    s = sub.add_parser("summary")
    s.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "power":
        cmd_power()
    elif args.command == "answer":
        cmd_answer(args.host, args.log)
    else:
        meta = json.loads((OUT / "answers-meta.json").read_text("utf-8"))
        if bad := problems(meta):
            raise SystemExit(f"invalid run, not summarised: {bad}")
        suite = load_suite(SUITE)
        if prompts_sha256(suite) != PROMPTS_SHA256:
            raise SystemExit("the suite on disk is not the registered one")
        cut = [f"{m}/{i}" for m in MODELS for i in meta["answers"][m]["truncated_ids"]]
        answers = mt.load_answers(MODELS, OUT)
        res = summarise(suite, answers, cut)
        res["post_hoc"] = post_hoc(suite, answers)
        res["run"] = meta["s6af"] | {"failed": {m: meta["answers"][m]["failed"] for m in MODELS}}
        res["truncated_per_model"] = {
            m: {lg: sum(i.startswith(f"{m}/{lg}-") for i in cut) for lg in ("en", "id")}
            for m in MODELS
        }
        write_text_atomic(args.out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        for rule in m2.RULES:
            print(rule, json.dumps(res[rule]["question_reading"]), res[rule]["aya_vs_others"])


if __name__ == "__main__":
    main()
