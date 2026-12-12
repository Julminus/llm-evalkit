"""scripts/measure_isolate_live.py: the sent order, the log mapping and the comparison of saved
runs, on mock-judge runs of the real commands (no model)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_isolate_live as mil
finally:
    sys.path.remove(str(ROOT / "scripts"))


def mock_run(command: str, out: Path, condition: str, problems: list[str] | None = None) -> None:
    """The command as `run` sends it, with the mock judge, plus a hand-made server-log.json."""
    cmd = [sys.executable, "-m", "evalkit", command, str(mil.SUITE), *mil.ARGS[command]]
    cmd += ["-j", "mock", "-c", "1", "--no-cache", "--out", str(out), "--run-id", condition]
    subprocess.run(cmd, cwd=ROOT, capture_output=True, check=False)
    manifest = json.loads((out / condition / "manifest.json").read_text(encoding="utf-8"))
    n = manifest["counts"]["requests"]
    log = {"model loads": 1, "prompt cache is disabled": 1, "prompt cache is enabled": 0}
    log |= {"requests": n, "requests in the manifest": n}
    log["cached n_tokens per request"] = [0] * n  # the mock re-asks: 3 requests per judgment
    log["problems"] = [] if problems is None else problems
    (out / condition / "server-log.json").write_text(json.dumps(log), encoding="utf-8")


def test_sent_order_queues_re_asks_and_second_orders_behind_everything_waiting() -> None:
    c = {"en-01#0": 1, "en-01#1": 2, "id-01#0": 1}
    assert mil.sent_order("consistency", "O1", c) == ["en-01#0", "en-01#1", "id-01#0", "en-01#1"]
    assert mil.sent_order("consistency", "R", c) == ["id-01#0", "en-01#0", "en-01#1", "en-01#1"]
    p = {"en-01/a": 1, "en-01/b": 1, "id-01/a": 2, "id-01/b": 1}
    # every A-first order goes out before any B-first one; a re-ask of id-01/a delays id-01/b
    assert mil.sent_order("pairwise", "O1", p) == [
        "en-01/a",
        "id-01/a",
        "en-01/b",
        "id-01/a",
        "id-01/b",
    ]
    assert mil.sent_order("pairwise", "IR", p)[:3] == ["id-01/a", "en-01/a", "id-01/a"]
    with pytest.raises(ValueError, match="not in the suite"):
        mil.sent_order("pairwise", "O1", {"xx-99/a": 1})


def test_shared_start_skips_throwaways_and_re_asks_and_checks_prompt_lengths() -> None:
    runs = {"en-01/a": {"requests": 1, "input_tokens": 900}}
    runs["en-01/b"] = {"requests": 1, "input_tokens": 950}
    log = {mil.CACHED: [0, 208], mil.PROMPT_TOKENS: [900, 950]}
    assert mil.shared_start("pairwise", "O1", runs, log) == {"en-01/a": 0, "en-01/b": 208}
    isolated = {mil.CACHED: [0, 5, 5, 5], mil.PROMPT_TOKENS: [20, 900, 20, 950]}
    assert mil.shared_start("pairwise", "I1", runs, isolated) == {"en-01/a": 5, "en-01/b": 5}
    assert mil.shared_start("pairwise", "O1", runs, {mil.CACHED: [0, 208, 9]}) is None
    with pytest.raises(ValueError, match="prompt lengths don't match"):  # sent B first: wrong
        mil.shared_start("pairwise", "O1", runs, {**log, mil.PROMPT_TOKENS: [950, 900]})
    # a re-ask: only its first request's shared start counts; its prompt lengths add up
    runs["en-01/a"] = {"requests": 2, "input_tokens": 1810}
    reask = {mil.CACHED: [0, 900, 208], mil.PROMPT_TOKENS: [900, 910, 950]}  # a, a again, b
    assert mil.shared_start("pairwise", "O1", runs, reask) == {"en-01/a": 0, "en-01/b": 208}


def test_check_counts_the_manifest_requests_twice_with_isolate() -> None:
    log = {"model loads": 1, "prompt cache is disabled": 1, "prompt cache is enabled": 0}
    assert mil.check("I1", {**log, "requests": 200}, "", None, 100) == []
    assert mil.check("O1", {**log, "requests": 200}, "", None, 100) == ["200 requests in the log"]


@pytest.mark.parametrize("command", ["consistency", "pairwise"])
def test_analyse_compares_saved_runs_and_refuses_invalid_ones(command: str, tmp_path: Path) -> None:
    out = tmp_path / command
    mock_run(command, out, "O1")
    mock_run(command, out, "O2")
    res = mil.analyse(tmp_path)[command]
    n = 100 if command == "consistency" else 80
    pair = res["pairs"]["O1 vs O2"]
    assert (pair["judgments"], pair["replies identical"], pair["parsed result identical"]) == (
        n,
        n,
        n,
    )
    assert res["judgments whose shared start differs from O1's"] == {"O2": []}
    if command == "pairwise":
        assert res["verdicts identical, per case"] == {"O1 vs O2": 40}
    mock_run(command, out, "R", problems=["the memory watchdog acted"])
    with pytest.raises(SystemExit, match=r"\['R'\]"):
        mil.analyse(tmp_path)


def test_compare_counts_replies_and_parsed_results_apart() -> None:
    a = {"x#0": {"replies": ["r1"], "parsed": 1}, "x#1": {"replies": ["r2"], "parsed": 2}}
    b = {"x#0": {"replies": ["r1"], "parsed": 1}, "x#1": {"replies": ["r3"], "parsed": 2}}
    res = mil.compare(a, b)
    assert res["replies identical"] == 1
    assert res["parsed result identical"] == 2
    assert res["replies different"] == ["x#1"]
    with pytest.raises(ValueError, match="different judgments"):
        mil.compare(a, {"x#0": a["x#0"]})


def test_reread_splits_the_log_by_saved_request_counts(tmp_path: Path) -> None:
    load = 'msg="starting llama-server"\nprompt cache is enabled\n'
    req = (
        "task {t} | new prompt, n_ctx_slot = 4096, task.n_tokens = 99\n"
        "task {t} | cached n_tokens = {n}\ntask {t} | cached n_tokens = {m}\n"
        "task {t} | stop processing\n"
    )
    restore = "load:  - found better prompt with f_keep = 0.9, f_sim = 1.000\n"
    log = tmp_path / "server.log"
    text = "noise\n" + load + req.format(t=1, n=0, m=512) + req.format(t=2, n=7, m=519)
    log.write_text(text + restore + req.format(t=3, n=98, m=98), encoding="utf-8")
    on = {"prompt cache is disabled": 0, "prompt cache is enabled": 1, "problems": []}
    zero = {k: 0 for k in mil.log_summary("") if k not in on and k != mil.PROMPT_TOKENS}
    for c, loads, n, restores in (("H1", 1, 2, 0), ("H2", 0, 1, 1)):
        (tmp_path / "pairwise" / c).mkdir(parents=True)
        saved = {**zero, **on, "model loads": loads, "prompt cache is enabled": loads}
        saved |= {"requests": n, mil.CACHED: [0, 512, 7, 519][: 2 * n]}
        saved["restores from the prompt cache (found better prompt)"] = restores
        saved["restores of an identical prompt (f_sim 1.000)"] = restores
        (tmp_path / "pairwise" / c / "server-log.json").write_text(json.dumps(saved))
    mil.reread("pairwise", ["H1", "H2"], log, 0, out=tmp_path)
    h1 = json.loads((tmp_path / "pairwise" / "H1" / "server-log.json").read_text())
    h2 = json.loads((tmp_path / "pairwise" / "H2" / "server-log.json").read_text())
    assert (h1[mil.CACHED], h2[mil.CACHED], h2[mil.PROMPT_TOKENS]) == ([0, 7], [98], [99])
    assert h2[mil.REREAD]
    path = tmp_path / "pairwise" / "H1" / "server-log.json"
    path.write_text(json.dumps({**h1, "requests": 1}))  # one request less: H1 loses a restore
    with pytest.raises(SystemExit, match="doesn't match the saved run"):
        mil.reread("pairwise", ["H1", "H2"], log, 0, out=tmp_path)
