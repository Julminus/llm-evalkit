"""scripts/measure_answer_order.py: the reversed suite, the log reading and the validity
check, on hand-made input (no model)."""

import json
import shutil
import sys
from pathlib import Path

import pytest

from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import measure_answer_order as mao
finally:
    sys.path.remove(str(ROOT / "scripts"))

LOG = """time=x level=INFO msg="starting llama-server" cmd="llama-server.exe -np 1"
srv    load_model: prompt cache is disabled - use `--cache-ram N` to enable it
slot   operator(): id  0 | task 0 | new prompt, n_ctx_slot = 4096, n_keep = 4, task.n_tokens = 88
slot   operator(): id  0 | task 0 | cached n_tokens = 0, memory_seq_rm [0, end)
slot   operator(): id  0 | task 68 | new prompt, n_ctx_slot = 4096, n_keep = 4, task.n_tokens = 113
slot   operator(): id  0 | task 68 | cached n_tokens = 24, memory_seq_rm [24, end)
slot   operator(): id  0 | task 68 | cached n_tokens = 536, memory_seq_rm [536, end)
slot   operator(): id  0 | task 90 | new prompt, n_ctx_slot = 4096, n_keep = 4, task.n_tokens = 113
slot   operator(): id  0 | task 90 | need to evaluate at least 1 token for each active slot
slot   operator(): id  0 | task 90 | n_past was set to 112
slot   operator(): id  0 | task 90 | cached n_tokens = 112, memory_seq_rm [112, end)
srv  get_available: found better prompt with f_sim = 1.000 > f_sim_cur = 0.2
srv  get_available: found better prompt with f_sim = 0.275 > f_sim_cur = 0.1
"""


def test_reversed_suite_is_the_same_cases_in_reverse_order(tmp_path: Path) -> None:
    dst = mao.write_reversed_suite(src=ROOT / mao.SUITE, dst=tmp_path / "rev.yaml")
    a, b = load_suite(ROOT / mao.SUITE), load_suite(dst)
    assert [c.id for c in b.cases] == [c.id for c in a.cases][::-1]
    assert b.name == a.name
    assert len(b.cases) == 40


def test_log_summary_counts_loads_requests_reuse_and_restores() -> None:
    s = mao.log_summary(LOG)
    assert s["model loads"] == 1
    assert s["prompt cache is disabled"] == 1
    assert s["prompt cache is enabled"] == 0
    assert s["requests"] == 3
    assert s["cached n_tokens per request"] == [0, 24, 112]
    assert s["restores from the prompt cache (found better prompt)"] == 2
    assert s["restores of an identical prompt (f_sim 1.000)"] == 1


def test_check_wants_one_load_when_fresh_none_when_warm_the_right_cache_and_a_quiet_watchdog() -> (
    None
):
    ok = {"model loads": 1, "prompt cache is disabled": 1, "prompt cache is enabled": 0}
    ok["requests"] = 80
    assert mao.check("I1", ok, "peak RAM 15 GB") == []
    assert mao.check("O1", ok, "") == ["80 requests in the log"]
    on = {"model loads": 1, "prompt cache is disabled": 0, "prompt cache is enabled": 1}
    on["requests"] = 40
    assert mao.check("H1", on, "") == []
    assert mao.check("H2", on, "") == ["1 model loads, expected 0"]
    # a cache-off condition on a server whose cache is on, and the reverse, are both refused
    assert mao.check("O1", on, "") == [
        "'prompt cache is disabled' on 0 loads",
        "'prompt cache is enabled' on 1 loads",
    ]
    assert mao.check("H1", {**on, "prompt cache is enabled": 0}, "") == [
        "'prompt cache is enabled' on 0 loads"
    ]
    assert mao.check("H1", on, "LIMIT: RAM 27.5 GB") == ["the memory watchdog acted"]
    # H2 must run on H1's server; saved runs from before these fields existed are not checked
    h1 = {**on, "host": "http://127.0.0.1:11436", "server log": "a.log"}
    h2 = {**h1, "model loads": 0, "prompt cache is enabled": 0}
    assert mao.check("H2", h2, "", h1) == []
    assert mao.check("H2", {**h2, "host": "http://127.0.0.1:11435"}, "", h1) == [
        "host 'http://127.0.0.1:11435', H1's was 'http://127.0.0.1:11436'"
    ]
    old = {k: v for k, v in on.items() if k != "prompt cache is enabled"}
    assert mao.check("H1", old, "") == []
    assert mao.check("H2", {**old, "model loads": 0}, "", h1) == []


def test_compare_and_analyse_on_saved_runs(tmp_path: Path) -> None:
    def save(run: str, problems: list[str] | None = None, loads: int = 1, **answers: str) -> None:
        (tmp_path / run).mkdir()
        rows = [{"id": i, "response": t} for i, t in answers.items()]
        (tmp_path / run / "responses.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
        )
        if problems is not None:
            log = {"model loads": loads, "prompt cache is disabled": loads, "requests": 40}
            log |= {"cached n_tokens per request": [0] * 40, "problems": problems}
            (tmp_path / run / "server-log.json").write_text(json.dumps(log), encoding="utf-8")

    save("O1", [], a="x", b="y")
    save("O2", [], a="x", b="z")
    save("F0", a="x", b="y")
    out = mao.analyse(out=tmp_path, f0=tmp_path / "F0")
    assert out["pairs"] == {
        "O1 vs O2": {"cases": 2, "identical": 1, "different": ["b"]},
        "F0 vs O1": {"cases": 2, "identical": 2, "different": []},
    }
    assert out["cases whose shared start differs from O1's"] == {"O2": []}
    assert out["checks the saved summaries could not run (fields added later)"] == {
        c: list(mao.LATER_FIELDS) for c in ("O1", "O2")
    }
    with pytest.raises(ValueError, match="different cases"):
        mao.compare({"a": "x"}, {"b": "x"})
    save("R", ["the memory watchdog acted"], a="x", b="y")
    with pytest.raises(SystemExit, match=r"\['R'\]"):
        mao.analyse(out=tmp_path, f0=tmp_path / "F0")
    (tmp_path / "R" / "server-log.json").unlink()  # answers but no log: unchecked, refused
    with pytest.raises(SystemExit, match=r"\['R'\]"):
        mao.analyse(out=tmp_path, f0=tmp_path / "F0")
    shutil.rmtree(tmp_path / "R")
    # saved as valid, but the current check refuses it (two loads): re-checked, refused
    save("I1", [], loads=2, a="x", b="y")
    with pytest.raises(SystemExit, match=r"\['I1'\]"):
        mao.analyse(out=tmp_path, f0=tmp_path / "F0")
    shutil.rmtree(tmp_path / "I1")
    # no host in the saved summaries: each run's manifest says it, and H2 must be on H1's
    for run, loads, port in (("H1", 1, 11436), ("H2", 0, 11435)):
        save(run, [], loads=loads, a="x", b="y")
        log = json.loads((tmp_path / run / "server-log.json").read_text(encoding="utf-8"))
        log["prompt cache is disabled"] = 0
        (tmp_path / run / "server-log.json").write_text(json.dumps(log), encoding="utf-8")
        manifest = {"provider": {"host": f"http://127.0.0.1:{port}"}}
        (tmp_path / run / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"\['H2'\]"):
        mao.analyse(out=tmp_path, f0=tmp_path / "F0")
    (tmp_path / "H2" / "manifest.json").write_text(
        json.dumps({"provider": {"host": "http://127.0.0.1:11436"}}), encoding="utf-8"
    )
    out = mao.analyse(out=tmp_path, f0=tmp_path / "F0")
    assert out["host taken from the run's manifest (not in its server-log.json)"] == ["H1", "H2"]


def test_run_stops_before_evalkit_when_a_log_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mao, "WATCHDOG_LOG", tmp_path / "missing-watchdog.log")
    monkeypatch.setattr(mao, "unload", lambda host: pytest.fail("ran past the log check"))
    (tmp_path / "server.log").write_text("", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"missing-watchdog\.log does not exist"):
        mao.run("O1", "http://127.0.0.1:1", tmp_path / "server.log")


def test_shared_start_maps_log_entries_to_cases_in_the_order_sent() -> None:
    ids = ["a", "b", "c"]
    assert mao.shared_start("O1", ids, [0, 24, 26]) == {"a": 0, "b": 24, "c": 26}
    assert mao.shared_start("R", ids, [0, 24, 26]) == {"c": 0, "b": 24, "a": 26}
    # --isolate: throwaway, case, throwaway, case...; only the cases' entries count
    assert mao.shared_start("IR", ids, [0, 24, 24, 25, 24, 26]) == {"c": 24, "b": 25, "a": 26}
    with pytest.raises(ValueError, match="2 case requests"):
        mao.shared_start("O1", ids, [0, 24])
