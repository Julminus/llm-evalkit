"""S6aq: S6ap's 877 Belebele questions again, with the answer forced to be one of the four
letters by the server (Ollama's `format`, a JSON schema enum), so no rule has to read a letter
from free text; S6ap's five models and seven more that were already on this PC. Pre-registered
in docs/prereg-belebele-forced.md. Questions, prompt, sample, test and wording are S6ap's
(measure_belebele.py), and so is `--data`: the two files of the pinned revision.

    uv run python scripts/measure_belebele_forced.py power --data <folder> --out docs/results/belebele-forced/power.json
    uv run python scripts/measure_belebele_forced.py smoke --data <folder> --out <scratch folder>
    uv run python scripts/measure_belebele_forced.py answer --data <folder> --log <server log>
    uv run python scripts/measure_belebele_forced.py score --data <folder>    # answers -> scores.json
    uv run python scripts/measure_belebele_forced.py summary --out docs/results/belebele-forced.json  # no data, no model
"""  # noqa: E501

from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import measure_belebele as b
import measure_judge_strict_2 as s2
import measure_traps as mt
import measure_traps_3_models as t3
from measure_family import read_from, size

from evalkit.files import write_text_atomic
from evalkit.providers import OllamaProvider
from evalkit.stats import bootstrap_ci

# /api/tags digests on the private server, read before the registration; smallest first
NEW = {
    "llama3.2:3b": "a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72",
    "qwen2.5:3b": "357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b",
    "gemma3:4b": "68ceab7e468a31c988b44d5a4984a0e21f58c4f7158c6ce29c1804babac38df7",
    "qwen2.5:7b": "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e",
    "sailor2:8b": "f08f378f040abfce5e8bcda0ea6913bbd13e33febd3b4403e75187568e83c6ef",
    "gemma3:12b": "b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3",
    "qwen2.5:14b": "7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6",
}
DIGESTS = b.DIGESTS | NEW
MODELS = list(DIGESTS)
SCHEMA = {"type": "string", "enum": list(b.LETTERS)}  # no word in any language
ORDERS = {"original": 0, "shifted": 2}  # places every choice moves; the first is primary
PRIMARY = "original"
MAX_INVALID = 9  # more replies than this (0.5%) that are not one of the four: not enforced
DEADLINE = datetime(2026, 12, 22, 4, 45)  # PC clock: no load from here on, ever
OUT = Path("docs/results/belebele-forced")  # relative: no local paths in the records


class Forced(OllamaProvider):
    """OllamaProvider with SCHEMA as `format` in every chat request, nothing else changed."""

    def __init__(self, model: str, **kwargs: Any) -> None:
        super().__init__(model, **kwargs)
        post = self._client.post

        async def with_format(url: str, *, json: dict[str, Any]) -> Any:
            return await post(url, json=json | {"format": SCHEMA} if url == "/api/chat" else json)

        self._client.post = with_format  # type: ignore[method-assign, assignment]


def letter_of(reply: str) -> str | None:
    """The letter of a reply that is one of the four JSON strings, None for anything else."""
    try:
        said = json.loads(reply)
    except ValueError:
        return None
    return said if said in SCHEMA["enum"] else None


def shifted(items: dict[str, b.Item], by: int) -> dict[str, b.Item]:
    """The same questions with every choice, and the key, `by` places further round."""
    return {
        q: {
            **i,
            "gold": b.LETTERS[(b.LETTERS.index(i["gold"]) + by) % 4],
            **{
                lg: {**i[lg], "choices": i[lg]["choices"][-by:] + i[lg]["choices"][:-by]}
                for lg in b.FILES
            },
        }
        for q, i in items.items()
    }


# ---------------------------------------------------------------- answers (need Ollama)


def cmd_answer(items: dict[str, b.Item], host: str, log: Path, out: Path = OUT) -> None:
    """Every order and model in turn, one fresh load each, as in S6ap (measure_belebele's
    cmd_answer) but for `format`, the invalid replies and DEADLINE. Run again after a stop, it
    goes on with the loads that are not valid yet, up to b.MAX_TRIES starts each."""
    version = b.server_checks(host, log, DIGESTS)
    if not b.git("branch", "-r", "--contains", "HEAD"):
        raise SystemExit("HEAD is on no remote branch: push the registration first")
    if b.git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("tracked files changed: commit and push them first")
    out.mkdir(parents=True, exist_ok=True)
    path = out / "answers-run.json"
    run: dict[str, Any] = (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else {
            "digests": DIGESTS,
            "ollama_version": version,
            "format": SCHEMA,
            "starts": [],
            "loads": [],
        }
    )
    now = datetime.now(UTC).isoformat(timespec="seconds")
    run["starts"].append({"utc": now, "git_head": b.git("rev-parse", "HEAD")})
    ids = b.sample_ids(items)
    with s2.gpu_lock(owner="S6aq"), s2.memory_peaks("answers", owner="S6aq") as peaks:
        for order, model in todo(run):
            asyncio.run(t3.unload(host))  # exits if RAM in use is 18 GB or more
            commit = s2.wait_for_commit(b.COMMIT_MAX_GB)
            if (gpu := b.gpu_used_mib()) > b.GPU_MAX_MIB:
                raise SystemExit(f"{gpu} MiB of GPU memory in use by others: not loading")
            if datetime.now() >= DEADLINE:
                raise SystemExit(f"past {DEADLINE}: {order} {model} not started, nor any after it")
            if (old := mt.answers_path(model, out / order)).exists():  # of a load not valid
                tries = sum((x["order"], x["model"]) == (order, model) for x in run["loads"])
                old.rename(old.with_name(f"{old.stem}.set-aside-{tries}.jsonl"))
            load: dict[str, Any] = {
                "order": order,
                "model": model,
                "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                "commit_gb_before": commit and round(commit, 2),
                "gpu_mib_before": gpu,
                "valid": False,  # until every check below passes
            }
            run["loads"].append(load)
            write_text_atomic(path, json.dumps(run, indent=1) + "\n")
            at = size(log)
            suite = b.suite_of(shifted(items, ORDERS[order]), ids, b.PRIMARY)
            # raises after writing the answers if the RAM watchdog acted
            mt.cmd_answer(host, [model], suite, out / order, Forced)
            meta = json.loads((out / order / "answers-meta.json").read_text(encoding="utf-8"))
            replies = mt.load_answers([model], out / order)[model].values()
            load["failed"] = len(meta["answers"][model]["failed"])
            load["invalid_replies"] = sum(letter_of(r) is None for r in replies)
            load["cache_off_lines"] = read_from(log, at).count(t3.NO_CACHE)
            load["memory_peaks_so_far"] = s2.rounded(peaks)
            load["valid"] = (
                load["cache_off_lines"] == 1
                and load["failed"] <= b.MAX_FAILED
                and load["invalid_replies"] <= MAX_INVALID
            )
            write_text_atomic(path, json.dumps(run, indent=1) + "\n")
            if not load["valid"]:
                raise SystemExit(f"invalid load: {load}")


def todo(run: dict[str, Any]) -> list[tuple[str, str]]:
    """The loads still to do: no valid one yet and fewer than b.MAX_TRIES started."""
    valid = {(x["order"], x["model"]) for x in run["loads"] if x["valid"]}
    tried = Counter((x["order"], x["model"]) for x in run["loads"])
    pairs = [(o, m) for o in ORDERS for m in MODELS]
    return [k for k in pairs if k not in valid and tried[k] < b.MAX_TRIES]


def score(items: dict[str, b.Item], out: Path = OUT) -> dict[str, Any]:
    """Every reply's letter and whether it is right, and S6ap's passage number per question."""
    run = json.loads((out / "answers-run.json").read_text(encoding="utf-8"))
    if (left := todo(run)) and (datetime.now() < DEADLINE or s2.LOCK.exists()):  # may be running
        raise SystemExit(f"the run is not finished: {left}")
    ids = b.sample_ids(items)
    links = {p: n for n, p in enumerate(dict.fromkeys(items[q]["passage"] for q in ids), 1)}
    valid = {(x["order"], x["model"]) for x in run["loads"] if x["valid"]}
    scores: dict[str, b.Scores] = {}
    for order, by in ORDERS.items():
        here = shifted(items, by)
        ran = [m for m in MODELS if (order, m) in valid]
        scores[order] = {}
        for m, replies in mt.load_answers(ran, out / order).items():
            rows: dict[str, dict[str, list[Any]]] = {q: {} for q in ids}
            for case, text in replies.items():
                lg, q = case.split("-", 1)
                letter = letter_of(text)
                rows[q][lg] = [letter, letter == here[q]["gold"]]
            scores[order][m] = rows
    return {"passage": {q: links[items[q]["passage"]] for q in ids}, "scores": scores}


# ---------------------------------------------------------------- the registered readings

SIZE = {
    "larger": "forcing the answer made the gap larger",
    "smaller": "forcing the answer made the gap smaller",
    "same": "no change in the gap's size shown",
}


def against_free(
    forced: dict[str, dict[str, list[Any]]],
    free: dict[str, dict[str, list[Any]]],
    passage: dict[str, int],
) -> dict[str, Any]:
    """One of S6ap's five: this run against S6ap's free replies to the same prompts, over the
    questions where S6ap's rule read a letter in both languages. The change of the gap is
    (EN - ID) here minus (EN - ID) there, 95% bootstrap over passages."""
    both = [
        q
        for q, r in b.readable_only({"m": free})["m"].items()
        if len(r) == 2 and len(forced.get(q, {})) == 2
    ]

    def gap(rows: dict[str, dict[str, list[Any]]], q: str) -> int:
        return int(rows[q]["en"][1]) - int(rows[q]["id"][1])

    sums: Counter[int] = Counter()
    n: Counter[int] = Counter()
    for q in both:
        sums[passage[q]] += gap(forced, q) - gap(free, q)
        n[passage[q]] += 1
    s, k = [sums[p] for p in n], [n[p] for p in n]
    ci = bootstrap_ci(s, k, b.ratio, resamples=mt.RESAMPLES, seed=mt.SEED)
    assert ci is not None
    size_ = "larger" if ci[0] > 0 else "smaller" if ci[1] < 0 else "same"
    return {
        "questions": len(both),
        "free_right": {lg: sum(free[q][lg][1] for q in both) for lg in b.FILES},
        "forced_right": {lg: sum(forced[q][lg][1] for q in both) for lg in b.FILES},
        "same_letter": {
            lg: sum(forced[q][lg][0] == free[q][lg][0] for q in both) for lg in b.FILES
        },
        "gap_change": round(b.ratio(s, k), 4),
        "ci95": [round(x, 4) for x in ci],
        "reading": SIZE[size_],
    }


def shown_in(models: Sequence[str], rows: dict[str, dict[str, Any]]) -> list[str]:
    """The models that count as shown; a gap wholly under the margin says so."""
    under = {"gap": "", "small": " (under 5 points)"}
    return [m + under[s] for m in models if m in rows and (s := rows[m]["status"]) in under]


def answer_a(rows: dict[str, dict[str, Any]]) -> str:
    """The registered words for S6ap's five models."""
    shown = shown_in(b.MODELS, rows)
    others = [
        f"{m} ({rows[m]['reading']})"
        for m in b.MODELS
        if m in rows and rows[m]["status"] not in ("gap", "small")
    ]
    stands = "S6ap's gap stands with no reading rule involved"
    if len(shown) == len(b.MODELS):
        text = f"{stands}, in all five models: {', '.join(shown)}"
    elif shown:
        text = f"{stands} in {len(shown)} of 5 models: {', '.join(shown)}"
        if others:
            text += f"; not shown with the answer forced in: {', '.join(others)}"
    elif others:
        text = "not shown: with the answer forced, no model with a result shows S6ap's gap: "
        text += ", ".join(others)
    else:
        text = "not answered"
    return text + no_result(b.MODELS, rows)


def answer_b(rows: dict[str, dict[str, Any]]) -> str:
    """The registered words for the seven models that were not picked for a gap."""
    here = {m: rows[m] for m in NEW if m in rows}
    shown = shown_in(list(NEW), rows)
    if shown:
        text = f"shown in {len(shown)} of 7 models that were not picked for a gap: "
        text += ", ".join(shown)
    elif len(here) == len(NEW) and all(
        r["status"] in ("closed", "reversed") and not r["floor_note"] for r in here.values()
    ):
        text = "no gap of 5 points or more with English ahead in any of the seven new models"
    elif not here:
        text = "not answered"
    else:
        text = "not shown in the seven new models, and not ruled out in every one of them"
    return text + no_result(list(NEW), rows)


def no_result(models: Sequence[str], rows: dict[str, Any]) -> str:
    missing = [m for m in models if m not in rows]
    return f" (no result: {', '.join(missing)})" if missing else ""


def order_note(first: dict[str, Any], second: dict[str, Any] | None) -> str:
    if second is None:
        return "the second order has no result: dependence on the order was not checked"
    same = first["status"] == second["status"]
    return "same row in both orders" if same else "depends on the order of the choices"


def one_order(scores: b.Scores, passage: dict[str, int]) -> dict[str, Any]:
    """S6ap's tests and names, Holm across all the models here; the answers to A and B."""
    res = b.family(scores, passage, MODELS)
    rows = res["per_model"]
    del res["overall"]  # two questions here: answer_a, answer_b
    plain = mt.holm(
        dict.fromkeys(MODELS, 1.0) | {m: r["p_mcnemar_questions"] for m, r in rows.items()}
    )
    for m, r in rows.items():
        r["mcnemar_holm_rejected"] = plain[m]  # beside it, ignores passages
        r["invalid"] = r.pop("unreadable")
        r["letters_given"] = {
            lg: dict(
                sorted(Counter(x[lg][0] or "none" for x in scores[m].values() if lg in x).items())
            )
            for lg in b.FILES
        }
    res["answers"] = {"A": answer_a(rows), "B": answer_b(rows)}
    return res


def same_choice(first: b.Scores, second: b.Scores) -> dict[str, dict[str, float]]:
    """How often a model picks the same choice, not the same letter, in both orders."""
    by = ORDERS["shifted"]
    res: dict[str, dict[str, float]] = {}
    for m in first:
        for lg in b.FILES if m in second else ():
            pairs = [
                (first[m][q][lg][0], second[m][q][lg][0])
                for q in first[m]
                if lg in first[m][q] and lg in second[m].get(q, {})
            ]
            hits = sum(
                None not in (x, y) and b.LETTERS[(b.LETTERS.index(x) + by) % 4] == y
                for x, y in pairs
            )
            res.setdefault(m, {})[lg] = round(hits / len(pairs), 4)
    return res


def summarise(out: Path = OUT, s6ap: Path = b.OUT) -> dict[str, Any]:
    saved = json.loads((out / "scores.json").read_text(encoding="utf-8"))
    free = json.loads((s6ap / "scores.json").read_text(encoding="utf-8"))
    passage, scores = saved["passage"], saved["scores"]
    if passage != free["passage"]:
        raise SystemExit("not S6ap's questions and passages")
    res: dict[str, Any] = {
        "dataset": {"revision": b.REVISION, "sha256": {lg: f[1] for lg, f in b.FILES.items()}},
        "format": SCHEMA,
        "alpha": mt.ALPHA,
        "margin": b.MARGIN,
        "resamples": mt.RESAMPLES,
        "seed": mt.SEED,
        "primary_order": PRIMARY,
        **{order: one_order(scores[order], passage) for order in ORDERS},
    }
    first, second = (res[o]["per_model"] for o in ORDERS)
    res["order_notes"] = {m: order_note(first[m], second.get(m)) for m in first}
    res["same_choice_in_both_orders"] = same_choice(*(scores[o] for o in ORDERS))
    res["against_s6ap_free_replies"] = {
        m: against_free(scores[PRIMARY][m], free["scores"][b.PRIMARY][m], passage)
        for m in b.MODELS
        if m in scores[PRIMARY]
    }
    return res


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("power", "smoke", "answer", "score", "summary"):
        p = sub.add_parser(name)
        if name != "summary":
            p.add_argument("--data", type=Path, required=True, help="folder with the two files")
        if name in ("smoke", "answer"):
            p.add_argument("--host", default="http://127.0.0.1:11436")
        if name == "answer":
            p.add_argument("--log", type=Path, required=True, help="the private server's log")
        if name in ("power", "smoke", "summary"):
            p.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.command == "summary":
        res = summarise()
        write_text_atomic(args.out, json.dumps(res, indent=1) + "\n")
        for order in ORDERS:
            print(order, res[order]["answers"])
        return
    items = b.load_items(args.data)
    if args.command == "power":
        grid = b.cmd_power(items, tests=len(MODELS))
        write_text_atomic(args.out, json.dumps(grid, indent=1) + "\n")
    elif args.command == "smoke":  # the 23 kept-out questions only
        with s2.gpu_lock(owner="S6aq smoke"):
            for order, by in ORDERS.items():
                suite = b.suite_of(shifted(items, by), b.smoke_ids(items), b.PRIMARY)
                mt.cmd_answer(args.host, MODELS, suite, args.out / order, Forced)
    elif args.command == "answer":
        cmd_answer(items, args.host, args.log)
    else:
        write_text_atomic(OUT / "scores.json", b.dump_scores(score(items)))


if __name__ == "__main__":
    main()
