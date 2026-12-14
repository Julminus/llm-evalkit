"""S6z condition A': `python -m evalkit` with the default faithfulness question and anchors
swapped for measure_judge_strict_3.REWORDED (same criteria, other words); nothing else changes.

Only measure_judge_strict_3.py runs it. The run's manifest can't show the swap (the suite and
JUDGE_PROMPT_VERSION are A's), so that script records it in each A' run's provenance.json.
"""

from measure_judge_strict_3 import REWORDED

import evalkit.judge.prompt as prompt
from evalkit.cli import app
from evalkit.schema import Dimension

prompt.QUESTIONS[Dimension.FAITHFULNESS], prompt.ANCHORS[Dimension.FAITHFULNESS] = REWORDED

if __name__ == "__main__":
    app()
