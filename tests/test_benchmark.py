"""Regression guard: the benchmark numbers docs/studies.md publishes, from the saved answers.

``examples/responses/benchmark-*.jsonl`` are qwen2.5:7b's and llama3.1:8b's answers to
``examples/suites/benchmark.yaml`` (``scripts/measure_benchmark.py``). If a change to
the checks, the suite or the answer parser moves these numbers, this test says so;
re-run ``measure_benchmark.py --summary`` and update docs/studies.md and the README with it.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest

from evalkit.checks import Status
from evalkit.evaluate import check_suite, load_responses
from evalkit.schema import load_suite

ROOT = Path(__file__).resolve().parents[1]
SUITE = load_suite(ROOT / "examples" / "suites" / "benchmark.yaml")
sys.path.insert(0, str(ROOT / "scripts"))  # the script imports its sibling measure_report
try:
    import measure_benchmark
    import measure_report
    from measure_benchmark import final_answer, is_correct, summary
finally:
    sys.path.remove(str(ROOT / "scripts"))


def answers(model: str) -> dict[str, str]:
    return load_responses(ROOT / "examples" / "responses" / f"benchmark-{model}.jsonl")


@pytest.mark.parametrize(
    ("model", "passed", "failed", "skipped"),
    [("qwen2.5-7b", 36, 3, 1), ("llama3.1-8b", 31, 7, 2)],
)
def test_check_results(model: str, passed: int, failed: int, skipped: int) -> None:
    counts = check_suite(SUITE, answers(model)).counts
    assert (counts[Status.PASS], counts[Status.FAIL], counts[Status.SKIP]) == (
        passed,
        failed,
        skipped,
    )


@pytest.mark.parametrize(
    ("model", "right"),
    [
        ("qwen2.5-7b", {"en-price-change", "en-weekday", "en-letter-count", "en-mangoes",
                        "id-price-change", "id-mangoes"}),
        ("llama3.1-8b", {"en-weekday", "en-mangoes", "id-price-change", "id-mangoes"}),
    ],
)  # fmt: skip
def test_reasoning_trap_answers(model: str, right: set[str]) -> None:
    texts = answers(model)
    traps = [c for c in SUITE.cases if "reasoning-trap" in c.tags]
    assert {c.id for c in traps if is_correct(c, final_answer(texts[c.id]))} == right


@pytest.mark.parametrize(
    ("ending", "is_own_sentence"),
    [
        ("It is BPA-free. Free shipping across Java.", True),
        ("It is **BPA-free.** Free shipping across Java.", True),
        ("It is “BPA-free.” **Free shipping across Java.**", True),
        ("It is BPA-free! \U0001f4a7 Free shipping across Java.", True),
        ("It is BPA-free.\n\n> Free shipping across Java.\n", True),
        ("Order now, with Free shipping across Java.", False),
        ("Order today and enjoy free shipping across Java.", False),
        ("Best of all: Free shipping across Java.", False),
    ],
)
def test_the_last_sentence_check(ending: str, is_own_sentence: bool) -> None:
    case = SUITE.case("en-product")
    [last] = [c for c in case.constraints if c.type == "regex"]
    assert last.check(f"A 600 ml stainless steel bottle. {ending}").passed is is_own_sentence


def test_answer_parser() -> None:
    price, clock, day = (SUITE.case(i) for i in ("en-price-change", "id-time-zone", "en-weekday"))
    assert final_answer("x\n**Answer:** Rp 100.000\n") == "Rp 100.000"
    assert final_answer("Jawaban: 1\nJawaban: 2") == "2"  # the last label counts
    assert final_answer("The final answer is: $\\boxed{100000}$") is None
    assert is_correct(price, "Rp 100,000")
    assert is_correct(price, "100000 rupiah")
    assert not is_correct(price, "Rp 96.000")
    assert not is_correct(price, None)
    assert is_correct(clock, "11.00 WIT")
    assert is_correct(clock, "11:00")
    assert not is_correct(clock, "10.00")
    assert is_correct(day, "**Monday**")
    assert not is_correct(day, "Mondays")
    # Working or a unit beside the result (post-S6 review): the value anywhere on the line.
    assert is_correct(clock, "09.00 WIB = 11.00 WIT")
    assert is_correct(clock, "11:00 WIT (UTC+9)")
    assert is_correct(price, "Rp 100.000 (96.000 / 0.96)")
    assert is_correct(SUITE.case("en-mangoes"), "12 - 3 + 6 = 15")
    assert is_correct(SUITE.case("en-mangoes"), "15 mangoes (12 - 3 + 6)")
    assert is_correct(day, "It will be Monday.")
    assert is_correct(SUITE.case("id-weekday"), "Pada hari Senin")
    # The documented limit: a hedged line counts as right.
    assert is_correct(day, "Thursday, not Monday")


def test_summary_prints_the_published_numbers(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    data = json.loads((ROOT / "docs" / "results" / "benchmark-s6.json").read_text("utf-8"))
    monkeypatch.chdir(ROOT)  # the script's paths are relative to the repository root
    summary(data)
    out = capsys.readouterr().out
    for line in [
        "| qwen2.5:7b | all | en | 20 | 3.85 | 4.62 | 4.57 | 4.00 |",
        "| qwen2.5:7b | all | id | 20 | 3.60 | 4.38 | 4.71 | 4.07 |",
        "| llama3.1:8b | all | en | 20 | 3.30 | 4.00 | 4.64 | 3.86 |",
        "| llama3.1:8b | all | id | 20 | 3.00 | 3.23 | 4.21 | 2.93 |",
        "instruction_following: n=40, exact 12, within one 33, quadratic kappa 0.355",
        "reasoning_quality: n=26, exact 14, within one 22, quadratic kappa 0.724",
        "hallucination (judge): both 7, judge only [], labels only",
        "qwen2.5:7b: answers identical 40/40",
    ]:
        assert line in out
    assert "note:" not in out  # the labels are about the labelled model's answers


def test_summary_reads_the_models_from_the_file(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run of another model (``--models``) has no labels and no earlier run to compare."""
    s6 = json.loads((ROOT / "docs" / "results" / "benchmark-s6.json").read_text("utf-8"))
    data = {
        "meta": {**s6["meta"], "models": ["other:9b"]},
        "generated": {"other:9b": s6["generated"]["llama3.1:8b"]},
        "judged": {"other:9b": s6["judged"]["llama3.1:8b"]},
    }
    monkeypatch.chdir(ROOT)
    summary(data)
    out = capsys.readouterr().out
    assert "| group | other:9b en | other:9b id |" in out
    assert "| other:9b | all | id | 20 | 3.00 | 3.23 | 4.21 | 2.93 |" in out
    assert "llama3.1:8b" not in out
    assert "qwen2.5:7b" not in out
    assert "## Against" not in out  # benchmark-s6-before-review.json has no other:9b
    assert "## Judge vs" not in out  # the labels are qwen2.5:7b's answers


def test_measure_writes_beside_the_results_file(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict[str, Any] = {}

    async def run_meta(host: str, models: list[str]) -> dict[str, Any]:
        return {"models": models}

    async def generate(suite: object, host: str, **kw: Any) -> str:
        calls["generate"] = kw
        return "generated"

    async def judge_all(suite: object, generated: str, host: str, **kw: Any) -> str:
        calls["judge"] = kw
        return "judged"

    def write_report(suite: object, models: list[str], out_dir: Path) -> str:
        calls["report"] = (models, out_dir)
        return "report"

    for name, fake in [
        ("run_meta", run_meta),
        ("generate", generate),
        ("judge_all", judge_all),
        ("write_report", write_report),
    ]:
        monkeypatch.setattr(measure_benchmark, name, fake)
    monkeypatch.setattr(measure_benchmark.shutil, "rmtree", lambda *a, **k: None)
    monkeypatch.chdir(ROOT)
    out = Path("docs/results/benchmark-s6-gemma.json")
    data = asyncio.run(measure_benchmark.measure("h", out, ["gemma3:12b"]))
    run_dir = Path("docs/results/benchmark-s6-gemma")
    where = {"work": Path("runs/benchmark-s6-gemma"), "models": ["gemma3:12b"], "answers": run_dir}
    assert calls == {
        "generate": where,
        "judge": {**where, "out_dir": run_dir},
        "report": (["gemma3:12b"], run_dir),
    }
    assert data["meta"]["models"] == ["gemma3:12b"]
    assert data["report"] == "report"
    # The S6 run's own results file still maps to the S6 directory.
    asyncio.run(measure_benchmark.measure("h", Path("docs/results/benchmark-s6.json")))
    assert calls["report"] == (measure_benchmark.MODELS, measure_benchmark.OUT)
    assert calls["generate"]["answers"] == Path("examples/responses")  # what the tests read
    assert calls["generate"]["work"] == Path("runs/benchmark-s6")
    # An absolute --out to the S6 file is still the S6 run.
    asyncio.run(measure_benchmark.measure("h", (ROOT / "docs/results/benchmark-s6.json")))
    assert calls["generate"]["answers"] == Path("examples/responses")
    assert calls["report"] == (measure_benchmark.MODELS, measure_benchmark.OUT)


def test_a_missing_against_file_is_an_error(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(ROOT)
    argv = ["measure_benchmark.py", "--summary", "docs/results/benchmark-s6.json"]
    monkeypatch.setattr(sys, "argv", [*argv, "--against", "docs/results/no-such.json"])
    with pytest.raises(SystemExit):
        measure_benchmark.main()
    assert "--against: no such file" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", [*argv, "--against", "docs/results"])  # a folder
    with pytest.raises(SystemExit):
        measure_benchmark.main()
    assert "--against: no such file" in capsys.readouterr().err


def test_a_run_diffs_against_the_file_it_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    got: dict[str, Any] = {}

    async def measure(host: str, out: Path, models: list[str]) -> dict[str, Any]:
        return {"meta": {"models": models}}

    monkeypatch.setattr(measure_benchmark, "measure", measure)
    monkeypatch.setattr(measure_benchmark, "summary", lambda data, against: got.update(a=against))
    earlier, out = tmp_path / "earlier.json", tmp_path / "new.json"
    earlier.write_text("{}", "utf-8")
    argv = ["measure_benchmark.py", "--out", str(out), "--against", str(earlier)]
    monkeypatch.setattr(sys, "argv", argv)
    measure_benchmark.main()
    assert got == {"a": earlier}
    assert json.loads(out.read_text("utf-8")) == {"meta": {"models": measure_benchmark.MODELS}}
    monkeypatch.setattr(sys, "argv", [*argv[:3], "--against", str(out)])  # its own output
    with pytest.raises(SystemExit):
        measure_benchmark.main()


def test_run_meta_records_each_model_digest() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "0.0.1"})
        tags = [{"name": "gemma3:12b", "digest": "abc"}, {"name": "qwen2.5:14b", "digest": "def"}]
        return httpx.Response(200, json={"models": tags})

    real = httpx.AsyncClient

    def client(**kw: Any) -> httpx.AsyncClient:
        return real(transport=httpx.MockTransport(handler), **kw)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(measure_benchmark.httpx, "AsyncClient", client)
        mp.setattr(measure_benchmark, "gpu_info", lambda: "gpu")
        meta = asyncio.run(measure_benchmark.run_meta("http://h", models=["gemma3:12b", "x:1b"]))
    assert meta["models"] == ["gemma3:12b", "x:1b"]
    assert meta["digests"] == {"gemma3:12b": "abc", "x:1b": None, "qwen2.5:14b": "def"}
    assert meta["ollama_version"] == "0.0.1"


def test_unload_all_also_unloads_a_model_it_does_not_name() -> None:
    posted: list[str] = []
    loaded = [{"name": "gemma3:12b"}]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/generate":
            posted.append(json.loads(request.content)["model"])
            loaded.clear()
            return httpx.Response(200, json={})
        return httpx.Response(200, json={"models": list(loaded)})

    async def go() -> None:
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(base_url="http://h", transport=transport) as client:
            await measure_report.unload_all(client)

    asyncio.run(go())
    assert posted == [*measure_report.ALL_MODELS, "gemma3:12b"]


def test_summary_diffs_against_the_run_it_is_given(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    s6 = Path("docs/results/benchmark-s6.json")
    monkeypatch.chdir(ROOT)
    summary(json.loads(s6.read_text("utf-8")), against=s6)
    diff = capsys.readouterr().out.split("## Against docs/results/benchmark-s6.json")[1]
    assert "qwen2.5:7b: answers identical 40/40 (40 cases now)" in diff
    assert "llama3.1:8b: answers identical 40/40 (40 cases now)" in diff
    assert "scores" not in diff.split("## Judge vs")[0]  # no judge reply changed


def test_generate_writes_a_new_runs_answers_into_its_own_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from evalkit.providers import MockProvider

    async def no_load(provider: object, host: str) -> None:
        return None

    monkeypatch.setattr(measure_benchmark, "OllamaProvider", lambda model, host: MockProvider())
    monkeypatch.setattr(measure_benchmark, "fresh_load", no_load)
    folder = tmp_path / "benchmark-s6-new"  # doesn't exist yet
    out = asyncio.run(
        measure_benchmark.generate(SUITE, "h", work=tmp_path / "w", models=["m:1b"], answers=folder)
    )
    written = (folder / "benchmark-m-1b.jsonl").read_text("utf-8").splitlines()
    assert len(written) == len(out["m:1b"]["records"]) == 40
