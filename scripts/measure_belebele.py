"""S6ap: is Indonesian answered worse than English when PEOPLE did the translating? The five
models that did worse on this repository's Claude-written Indonesian traps (S6x, S6af) answer
Belebele, a public reading test translated by people, in both languages. Pre-registered in
docs/prereg-belebele.md. The dataset is not in this repository: `--data` is a folder with the
two files of the pinned revision (checked by SHA-256).

    uv run python scripts/measure_belebele.py power --data <folder> --out docs/results/belebele/power.json
    uv run python scripts/measure_belebele.py smoke --data <folder> --host <url> --out <scratch folder>
    uv run python scripts/measure_belebele.py answer --data <folder> --host http://127.0.0.1:11436 --log <log>
    uv run python scripts/measure_belebele.py score --data <folder>    # answers -> scores.json
    uv run python scripts/measure_belebele.py check --data <folder> --out <scratch folder>  # for a blind reader
    uv run python scripts/measure_belebele.py reader --out <that folder>  # letters.json -> reader.json
    uv run python scripts/measure_belebele.py summary --out docs/results/belebele.json  # no data, no model
"""  # noqa: E501

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import re
import subprocess
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime, time
from functools import cache
from pathlib import Path
from typing import Any

import measure_judge_strict_2 as s2
import measure_traps as mt
import measure_traps_3_models as t3
from measure_family import read_from, size

from evalkit.files import write_text_atomic
from evalkit.schema import EvalCase, Suite
from evalkit.stats import bootstrap_ci

REVISION = "c8e56b6fb6e58e7000e648ffb8828375ac7c059b"  # huggingface.co/datasets/facebook/belebele
FILES = {  # language -> (file in data/ of that revision, SHA-256)
    "en": ("eng_Latn.jsonl", "15af884c2b5994fdc71199e79d553a1864b08ce1b31894aa87f6be925a064a31"),
    "id": ("ind_Latn.jsonl", "14b16460324ca9b70f0fba56068a9860b1b5db00b6791acc4069aad69d8ab641"),
}
# the five models of S6x and S6af, in the order they were run there, by their digests there
DIGESTS = {
    "llama3.1:8b": "46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e",
    **t3.DIGESTS,
}
MODELS = list(DIGESTS)
# Both written by the dataset's authors (github.com/facebookresearch/belebele at 918890b:
# sample_zero_shot_instructions.md, and the README's five-shot template, used here without
# examples). The same frame goes around the English and the Indonesian item: no Indonesian
# word in any prompt is ours.
FRAMES = {
    "instruction": "Given the following passage, query, and answer choices, output the letter "
    "corresponding to the correct answer.\n###\nPassage:\n{passage}\n###\nQuery:\n{question}\n"
    "###\nChoices:\n(A) {a}\n(B) {b}\n(C) {c}\n(D) {d}\n###\nAnswer:\n",
    "minimal": "P: {passage}\nQ: {question}\nA: {a}\nB: {b}\nC: {c}\nD: {d}\nAnswer:",
}
PRIMARY = "instruction"
SMOKE_PASSAGES = 12  # kept out of the sample: every passage with a flawed item, then seeded
MARGIN = 0.05  # a gap worth caring about: 5 points of accuracy
FLOOR = 0.40  # English accuracy under this (chance is 0.25) leaves little room for a gap
CHECK, CHECK_MIN = 60, 0.95  # replies per frame and language for a blind reader; agreement needed
MAX_TRIES = 3  # loads started for one frame and model; after that it has no result
MAX_FAILED = 9  # more failed requests than this (0.5% of a load) and the load is invalid
COMMIT_MAX_GB = 24.0
GPU_MAX_MIB = 5000  # used by other programs before a load
STOP_STARTING = time(4, 0)  # PC clock: no load from here on (until 12:00)
OUT = Path("docs/results/belebele")  # relative: no local paths in the records
LETTERS = "ABCD"

Item = dict[str, Any]


# ---------------------------------------------------------------- the items (need the dataset)


def load_items(data: Path) -> dict[str, Item]:
    """ "q001".."q900" (the English file's order) -> the question in both languages, paired by
    (link, question_number); refuses files that are not the pinned ones."""
    rows: dict[str, dict[tuple[str, int], dict[str, Any]]] = {}
    for lang, (name, sha) in FILES.items():
        raw = (data / name).read_bytes()
        if (found := hashlib.sha256(raw).hexdigest()) != sha:
            raise SystemExit(f"{name}: SHA-256 {found}, not the pinned {sha}")
        parsed = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
        rows[lang] = {(r["link"], r["question_number"]): r for r in parsed}
    return pair(rows)


def pair(rows: dict[str, dict[tuple[str, int], dict[str, Any]]]) -> dict[str, Item]:
    if set(rows["en"]) != set(rows["id"]):
        raise SystemExit("the two files do not hold the same questions")
    items = {}
    for n, key in enumerate(rows["en"], 1):
        both = {lg: rows[lg][key] for lg in FILES}
        gold = {int(r["correct_answer_num"]) for r in both.values()}
        if len(gold) != 1:
            raise SystemExit(f"{key}: different right answers in the two files")
        items[f"q{n:03d}"] = {
            "passage": key[0],  # one passage per link, one link per passage
            "question_number": key[1],
            "gold": LETTERS[gold.pop() - 1],
            **{
                lg: {
                    "passage": r["flores_passage"].strip(),
                    "question": r["question"].strip(),
                    "choices": [r[f"mc_answer{i}"].strip() for i in range(1, 5)],
                }
                for lg, r in both.items()
            },
        }
    return items


def smoke_ids(items: dict[str, Item]) -> list[str]:
    """The questions of SMOKE_PASSAGES passages, kept out of the sample: every passage with a
    question that lists the same choice twice, the rest drawn with the house seed."""
    flawed = {
        i["passage"]
        for i in items.values()
        if any(len({c.lower() for c in i[lg]["choices"]}) < 4 for lg in FILES)
    }
    others = sorted({i["passage"] for i in items.values()} - flawed)
    drawn = random.Random(mt.SEED).sample(others, SMOKE_PASSAGES - len(flawed))
    return [q for q, i in items.items() if i["passage"] in flawed | set(drawn)]


def sample_ids(items: dict[str, Item]) -> list[str]:
    skip = set(smoke_ids(items))
    return [q for q in items if q not in skip]


def suite_of(items: dict[str, Item], ids: Sequence[str], frame: str) -> Suite:
    """English and Indonesian of each question next to each other, same frame around both."""
    cases = []
    for q in ids:
        for lg in FILES:
            t = items[q][lg]
            fields = dict(zip("abcd", t["choices"], strict=True))
            prompt = FRAMES[frame].format(passage=t["passage"], question=t["question"], **fields)
            cases.append(EvalCase(id=f"{lg}-{q}", prompt=prompt, language=lg))
    return Suite(name=f"belebele-{frame}", cases=cases)


# ---------------------------------------------------------------- reading a reply

NOISE = re.compile(r"[*_`#>\"“”'‘’]")  # markdown, quotes and apostrophes go first
NOT = re.compile(r"\b(?i:not|bukan|isnt)\s+(?:(?i:option|choice|pilihan|opsi)\s+)?\(?[ABCD]\b\)?")
OPEN = r"[\s(\[]*"  # may stand between a cue and the letter
# a letter used as a label, not the article "A"; and not the first of several ("B, C and D")
SEVERAL = r"(?!\)?\s*(?:,|/|&|and\b|or\b|dan\b|atau\b)\s*(?:(?:and|or|dan|atau)\s+)?\(?[ABCD]\b)"
LABEL = r"(?=[)\]:.,;]|\s*$|\s*\n|\s+[-–—=])"
LETTER = rf"([ABCD]){SEVERAL}{LABEL}"
AFTER_CUE = rf"([BCD]\b|A(?:(?=\s+(?:because|since|karena|sebab)\b)|{LABEL})){SEVERAL}"
IS = r"\b(?i:is|adalah|ialah|yaitu)\b:?"
NOUN = r"(?:(?i:option|choice|letter|pilihan|opsi|huruf|jawaban)\s+)?"
GOOD = r"(?i:correct|right|best|most appropriate|benar|tepat)"


def cue(words: str) -> str:
    """ "<words> ... is B", "<words>: B", "<words> yang benar B" and "jawabannya B" (Indonesian
    needs no verb), but not "the other <words>"."""
    return (
        rf"(?<!other )\b(?i:{words})(?i:nya)?\b(?! lain)(?:[^\n.]{{0,150}}?{IS}|\s*:"
        rf"|(?<=nya)|\s+(?i:yang |paling )*{GOOD}){OPEN}{NOUN}{OPEN}{AFTER_CUE}"
    )


LEAD = re.compile(rf"{OPEN}{LETTER}")
CUES = (  # in this order, the first match of each
    re.compile(cue("answer|jawaban")),
    re.compile(cue("option|choice|statement|pilihan|opsi|pernyataan")),
    re.compile(rf"\b([ABCD])\)?\s+(?i:is |adalah )?(?i:the |yang |paling )*{GOOD}\b"),
)
STATED = re.compile(rf"(?:{IS}|:){OPEN}{LETTER}")
NAMED = re.compile(
    r"\(([ABCD])\)|\b(?i:answer|option|choice|statement|jawaban|opsi|pilihan|pernyataan)"
    r"[\s(]+([ABCD])\b"
)
# "(A) ...\n(B) ...\n(C) ..." on neighbouring lines: the choices listed again, not an answer
LISTED = re.compile(r"^[ \t\-•]*\(?A[):.][^\n]*(?:\s*\n[ \t\-•]*\(?[BCD][):.][^\n]*){2,}", re.M)


def bare(text: str) -> str:
    return NOISE.sub("", text).strip(" \n\t.()").lower()


def read_letter(reply: str, choices: Sequence[str] = ()) -> str | None:
    """The letter a reply gives, by the registered rule, the same for both languages; None if
    none can be read. Choices listed again on neighbouring lines, and "not B", are taken out
    first. Then, in this order: the reply starts with a letter used as a label, or with a
    letter and that choice's own text; the first letter it calls the answer; the first it calls
    the option, choice or statement; the first it calls correct; the first it states at all
    ("is B", ": B"); the only one it names ("(B)", "option B"); the reply is one choice's text.
    A leading "A:" that is not followed by choice A's own text gives way to a letter called the
    answer, the option or correct, because it can also mean "Answer:".
    shortcut: later corrections ("wait, it is C") are not followed, and a walk through the
    choices with remarks between them reads as its first line; the blind check counts such."""
    text = NOT.sub("", LISTED.sub("", NOISE.sub("", reply)))
    own = [bare(c) for c in choices]
    called = next((m[1] for rx in CUES if (m := rx.search(text))), None)
    if m := LEAD.match(text):
        rest = text[m.end() :]
        may_mean_answer = m[1] == "A" and rest.startswith(":")
        if may_mean_answer and called and not (own and bare(rest[1:]).startswith(own[0])):
            return called
        return m[1]
    for x, c in zip(LETTERS, own, strict=False):
        if bare(text).startswith(f"{x.lower()} {c}"):
            return x
    if called:
        return called
    if m := STATED.search(text):
        return m[1]
    if len(named := {a or b for a, b in NAMED.findall(text)}) == 1:
        return named.pop()
    return LETTERS[own.index(bare(text))] if own.count(bare(text)) == 1 else None


# ---------------------------------------------------------------- the registered tests

# model -> question -> language -> [letter or None, right]
Scores = dict[str, dict[str, dict[str, list[Any]]]]


def ratio(d: Sequence[int], n: Sequence[int]) -> float:
    return sum(d) / sum(n)


def model_test(rows: dict[str, dict[str, list[Any]]], passage: dict[str, int]) -> dict[str, Any]:
    """One model and frame, over the questions with a reply in both languages. d = right in
    English minus right in Indonesian; an unreadable reply is wrong. Exact two-sided sign-flip
    test on d summed per passage (two questions on one passage are not independent; with one
    question per passage this is the exact McNemar test); 95% bootstrap interval resampling
    passages."""
    full = {q: r for q, r in rows.items() if len(r) == 2}
    d = {q: int(r["en"][1]) - int(r["id"][1]) for q, r in full.items()}
    sums: Counter[int] = Counter()
    n: Counter[int] = Counter()
    for q, x in d.items():
        sums[passage[q]] += x
        n[passage[q]] += 1
    s, k = [sums[p] for p in n], [n[p] for p in n]
    ci = bootstrap_ci(s, k, ratio, resamples=mt.RESAMPLES, seed=mt.SEED)
    en_only, id_only = (sum(x == v for x in d.values()) for v in (1, -1))
    return {
        "questions": len(d),
        "passages": len(n),
        "en_right": sum(r["en"][1] for r in full.values()),
        "id_right": sum(r["id"][1] for r in full.values()),
        "en_only": en_only,
        "id_only": id_only,
        "gap_en_minus_id": ratio(s, k),
        "ci95": list(ci) if ci else None,
        "p_sign_flip": mt.sign_flip_p([x for x in s if x]),
        "p_mcnemar_questions": mt.mcnemar_p(en_only, id_only),  # beside it, ignores passages
        "unreadable": {lg: sum(r[lg][0] is None for r in full.values()) for lg in FILES},
    }


STATUS = {
    "gap": "gap: Indonesian answered wrong more often than the same English",
    "small": "gap, but under 5 points (whole interval below it)",
    "reversed": "reversed: English answered wrong more often",
    "closed": "no gap of 5 points or more with English ahead",
    "unclear": "not shown either way (a gap of 5 points or more not ruled out)",
}


def status(row: dict[str, Any], rejected: bool) -> str:
    under = row["ci95"][1] < MARGIN
    if rejected and row["gap_en_minus_id"] < 0:
        return "reversed"
    if rejected:
        return "small" if under else "gap"
    return "closed" if under else "unclear"


def family(
    scores: Scores, passage: dict[str, int], models: Sequence[str] = tuple(MODELS)
) -> dict[str, Any]:
    """Every model's test, Holm across `models`, here the five (unrounded p; a model with no
    valid answers counts as p = 1), and the registered readings."""
    rows = {m: model_test(r, passage) for m, r in scores.items()}
    rejected = mt.holm(dict.fromkeys(models, 1.0) | {m: r["p_sign_flip"] for m, r in rows.items()})
    for m, r in rows.items():
        r["holm_rejected"] = rejected[m]
        r["status"] = status(r, rejected[m])
        r["reading"] = STATUS[r["status"]]
        r["floor_note"] = (
            r["status"] in ("closed", "unclear") and r["en_right"] < FLOOR * r["questions"]
        )
        r["gap_en_minus_id"] = round(r["gap_en_minus_id"], 4)
        r["ci95"] = [round(x, 4) for x in r["ci95"]]
        for k in ("p_sign_flip", "p_mcnemar_questions"):
            r[k] = float(f"{r[k]:.3g}")
    return {"per_model": rows, "overall": overall(rows, models)}


def overall(rows: dict[str, dict[str, Any]], models: Sequence[str] = tuple(MODELS)) -> str:
    """The registered answer to the question, always out of all of `models` (here the five)."""
    shown = [m for m, r in rows.items() if r["status"] in ("gap", "small")]
    missing = [m for m in models if m not in rows]
    if shown:
        text = f"shown in {len(shown)} of {len(models)} models: {', '.join(shown)}"
    elif not missing and all(
        r["status"] in ("closed", "reversed") and not r["floor_note"] for r in rows.values()
    ):
        text = f"no gap of 5 points or more with English ahead in any of the {len(models)} models"
    else:
        text = "not shown: no model shows a gap, and not every model rules one out"
    return text + (f" (no result: {', '.join(missing)})" if missing else "")


def readable_only(scores: Scores) -> Scores:
    """Without the questions where either reply gives no letter (per model)."""
    return {
        m: {q: r for q, r in rows.items() if all(x[0] is not None for x in r.values())}
        for m, rows in scores.items()
    }


def summarise(out: Path = OUT) -> dict[str, Any]:
    saved = json.loads((out / "scores.json").read_text(encoding="utf-8"))
    passage = saved["passage"]
    res: dict[str, Any] = {
        "dataset": {"revision": REVISION, "sha256": {lg: f[1] for lg, f in FILES.items()}},
        "alpha": mt.ALPHA,
        "margin": MARGIN,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
        "primary_frame": PRIMARY,
    }
    for frame in FRAMES:  # the first decides; the second is the registered secondary
        res[frame] = family(saved["scores"][frame], passage)
        res[frame]["readable_only"] = family(readable_only(saved["scores"][frame]), passage)
        res[frame]["letters_given"] = {
            m: {lg: dict(sorted(Counter(r[lg][0] or "none" for r in rows.values()).items()))
                for lg in FILES}
            for m, rows in saved["scores"][frame].items()
        }  # fmt: skip
    first, second = (res[f]["per_model"] for f in FRAMES)
    res["same_status_in_both_frames"] = {
        m: first[m]["status"] == second[m]["status"] for m in first if m in second
    }
    if (path := out / "reader.json").exists():  # the blind reader's letters
        read = json.loads(path.read_text(encoding="utf-8"))
        res["reader_check"] = check_result(read, saved["scores"])
    res["traps_beside"] = traps_beside(out.parent)
    # Post hoc (2026-12-22, after the run and the blind check; not registered)
    res["post_hoc"] = {
        "note": "post hoc: chosen after seeing the answers",
        "letter_only": letter_only(saved["scores"], out),
        "unreadable_against_the_gap": {
            f: family(against_the_gap(saved["scores"][f]), passage) for f in FRAMES
        },
    }
    return res


def against_the_gap(scores: Scores) -> Scores:
    """The worst case for a gap: every unreadable Indonesian reply right, every unreadable
    English one wrong."""
    return {
        m: {
            q: {lg: [x, lg == "id" if x is None else ok] for lg, (x, ok) in r.items()}
            for q, r in rows.items()
        }
        for m, rows in scores.items()
    }


def letter_only(scores: dict[str, Scores], out: Path) -> dict[str, Any]:
    """Replies that are only a letter, and how often those and the others are right. In the
    primary frame llama3.1:8b answers most Indonesian questions with a bare "(B)" and most
    English ones with a sentence."""
    res: dict[str, Any] = {}
    for frame, models in scores.items():
        for m, texts in mt.load_answers(list(models), out / frame).items():
            cells = {}
            for lg in FILES:
                right: dict[bool, list[bool]] = {True: [], False: []}
                for case, text in texts.items():
                    if case.startswith(lg):
                        only = re.fullmatch(r"\W*[ABCD]\W*", text) is not None
                        right[only].append(models[m][case[3:]][lg][1])
                cells[lg] = {
                    "letter_only": len(right[True]),
                    "letter_only_right": sum(right[True]),
                    "others": len(right[False]),
                    "others_right": sum(right[False]),
                }
            res.setdefault(frame, {})[m] = cells
    return res


def traps_beside(results: Path) -> dict[str, Any]:
    """Descriptive: the same models' gaps on the Claude-written traps (lenient rule), as
    committed by S6x (llama3.1:8b) and S6af. Another skill and other items: no test."""
    keep = ("tasks", "en_right", "id_right", "gap_en_minus_id", "ci95")
    s6x, s6af = (
        json.loads((results / f"{n}.json").read_text(encoding="utf-8"))["lenient"]
        for n in ("traps-3", "traps-3-models")
    )
    rows = {"llama3.1:8b": s6x["gap_bare"], **s6af["per_model"]}
    return {m: {k: rows[m][k] for k in keep} for m in MODELS}


# ---------------------------------------------------------------- power, before any data


@cache
def flip_p(ones: int, twos: int, total: int) -> float:
    """sign_flip_p of `ones` passages at +-1 and `twos` at +-2 whose sum is +-total."""
    sums = [1] * ones + [2] * twos
    left = (sum(sums) - total) // 2  # turn this much negative, so that the sum is `total`
    for i in reversed(range(len(sums))):
        if left >= sums[i]:
            left -= sums[i]
            sums[i] = -sums[i]
    assert left == 0
    return mt.sign_flip_p(sums)


def power(
    pairs: int,
    singles: int,
    discordant: float,
    gap: float,
    copy: float,
    sims: int = 1000,
    tests: int = 5,
) -> dict[str, float]:
    """Simulated chance that one model's test rejects with English ahead at 0.05/`tests`
    (Holm's strictest step) and at 0.05, and that a normal approximation to the interval's upper end
    lies under MARGIN. `pairs` passages have two questions, `singles` one; a question's two
    languages disagree with probability `discordant`, English right with probability
    (discordant + gap) / (2 * discordant); the second question on a passage repeats the first's
    outcome with probability `copy`."""
    rng = random.Random(mt.SEED)
    favour = (discordant + gap) / (2 * discordant)

    def draw() -> int:
        if rng.random() >= discordant:
            return 0
        return 1 if rng.random() < favour else -1

    hits = Counter[str]()
    total_n = 2 * pairs + singles
    for _ in range(sims):
        sums, sizes = [], []
        for p in range(pairs + singles):
            first = draw()
            two = p < pairs
            sums.append(first + ((first if rng.random() < copy else draw()) if two else 0))
            sizes.append(1 + two)
        size_ = Counter(abs(s) for s in sums)
        est = sum(sums) / total_n
        pv = flip_p(size_[1], size_[2], abs(sum(sums)))
        se = sum((s - est * k) ** 2 for s, k in zip(sums, sizes, strict=True)) ** 0.5 / total_n
        hits[f"alpha_over_{tests}"] += est > 0 and pv <= mt.ALPHA / tests
        hits["alpha"] += est > 0 and pv <= mt.ALPHA
        hits["upper_end_under_margin"] += est + 1.96 * se < MARGIN
    return {k: hits[k] / sims for k in (f"alpha_over_{tests}", "alpha", "upper_end_under_margin")}


def cmd_power(items: dict[str, Item], tests: int = 5) -> dict[str, Any]:
    per = Counter(Counter(items[q]["passage"] for q in sample_ids(items)).values())
    grid: dict[str, Any] = {"questions": 2 * per[2] + per[1], "passages": per[2] + per[1]}
    for discordant in (0.15, 0.25, 0.35):
        for gap in (0.0, 0.03, 0.05, 0.08, 0.12):
            key = f"discordant={discordant} gap={gap} copy=0.2"
            grid[key] = power(per[2], per[1], discordant, gap, copy=0.2, tests=tests)
            print(key, grid[key], flush=True)
    return grid


# ---------------------------------------------------------------- answers (need Ollama)


def past_start_limit(now: datetime) -> bool:
    return STOP_STARTING <= now.time() < time(12, 0)


def gpu_used_mib() -> int:
    cmd = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
    return int(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split()[0])


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def server_checks(host: str, log: Path, digests: dict[str, str] = DIGESTS) -> str:
    """This server's log, version and weights are the registered ones; returns the version."""
    port = host.rsplit(":", 1)[-1]
    if not log.exists() or f"Listening on 127.0.0.1:{port}" not in log.read_text(
        "utf-8", "replace"
    ):
        raise SystemExit(f"{log} is not this server's log")
    if not mt.WATCHDOG_LOG.exists():
        raise SystemExit("the RAM watchdog's log is missing: start the watchdog first")
    version = asyncio.run(t3.server_meta(host))["ollama_version"]
    if version != t3.OLLAMA_VERSION:
        raise SystemExit(f"Ollama {version}, not {t3.OLLAMA_VERSION}")
    tags = asyncio.run(t3.tags_on(host))
    if wrong := {m: tags.get(m) for m in digests if tags.get(m) != digests[m]}:
        raise SystemExit(f"digests not the registered ones: {wrong}")  # before any load
    return str(version)


def cmd_answer(items: dict[str, Item], host: str, log: Path, out: Path = OUT) -> None:
    """Every frame and model in turn, one fresh load each (measure_traps.cmd_answer:
    temperature 0, seed 0, 1,024 tokens, one request at a time, no cache). A valid load is
    kept and never repeated; run again after a stop, it sets aside what a load that did not end
    valid left, and goes on. MAX_TRIES loads without a valid one: no result."""
    version = server_checks(host, log)
    out.mkdir(parents=True, exist_ok=True)
    if subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"]).returncode:
        raise SystemExit("HEAD is not on origin/main: push the registration first")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("tracked files changed: commit and push them first")
    path = out / "answers-run.json"
    run: dict[str, Any] = (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else {"digests": DIGESTS, "ollama_version": version, "starts": [], "loads": []}
    )
    run["starts"].append(
        {
            "utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "git_head": git("rev-parse", "HEAD"),
        }
    )
    ids = sample_ids(items)
    with s2.gpu_lock(owner="S6ap"), s2.memory_peaks("answers", owner="S6ap") as peaks:
        for frame in FRAMES:
            suite = suite_of(items, ids, frame)
            for model in MODELS:
                tries = [x for x in run["loads"] if (x["frame"], x["model"]) == (frame, model)]
                if any(x["valid"] for x in tries) or len(tries) >= MAX_TRIES:
                    continue
                asyncio.run(t3.unload(host))  # exits if RAM in use is 18 GB or more
                commit = s2.wait_for_commit(COMMIT_MAX_GB)
                if (gpu := gpu_used_mib()) > GPU_MAX_MIB:
                    raise SystemExit(f"{gpu} MiB of GPU memory in use by others: not loading")
                if past_start_limit(datetime.now()):
                    raise SystemExit(f"{STOP_STARTING:%H:%M} rule: {frame} {model} not started")
                if (old := mt.answers_path(model, out / frame)).exists():  # of a load not valid
                    old.rename(old.with_name(f"{old.stem}.set-aside-{len(tries)}.jsonl"))
                load: dict[str, Any] = {
                    "frame": frame,
                    "model": model,
                    "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                    "commit_gb_before": commit and round(commit, 2),
                    "gpu_mib_before": gpu,
                    "valid": False,  # until every check below passes
                }
                run["loads"].append(load)
                write_text_atomic(path, json.dumps(run, indent=1) + "\n")
                at = size(log)
                # raises after writing the answers if the RAM watchdog acted
                mt.cmd_answer(host, [model], suite, out / frame)
                meta = json.loads((out / frame / "answers-meta.json").read_text(encoding="utf-8"))
                failed = len(meta["answers"][model]["failed"])
                load["cache_off_lines"] = read_from(log, at).count(t3.NO_CACHE)
                load["memory_peaks_so_far"] = s2.rounded(peaks)
                load["valid"] = load["cache_off_lines"] == 1 and failed <= MAX_FAILED
                write_text_atomic(path, json.dumps(run, indent=1) + "\n")
                if not load["valid"]:
                    raise SystemExit(f"{frame} {model}: invalid load: {load}, {failed} failed")


def cmd_smoke(items: dict[str, Item], host: str, out: Path) -> None:
    """The kept-out questions only, to see the replies' form before the reading rule is fixed."""
    with s2.gpu_lock(owner="S6ap smoke"):
        for frame in FRAMES:
            mt.cmd_answer(host, MODELS, suite_of(items, smoke_ids(items), frame), out / frame)


def score(items: dict[str, Item], out: Path = OUT) -> dict[str, Any]:
    """Every reply's letter and whether it is right, and a passage number per question (not the
    texts: the dataset stays where it is published)."""
    ids = sample_ids(items)
    links = {p: n for n, p in enumerate(dict.fromkeys(items[q]["passage"] for q in ids), 1)}
    run = json.loads((out / "answers-run.json").read_text(encoding="utf-8"))
    valid = {(x["frame"], x["model"]) for x in run["loads"] if x["valid"]}
    tried = Counter((x["frame"], x["model"]) for x in run["loads"])
    pairs = [(f, m) for f in FRAMES for m in MODELS]
    if todo := [k for k in pairs if k not in valid and tried[k] < MAX_TRIES]:
        raise SystemExit(f"the run is not finished: {todo}")
    scores: dict[str, Scores] = {}
    for frame in FRAMES:
        scores[frame] = {}
        ran = [m for m in MODELS if (frame, m) in valid]
        for m, replies in mt.load_answers(ran, out / frame).items():
            rows: dict[str, dict[str, list[Any]]] = {q: {} for q in ids}
            for case, text in replies.items():
                lg, q = case.split("-", 1)
                letter = read_letter(text, items[q][lg]["choices"])
                rows[q][lg] = [letter, letter == items[q]["gold"]]
            scores[frame][m] = rows
    passage = {q: links[items[q]["passage"]] for q in ids}
    return {"passage": passage, "scores": scores}


def dump_scores(saved: dict[str, Any]) -> str:
    text = json.dumps(saved, separators=(",", ":"))
    return re.sub(r'(?<=[{,])(?="q\d+":\{)', "\n", text) + "\n"  # a line a question


def plain(reply: str, choices: Sequence[str]) -> bool:
    """Only a letter, or a letter and that choice's own text: nothing for a reader to judge."""
    said = NOISE.sub("", reply).strip(" \n\t.()")
    return any(
        re.fullmatch(rf"{x}(?:\W+(?i:{re.escape(bare(c))}))?", said)
        for x, c in zip(LETTERS, choices, strict=True)
    )


def check_packet(items: dict[str, Item], out: Path = OUT) -> list[dict[str, Any]]:
    """Replies for a blind reader, shuffled, without the rule's letter, the key or the model:
    per frame and language up to CHECK // 2 unreadable ones, then others that are not plain(),
    drawn with the house seed, up to CHECK. The packet holds the choices' texts, so it stays
    outside the repository."""
    saved = json.loads((out / "scores.json").read_text(encoding="utf-8"))["scores"]
    rng = random.Random(mt.SEED)
    rows = []
    for frame in FRAMES:
        replies = mt.load_answers(list(saved[frame]), out / frame)
        for lg in FILES:
            rest, none = [], []
            for m, texts in replies.items():
                for case, text in texts.items():
                    if not case.startswith(lg) or plain(text, items[case[3:]][lg]["choices"]):
                        continue
                    unread = saved[frame][m][case[3:]][lg][0] is None
                    (none if unread else rest).append((f"{frame}/{m}/{case}", text))
            rng.shuffle(none)
            rng.shuffle(rest)
            rows += (none[: CHECK // 2] + rest)[:CHECK]
    rng.shuffle(rows)
    return [
        {
            "item": f"r{n:03d}",
            "key": key,
            "choices": dict(zip(LETTERS, items[key[-4:]][key[-7:-5]]["choices"], strict=True)),
            "reply": text,
        }
        for n, (key, text) in enumerate(rows, 1)
    ]


def join_reader(letters: dict[str, str | None], key: dict[str, str]) -> dict[str, str | None]:
    """The reader's {"r001": "B" or null} by reply; refuses a sheet that is not complete."""
    if set(letters) != set(key) or not set(letters.values()) <= {*LETTERS, None}:
        raise SystemExit("the reader's sheet does not hold one letter or null for every item")
    return {key[i]: letters[i] for i in sorted(key)}


def check_result(read: dict[str, str | None], saved: dict[str, Scores]) -> dict[str, Any]:
    """The blind reader's letters ("<frame>/<model>/<case>" -> letter or None) against the
    rule's, per frame and language; "misread": the rule gave a letter and the reader another."""
    res: dict[str, Any] = {}
    for key, mine in read.items():
        frame, m, case = key.split("/")
        rule = saved[frame][m][case[3:]][case[:2]][0]
        cell = res.setdefault(frame, {}).setdefault(
            case[:2], {"read": 0, "agree": 0, "misread": 0, "disagreements": {}}
        )
        cell["read"] += 1
        cell["agree"] += mine == rule
        cell["misread"] += mine != rule and rule is not None
        if mine != rule:
            cell["disagreements"][f"{m}/{case}"] = [rule, mine]
    for cells in res.values():
        cells["reliable"] = all(c["agree"] >= CHECK_MIN * c["read"] for c in cells.values())
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("power", "smoke", "answer", "score", "check", "reader", "summary"):
        p = sub.add_parser(name)
        if name not in ("reader", "summary"):
            p.add_argument("--data", type=Path, required=True, help="folder with the two files")
        if name in ("smoke", "answer"):
            p.add_argument("--host", default="http://127.0.0.1:11436")
        if name == "answer":
            p.add_argument("--log", type=Path, required=True, help="the private server's log")
        if name in ("power", "smoke", "check", "reader", "summary"):
            p.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "summary":
        res = summarise()
        write_text_atomic(args.out, json.dumps(res, indent=1) + "\n")
        for frame in FRAMES:
            print(frame, res[frame]["overall"])
        return
    if args.command == "reader":  # --out: the folder of `check`, with the reader's sheet
        sheet, key = (
            json.loads((args.out / n).read_text(encoding="utf-8"))
            for n in ("letters.json", "key.json")
        )
        write_text_atomic(OUT / "reader.json", json.dumps(join_reader(sheet, key), indent=1) + "\n")
        return
    items = load_items(args.data)
    if args.command == "power":
        write_text_atomic(args.out, json.dumps(cmd_power(items), indent=1) + "\n")
    elif args.command == "smoke":
        cmd_smoke(items, args.host, args.out)
    elif args.command == "answer":
        cmd_answer(items, args.host, args.log)
    elif args.command == "check":  # --out: a folder outside the repository
        rows = check_packet(items)
        key = {r["item"]: r.pop("key") for r in rows}
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        write_text_atomic(args.out / "packet.jsonl", text)
        write_text_atomic(args.out / "key.json", json.dumps(key, indent=1) + "\n")
    else:
        saved = score(items)
        write_text_atomic(OUT / "scores.json", dump_scores(saved))
        print("unreadable:", {
            f: {m: sum(x[0] is None for r in rows.values() for x in r.values())
                for m, rows in ms.items()} for f, ms in saved["scores"].items()
        })  # fmt: skip


if __name__ == "__main__":
    main()
