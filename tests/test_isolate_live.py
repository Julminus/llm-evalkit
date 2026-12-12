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


def test_sent_order_reverses_cases_but_not_samples_or_pair_orders() -> None:
    c = {"en-01#0", "en-01#1", "id-01#0", "id-01#1"}
    assert mil.sent_order("consistency", "O1", c) == ["en-01#0", "en-01#1", "id-01#0", "id-01#1"]
    assert mil.sent_order("consistency", "R", c) == ["id-01#0", "id-01#1", "en-01#0", "en-01#1"]
    p = {"en-01/a", "en-01/b", "id-01/a", "id-01/b"}
    assert mil.sent_order("pairwise", "IR", p) == ["id-01/a", "id-01/b", "en-01/a", "en-01/b"]
    with pytest.raises(ValueError, match="not in the suite"):
        mil.sent_order("pairwise", "O1", {"xx-99/a"})


def test_shared_start_skips_throwaways_and_re_asks() -> None:
    one = {"en-01/a": 1, "en-01/b": 1}
    assert mil.shared_start("pairwise", "O1", one, [0, 900]) == {"en-01/a": 0, "en-01/b": 900}
    assert mil.shared_start("pairwise", "I1", one, [0, 4, 4, 4]) == {"en-01/a": 4, "en-01/b": 4}
    assert mil.shared_start("pairwise", "O1", one, [0, 900, 950]) is None  # more than sent
    # a re-ask: its second request is skipped; the next judgment's first one counts
    reask = {"en-01/a": 2, "en-01/b": 1}
    assert mil.shared_start("pairwise", "O1", reask, [0, 950, 900]) == {
        "en-01/a": 0,
        "en-01/b": 900,
    }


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


def test_reread_replaces_the_shared_starts_only_when_the_log_stretch_matches(
    tmp_path: Path,
) -> None:
    load = 'msg="starting llama-server"\nprompt cache is disabled\n'
    req = "task {t} | new prompt, n_ctx_slot = 4096\ntask {t} | cached n_tokens = {n}\n"
    log = tmp_path / "server.log"
    log.write_text(
        "noise\n" + load + req.format(t=1, n=0) + load + req.format(t=2, n=7), encoding="utf-8"
    )
    for c, cached in (("O1", [0, 512]), ("R", [9])):
        (tmp_path / "pairwise" / c).mkdir(parents=True)
        saved = {"model loads": 1, "prompt cache is disabled": 1, "prompt cache is enabled": 0}
        saved |= {"requests": 1, "cached n_tokens per request": cached, "problems": []}
        saved |= {k: 0 for k in mil.log_summary("") if k not in saved}
        (tmp_path / "pairwise" / c / "server-log.json").write_text(json.dumps(saved))
    mil.reread("pairwise", ["O1", "R"], log, 0, out=tmp_path)
    o1 = json.loads((tmp_path / "pairwise" / "O1" / "server-log.json").read_text())
    r = json.loads((tmp_path / "pairwise" / "R" / "server-log.json").read_text())
    assert (o1[mil.CACHED], r[mil.CACHED], r[mil.REREAD]) == ([0], [7], True)
    path = tmp_path / "pairwise" / "R" / "server-log.json"
    path.write_text(json.dumps({**r, "requests": 2}))  # the saved run sent 2: wrong stretch
    with pytest.raises(SystemExit, match=r"doesn't match the saved run: \['requests'\]"):
        mil.reread("pairwise", ["R"], log, 1, out=tmp_path)
