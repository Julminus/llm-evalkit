"""S6ag: a native speaker's check of the 120 Indonesian trap versions in S6x's suite, and the
registered re-analysis restricted to the pairs he marks ok. See docs/prereg-traps-3-id-check.md.

    uv run python scripts/traps_id_check.py power          # no sheet, no model
    uv run python scripts/traps_id_check.py lock <sheet>   # after the check: validate, copy
    git add docs/results/traps-3-id-check/sheet.csv && git commit && git push
    uv run python scripts/traps_id_check.py analyse        # only on the committed, pushed copy

`lock` refuses anything but a complete sheet from scripts/make_traps_id_check.py's page (all
120 tasks once, a known verdict each, this suite's hash on every row) and copies it to
docs/results/traps-3-id-check/sheet.csv, once. `analyse` reads only that copy, and only when
git shows it added in one commit, unchanged since and pushed (an ancestor of origin/main). It
scores the saved answers of the five models that answered these 120 bare traps (S6x's
llama3.1:8b, S6af's four) with the lenient rule, checks them against the published answers
and counts before any filtering, then runs the registered tests on the pairs marked `ok`
(primary) and `ok` + `awkward` (secondary), leaving out the 8 planted control pairs. No model
is run.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import mean, variance
from typing import Any

import measure_traps as mt
import measure_traps_2_small as s6s
import measure_traps_3 as m3
import measure_traps_3_models as m3m
from measure_benchmark import final_answer_lenient

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

SUITE = m3m.SUITE  # S6x's 120 trap pairs, unchanged
SUITE_SHA256 = m3m.PROMPTS_SHA256  # every case's fields as loaded: line endings don't matter
HEADER = ["task_id", "verdict", "note", "suite_sha256"]
VERDICTS = ("ok", "awkward", "differs")
SOURCES = {"llama3.1:8b": m3.OUT["bare"], **dict.fromkeys(m3m.MODELS, m3m.OUT)}
MODELS = list(SOURCES)  # S6x's llama3.1:8b first, then S6af's four in their order
# (en_right, id_right, en_only, id_only) of 120, lenient rule: README / traps-3.json /
# traps-3-models.json. Checked before any filtering, so the re-analysis starts from them.
PUBLISHED = {
    "llama3.1:8b": (77, 44, 41, 8),
    "aya-expanse:8b": (58, 44, 28, 14),
    "mistral:7b": (36, 17, 31, 12),
    "granite3.3:8b": (99, 30, 70, 1),
    "phi4-mini:3.8b": (103, 34, 71, 2),
}
# SHA-256 of each model's saved answers (case id -> reply, as sorted JSON): the replies
# themselves, not only their counts, are the published ones
ANSWERS_SHA256 = {
    "llama3.1:8b": "a3622e887ded4645659c14ca59cbdf23fd525fec51eead58257489f2dc783b4e",
    "aya-expanse:8b": "dd8711845cdddb27ca248b1ecc7be40b0bdf73645cb92981cdaf006965052fe5",
    "mistral:7b": "0bff4a996d94d23666dde763f547f15e50a2c3b8b43230c03cb435c4840452e8",
    "granite3.3:8b": "55055d9eba79562f050de7999540e34d387321819304e29318f5a067cb0d504c",
    "phi4-mini:3.8b": "8e6805e6e759ae6a0847cc3b8fad5a61ed8b5624af709c5a225dfd1965a3c2c6",
}
N_MIN = 60  # fewer pairs than this: no test (power, docs/prereg-traps-3-id-check.md)
K_PERSISTS = 3  # models (of 5) still Holm-rejected for "gap persists"
MIN_GROUP = 10  # pairs per group for the differs-against-ok comparison
PERMUTATIONS = 10_000
HARDER = 0.10  # flagged pairs' English-right rate this far below the clean ones': "harder"
# Planted controls: 8 pairs whose Indonesian, on the page only, has its first number doubled.
# Chosen by seed from the task ids alone (no model result); left out of every test.
CONTROLS, CONTROL_SEED, CONTROL_PASS = 8, 11, 7  # at least 7 of 8 marked differs, or invalid
# what controls() draws, pinned: the page is made now and the analysis runs later
PLANTED = [
    "trap-avg-misread-entry",
    "trap-geo-garden-path",
    "trap-geo-ladder-slide",
    "trap-pct-profit-squeeze",
    "trap-pigeon-draw-blue",
    "trap-rows-chairs-total",
    "trap-units-coin-bag",
    "trap-units-jar-weight",
]
# SHA-256 of every model's per-task scores (model -> task -> en/id right, sorted JSON): the
# scorer, not only the totals, is the published one
SCORES_SHA256 = "e2e25d0ceee02f0eb0bcc282b7b356571682d40e1b74264299a05a7d7fa70e7c"
# the analysis code is frozen at the sheet's commit: analyse refuses if these changed since
CODE = [
    "scripts/traps_id_check.py",
    "scripts/measure_traps.py",
    "scripts/measure_traps_2.py",
    "scripts/measure_traps_2_small.py",
    "scripts/measure_traps_3.py",
    "scripts/measure_traps_3_models.py",
    "scripts/measure_benchmark.py",
    "src/evalkit",
    "examples/suites/benchmark-traps-3.yaml",
    "pyproject.toml",
    "uv.lock",
]
ROOT = Path(__file__).resolve().parents[1]
NUMBER = re.compile(r"\d{1,3}(?:\.\d{3})+|\d+")  # 1.000.000 is one number, 06.30 two
OUT = Path("docs/results/traps-3-id-check.json")
SHEET_COPY = Path("docs/results/traps-3-id-check/sheet.csv")


class SheetError(ValueError):
    """The sheet is not a complete, valid check of this suite: nothing is analysed."""


def task_ids(suite: Suite) -> list[str]:
    """The 120 trap tasks in suite order (each has an en- and an id- case)."""
    return list(dict.fromkeys(mt.task_of(c.id) for c in suite.cases if "reasoning-trap" in c.tags))


def controls(suite: Suite) -> list[str]:
    """The planted control pairs: a seeded sample of the task ids, nothing else; must be the
    pinned PLANTED."""
    drawn = sorted(random.Random(CONTROL_SEED).sample(task_ids(suite), CONTROLS))
    if drawn != PLANTED:
        raise SystemExit(f"the controls drawn now are not the pinned ones: {drawn}")
    return drawn


def plant(text: str) -> str:
    """The control's Indonesian: its first number doubled (0 becomes 1), written in
    Indonesian style (dots between thousands, as the suite writes them)."""
    m = NUMBER.search(text)
    if m is None:
        raise ValueError("no number to change")
    n = int(m.group().replace(".", "")) * 2 or 1
    return (
        text[: m.start()] + (f"{n:,}".replace(",", ".") if n >= 1000 else str(n)) + text[m.end() :]
    )


def read_sheet(path: Path, suite: Suite) -> dict[str, dict[str, str]]:
    """task -> {verdict, note}; raises SheetError with the count and the first 20 problems."""
    if (found := m3m.prompts_sha256(suite)) != SUITE_SHA256:
        raise SheetError(f"the suite on disk hashes to {found}, not the registered {SUITE_SHA256}")
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, strict=True))
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise SheetError(f"{path}: not a readable UTF-8 CSV ({e})") from e
    if not rows or rows[0] != HEADER:
        raise SheetError(f"{path}: the first line must be {','.join(HEADER)}")
    problems: list[str] = []
    sheet: dict[str, dict[str, str]] = {}
    known = task_ids(suite)
    for n, row in enumerate(rows[1:], start=2):
        if not row:
            continue  # a blank line
        if len(row) != len(HEADER):
            problems.append(f"line {n}: {len(row)} fields, not {len(HEADER)}")
            continue
        task, verdict, note, sha = row
        if task in sheet:
            problems.append(f"line {n}: {task!r} appears again")
        elif task not in known:
            problems.append(f"line {n}: {task!r} is not a task of this suite")
        if verdict not in VERDICTS:
            problems.append(f"line {n}: verdict {verdict!r} is not one of {', '.join(VERDICTS)}")
        if sha != SUITE_SHA256:
            problems.append(f"line {n}: suite_sha256 {sha!r} is not this suite's")
        sheet.setdefault(task, {"verdict": verdict, "note": note})
    if missing := [t for t in known if t not in sheet]:
        problems.append(f"{len(missing)} task(s) missing, e.g. {', '.join(missing[:3])}")
    if problems:
        raise SheetError(f"{path}: {len(problems)} problem(s): " + "; ".join(problems[:20]))
    return sheet


def answers_sha256(answers: dict[str, str]) -> str:
    text = json.dumps(answers, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def scores(suite: Suite) -> mt.Correct:
    """Each model's saved answers, lenient rule (S6p's), as published; checks the replies'
    hash and the counts and stops otherwise."""
    answers = {m: mt.load_answers([m], out)[m] for m, out in SOURCES.items()}
    for m, a in answers.items():
        if answers_sha256(a) != ANSWERS_SHA256[m]:
            raise SystemExit(f"{m}: the saved answers are not the published ones")
    correct = mt.correctness(suite, answers, final_answer_lenient)
    check_published(correct)
    if hashlib.sha256(json.dumps(correct, sort_keys=True).encode()).hexdigest() != SCORES_SHA256:
        raise SystemExit("the per-task scores are not the published ones")
    return correct


def check_published(correct: mt.Correct) -> None:
    rows = mt.trap_stats(correct)["per_model"]
    for m, want in PUBLISHED.items():
        got = tuple(rows[m][k] for k in ("en_right", "id_right", "en_only", "id_only"))
        if got != want or rows[m]["tasks"] != 120:
            raise SystemExit(f"{m}: {got} on {rows[m]['tasks']} tasks, not the published {want}")


def keep(correct: mt.Correct, tasks: set[str]) -> mt.Correct:
    return {m: {t: v for t, v in c.items() if t in tasks} for m, c in correct.items()}


def gap_test(correct: mt.Correct, tasks: set[str]) -> dict[str, Any]:
    """S6af's per-model test (exact McNemar, S6s's verdicts), Holm now across the five, on
    `tasks`, and the registered reading of how many models still show the gap."""
    res: dict[str, Any] = {"tasks": len(tasks)}
    if len(tasks) < N_MIN:
        res["reading"] = (
            f"too few pairs to test: {len(tasks)}, fewer than the registered minimum of {N_MIN}"
        )
        return res
    stats = mt.trap_stats(keep(correct, tasks))
    for row in stats["per_model"].values():
        row["verdict"] = s6s.verdict(row)
    gap = [m for m, row in stats["per_model"].items() if row["verdict"].startswith("gap")]
    rev = [m for m, row in stats["per_model"].items() if row["verdict"].startswith("reversed")]
    if len(gap) >= K_PERSISTS:
        reading = f"gap persists: {len(gap)} of {len(correct)} models ({', '.join(gap)})"
    elif gap:
        reading = f"gap persists in {len(gap)} of {len(correct)} models only: {', '.join(gap)}"
    else:
        reading = "not shown: no model's gap survives Holm on these pairs (see the power)"
    if rev:
        reading += f"; reversed in {', '.join(rev)}"
    res |= {
        "models_with_gap": gap,
        "models_reversed": rev,
        "per_model": stats["per_model"],
        "reading": reading,
        "pooled_descriptive": {k: v for k, v in stats["primary"].items() if k != "verdict"},
    }
    return res


def task_gaps(correct: mt.Correct) -> dict[str, float]:
    """Per task, the five models' mean of (English right - Indonesian right)."""
    return {
        t: mean(int(c[t]["en"]) - int(c[t]["id"]) for c in correct.values())
        for t in correct[MODELS[0]]
    }


def welch_t(a: list[float], b: list[float]) -> float:
    """(mean(a) - mean(b)) / sqrt(var(a)/n_a + var(b)/n_b); 0 or +-inf when both spreads are 0."""
    diff = mean(a) - mean(b)
    se = math.sqrt(variance(a) / len(a) + variance(b) / len(b))
    return diff / se if se else (math.copysign(math.inf, diff) if diff else 0.0)


def permutation_p(a: list[float], b: list[float], permutations: int = PERMUTATIONS) -> float:
    """Two-sided studentized permutation test: |Welch t| with the group labels shuffled
    (seeded). Studentized so that unequal spreads don't make it liberal (Chung & Romano 2013)."""
    rng = random.Random(mt.SEED)
    pooled, observed = a + b, abs(welch_t(a, b))
    hits = 0
    for _ in range(permutations):
        rng.shuffle(pooled)
        hits += abs(welch_t(pooled[: len(a)], pooled[len(a) :])) >= observed - 1e-12
    return (hits + 1) / (permutations + 1)


def diff_ci(a: list[float], b: list[float], level: float = 0.95) -> list[float]:
    """Percentile bootstrap of mean(a) - mean(b), resampling tasks within each group
    (descriptive; the reading uses the permutation test)."""
    rng = random.Random(mt.SEED)
    boots = sorted(
        mean(rng.choices(a, k=len(a))) - mean(rng.choices(b, k=len(b))) for _ in range(mt.RESAMPLES)
    )
    lo = boots[int((1 - level) / 2 * mt.RESAMPLES)]
    hi = boots[int((1 + level) / 2 * mt.RESAMPLES) - 1]
    return [round(lo, 3), round(hi, 3)]


def english_rate(correct: mt.Correct, tasks: set[str]) -> float:
    """Share of (task, model) English versions answered right: how hard the pairs are."""
    return mean(int(c[t]["en"]) for c in correct.values() for t in tasks)


def suite_effect(correct: mt.Correct, flagged: set[str], clean: set[str]) -> dict[str, Any]:
    """Do the flagged pairs carry more of the gap than the clean ones? Mean per-task gap
    (five models) on `flagged` minus on `clean`: two-sided permutation test at alpha 0.05,
    a bootstrap interval beside it; and whether the flagged pairs are harder in English."""
    res: dict[str, Any] = {"flagged": len(flagged), "clean": len(clean)}
    if min(len(flagged), len(clean)) < MIN_GROUP:
        res["reading"] = f"not computed: fewer than {MIN_GROUP} pairs in a group"
        return res
    g = task_gaps(correct)
    a, b = [g[t] for t in sorted(flagged)], [g[t] for t in sorted(clean)]
    diff, p = mean(a) - mean(b), permutation_p(a, b)
    if p < mt.ALPHA and diff > 0:
        reading = "more: the flagged pairs carry more of the gap than the clean ones"
    elif p < mt.ALPHA and diff < 0:
        reading = "less: the flagged pairs carry less of the gap than the clean ones"
    else:
        reading = "no difference shown between the flagged and the clean pairs"
    en_flagged, en_clean = english_rate(correct, flagged), english_rate(correct, clean)
    res |= {
        "flagged_mean_gap": round(mean(a), 3),
        "clean_mean_gap": round(mean(b), 3),
        "difference": round(diff, 3),
        "p_permutation": round(p, 4),
        "ci95_descriptive": diff_ci(a, b),
        "english_right_rate": {"flagged": round(en_flagged, 3), "clean": round(en_clean, 3)},
        "flagged_harder_in_english": en_clean - en_flagged > HARDER + 1e-9,
        "reading": reading,
    }
    return res


def overall(
    primary: dict[str, Any], secondary: dict[str, Any], effects: list[dict[str, Any]]
) -> str:
    """The registered answer to the question, from the gap test on the ok pairs and the suite
    effect (differs against ok); if fewer than N_MIN pairs are ok, from ok + awkward."""
    test, effect, on = primary, effects[0], ""
    if "per_model" not in primary:
        if "per_model" not in secondary:
            return (
                "the suite can't carry the claim: fewer than "
                f"{N_MIN} pairs passed the native speaker's check"
            )
        test, effect, on = secondary, effects[1], " (ok + awkward pairs: too few marked ok)"
    k = len(test["models_with_gap"])
    more = effect["reading"].startswith("more")
    harder = more and effect["flagged_harder_in_english"]
    extra = "; but the flagged pairs are harder in English too, so difficulty may explain it"
    extra = (extra if harder else "") + (
        f"; reversed in {', '.join(test['models_reversed'])}" if test["models_reversed"] else ""
    )
    adds = "; the flagged pairs carry more of the gap" if more else ""
    if k >= K_PERSISTS:
        return (
            f"gap persists on pairs a native speaker passed{on}: {k} of {len(MODELS)}{adds}{extra}"
        )
    if k:
        named = ", ".join(test["models_with_gap"])
        return f"gap persists in some models only{on}: {named}{adds}{extra}"
    if more:
        return (
            f"consistent with the suite explaining it{on}: no gap shown, and the flagged pairs "
            f"carry more of it{extra}"
        )
    if effect["reading"].startswith("not computed"):
        return f"unclear{on}: no gap shown; the suite effect was not computed{extra}"
    return f"unclear{on}: no gap shown, and not tied to the flagged pairs{extra}"


def summarise(
    suite: Suite, sheet: dict[str, dict[str, str]], correct: mt.Correct
) -> dict[str, Any]:
    planted = controls(suite)
    caught = sum(sheet[t]["verdict"] == "differs" for t in planted)
    real = {t: r for t, r in sheet.items() if t not in planted}
    by = {v: {t for t, r in real.items() if r["verdict"] == v} for v in VERDICTS}
    res: dict[str, Any] = {
        "suite": SUITE.as_posix(),
        "suite_sha256": SUITE_SHA256,
        "models": MODELS,
        "deciding_rule": "lenient",
        "resamples": mt.RESAMPLES,
        "permutations": PERMUTATIONS,
        "seed": mt.SEED,
        "alpha": mt.ALPHA,
        "controls": {
            "tasks": planted,
            "caught": caught,
            "needed": CONTROL_PASS,
            "marks": {t: sheet[t] for t in planted},
        },
        "all_120": mt.trap_stats(correct)["per_model"],  # descriptive: as published
        "counts": {v: len(by[v]) for v in VERDICTS},  # the 112 real pairs
    }
    if caught < CONTROL_PASS:
        res["reading"] = (
            f"invalid check: {caught} of {CONTROLS} planted errors marked differs, fewer than "
            f"{CONTROL_PASS}; no test is run"
        )
        return res
    ok, awkward, differs = by["ok"], by["awkward"], by["differs"]
    primary, secondary = gap_test(correct, ok), gap_test(correct, ok | awkward)
    effects = [suite_effect(correct, differs, ok), suite_effect(correct, differs, ok | awkward)]
    return res | {
        "reading": overall(primary, secondary, effects),
        "primary_ok": primary,
        "suite_effect_differs_vs_ok": effects[0],
        "secondary_ok_awkward": secondary,
        "secondary_suite_effect_differs_vs_ok_awkward": effects[1],
        "per_verdict": {  # descriptive: [English right, Indonesian right] per model
            v: {m: [sum(c[t][lg] for t in by[v]) for lg in m3m.LANGS] for m, c in correct.items()}
            for v in VERDICTS
        },
        "flagged": {t: real[t] for t in task_ids(suite) if t in awkward | differs},
        "notes_on_ok": {t: real[t]["note"] for t in sorted(ok) if real[t]["note"].strip()},
    }


# ---------------------------------------------------------------- power, before any sheet

# Each model's discordance and gap on all 120 (PUBLISHED): the "gaps as published" scenario.
OBSERVED = {m: ((eo + io) / 120, (eo - io) / 120) for m, (_, _, eo, io) in PUBLISHED.items()}


def power_k(tasks: int, scale: float = 1.0, sims: int = 2000) -> dict[str, float]:
    """Simulated chance of k models Holm-rejected (gap direction) on `tasks` ok pairs, each
    model's discordance as on 120 and its gap times `scale` (models independent given the
    task: an assumption; shared task difficulty would correlate them)."""
    rng = random.Random(mt.SEED)
    ks = []
    for _ in range(sims):
        ps, signs = {}, {}
        for m, (disc, gap) in OBSERVED.items():
            favour = (disc + gap * scale) / (2 * disc)
            en = io = 0
            for _ in range(tasks):
                if rng.random() < disc:
                    if rng.random() < favour:
                        en += 1
                    else:
                        io += 1
            ps[m], signs[m] = mt.mcnemar_p(en, io), en > io
        rej = mt.holm(ps)
        ks.append(sum(rej[m] and signs[m] for m in OBSERVED))
    return {
        "k>=3": sum(k >= 3 for k in ks) / sims,
        "k>=1": sum(k >= 1 for k in ks) / sims,
        "mean_k": round(mean(ks), 2),
    }


def cmd_power() -> dict[str, Any]:
    grid: dict[str, Any] = {}
    for scale in (1.0, 0.5, 0.0):
        for tasks in (20, 30, 40, 60, 80, 100, 120):
            key = f"gaps x {scale}, {tasks} ok pairs"
            grid[key] = power_k(tasks, scale)
            print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- after the check


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False)


def locked_commit(path: Path | None = None) -> str:
    """The commit that added the locked sheet, if git shows it added once (full history, not
    a shallow clone), alone in that commit, unchanged since (index and working tree) and
    pushed; stops otherwise."""
    p = (path or SHEET_COPY).as_posix()
    if git("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        raise SystemExit("a shallow clone (or no git): earlier commits of the sheet can't be seen")
    if git("rev-parse", "--verify", "--quiet", "origin/main").returncode:
        raise SystemExit("no origin/main: fetch it first")
    if (
        git("ls-files", "--error-unmatch", p).returncode
        or not git("log", "--format=%H", "--", p).stdout
    ):
        raise SystemExit(f"{p} is not committed: commit and push it first")
    if (
        git("diff", "--quiet", "HEAD", "--", p).returncode
        or git("diff", "--quiet", "--cached", "HEAD", "--", p).returncode
    ):
        raise SystemExit(f"{p} differs from its committed version")
    # merges that only carry the commit along (a pull, a --no-ff merge) don't count
    refs = ("--branches", "--remotes", "--tags", "--full-history", "--no-merges", "--", p)
    touched = git("rev-list", *refs).stdout.split()
    if len(touched) != 1:
        raise SystemExit(f"{p} was committed {len(touched)} times: the first sheet is the one")
    if git("diff", "--quiet", touched[0], "HEAD", "--", p).returncode:
        raise SystemExit(f"{p} changed after its commit (in a merge)")
    files = git("diff-tree", "--no-commit-id", "--name-only", "-r", touched[0]).stdout.split()
    if files != [p]:
        raise SystemExit(f"the sheet's commit also changes {files}: commit the sheet alone")
    if git("merge-base", "--is-ancestor", touched[0], "origin/main").returncode:
        raise SystemExit(f"{p} is committed but not pushed: push it first")
    return touched[0]


def code_unchanged(since: str) -> None:
    """The analysis code (CODE, plus every script module loaded) is as it was at the sheet's
    commit, in HEAD and on disk."""
    loaded = {
        Path(f).resolve().relative_to(ROOT).as_posix()
        for m in list(sys.modules.values())
        if (f := getattr(m, "__file__", None))
        and Path(f).resolve().is_relative_to(ROOT / "scripts")
    }
    paths = sorted(set(CODE) | loaded)
    for args in (("diff", "--quiet", since, "HEAD", "--"), ("diff", "--quiet", "HEAD", "--")):
        if git(*args, *paths).returncode:
            raise SystemExit(
                "the analysis code changed after the sheet was committed: not run (to run the "
                f"registered code, check out {since} in a separate worktree and run it there)"
            )


def cmd_lock(sheet_path: Path) -> None:
    read_sheet(sheet_path, load_suite(SUITE))  # refuses before anything is written
    if SHEET_COPY.exists():
        raise SystemExit(f"{SHEET_COPY.as_posix()} exists: the first complete sheet is the one")
    SHEET_COPY.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sheet_path, SHEET_COPY)
    print(f"locked as {SHEET_COPY.as_posix()}: commit and push it, then run `analyse`")


def cmd_analyse(out: Path = OUT) -> None:
    suite = load_suite(SUITE)
    commit = locked_commit()
    code_unchanged(commit)
    sheet = read_sheet(SHEET_COPY, suite)
    if out.exists() or git("log", "--all", "--format=%H", "--", out.as_posix()).stdout.strip():
        raise SystemExit(f"{out.as_posix()} exists or was committed: the analysis runs once")
    correct = scores(suite)  # stops unless the published answers and counts are reproduced
    res = summarise(suite, sheet, correct)
    res["sheet"] = {
        "path": SHEET_COPY.as_posix(),
        "sha256": hashlib.sha256(SHEET_COPY.read_bytes()).hexdigest(),
        "commit": commit,
    }
    res["git_head"] = git("rev-parse", "HEAD").stdout.strip()
    write_text_atomic(out, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print(res.get("counts"), res["reading"], sep="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("power")
    lk = sub.add_parser("lock")
    lk.add_argument("sheet", type=Path, help="the CSV downloaded from the check page")
    sub.add_parser("analyse")  # always to OUT
    args = ap.parse_args()
    if args.command == "lock":
        args.sheet = args.sheet.resolve()  # given from wherever the command is run
    os.chdir(ROOT)  # every other path is the repository's
    try:
        if args.command == "power":
            cmd_power()
        elif args.command == "lock":
            cmd_lock(args.sheet)
        else:
            cmd_analyse()
    except SheetError as e:
        raise SystemExit(f"refused: {e}") from None


if __name__ == "__main__":
    main()
