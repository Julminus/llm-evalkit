"""S6ag: write the offline page for a native speaker's check of the 120 Indonesian trap
versions in S6x's suite (English and Indonesian side by side, the reference answer and the
trap; no model's answers or results; 8 planted control pairs). See docs/prereg-traps-3-id-check.md.

    uv run python scripts/make_traps_id_check.py --out ../labels-for-ahmad/traps-id-check.html

The page is scripts/traps_id_check.html with the suite's cases embedded as JSON; it needs no
network. Its CSV is what scripts/traps_id_check.py analyse reads.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import traps_id_check as tic

from evalkit.files import write_text_atomic
from evalkit.schema import Suite, load_suite

TEMPLATE = Path(__file__).with_name("traps_id_check.html")
SLOT = "__DATA__"


def page_data(suite: Suite) -> dict[str, Any]:
    """What the page shows: per task the two prompts, the reference and the criteria (which
    name the trap); for the 8 planted controls, the Indonesian with its first number doubled
    (not marked as such). Nothing about any model."""
    if (found := tic.m3m.prompts_sha256(suite)) != tic.SUITE_SHA256:
        raise SystemExit(f"the suite hashes to {found}, not the registered {tic.SUITE_SHA256}")
    cases = {c.id: c for c in suite.cases if "reasoning-trap" in c.tags}
    planted, tasks = set(tic.controls(suite)), []
    for t in tic.task_ids(suite):
        en, id_ = cases[f"en-{t}"], cases[f"id-{t}"]
        if (
            not (en.rubric and id_.rubric)
            or en.rubric.reference_answer != id_.rubric.reference_answer
        ):
            raise SystemExit(f"{t}: the two versions don't share one reference answer")
        if en.system or en.context or id_.system or id_.context:
            raise SystemExit(f"{t}: has a system prompt or context, which the page doesn't show")
        tasks.append(
            {
                "task_id": t,
                "tags": [g for g in en.tags if g != "reasoning-trap"],
                "en": en.prompt,
                "id": tic.plant(id_.prompt) if t in planted else id_.prompt,
                "reference": en.rubric.reference_answer,
                "criteria": en.rubric.criteria,
            }
        )
    return {
        "suite": tic.SUITE.as_posix(),
        "suite_sha256": tic.SUITE_SHA256,
        "generated_by": "scripts/make_traps_id_check.py",
        "header": tic.HEADER,
        "verdicts": list(tic.VERDICTS),
        "tasks": tasks,
    }


def render(data: dict[str, Any]) -> str:
    # "<", ">" and "&" escaped so no text can close the <script> it sits in
    blob = json.dumps(data, ensure_ascii=False)
    for ch, esc in (("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e")):
        blob = blob.replace(ch, esc)
    html = TEMPLATE.read_text(encoding="utf-8")
    assert html.count(SLOT) == 1
    return html.replace(SLOT, blob)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    data = page_data(load_suite(tic.SUITE))
    write_text_atomic(args.out, render(data))
    print(f"{args.out}: {len(data['tasks'])} pairs, suite {tic.SUITE_SHA256[:12]}")


if __name__ == "__main__":
    main()
