"""The gain line of a finished competition: XP for a skill, a count for anything else."""

from __future__ import annotations

import pytest

from features.competition_schedule.views import _fmt_gained


@pytest.mark.parametrize(
    ("metric", "line"),
    [
        ("sailing", "1.25M xp"),
        ("Hunter", "1.25M xp"),
        ("vorkath", "1,250,000 kc"),
    ],
)
def test_skill_gain_reads_as_xp(metric: str, line: str) -> None:
    assert _fmt_gained(1_250_000, metric) == line
