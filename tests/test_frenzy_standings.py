"""The frenzy standings card: edited in place, posted again when gone, drawn once a burst."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import discord
import pytest
from _channel_history import history, own_message

from features.frenzy import standings_post
from features.frenzy.service import FrenzyService
from features.frenzy.standings_graph import TEAM_COLORS, totals_figure

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"

pytestmark = pytest.mark.skipif(
    not _FIXTURES.exists(),
    reason="root fixtures/ not present (submodule-only checkout)",
)


def _command(**overrides: Any) -> dict[str, Any]:
    fixture = json.loads((_FIXTURES / "frenzy_discord.json").read_text())
    return {**fixture["standings_command"], **overrides}


_GONE = discord.NotFound(MagicMock(status=404), "gone")


@pytest.mark.parametrize(
    ("stored_id", "fetch_gone", "in_history", "expected", "sends"),
    [
        ("55", False, True, 55, 0),
        ("55", True, True, 55, 0),
        (None, False, True, 55, 0),
        ("55", True, False, 77, 1),
    ],
)
async def test_redraw_edits_own_card_or_posts_one(
    stored_id: str | None,
    fetch_gone: bool,
    in_history: bool,
    expected: int,
    sends: int,
) -> None:
    card = own_message(1, 55)
    channel = MagicMock(spec=discord.TextChannel)
    channel.guild.me.id = 1
    channel.fetch_message = AsyncMock(side_effect=_GONE if fetch_gone else None)
    channel.fetch_message.return_value = card
    channel.history = history(card) if in_history else history()
    channel.send = AsyncMock(return_value=MagicMock(id=77))
    guild = MagicMock()
    guild.get_channel.return_value = channel

    with patch.object(standings_post, "totals_webp", return_value=b"webp"):
        got = await standings_post.redraw(
            guild, _command(standings_message_id=stored_id)
        )
    assert got == expected
    assert channel.send.await_count == sends


async def test_redraw_without_channel_reports_none() -> None:
    guild = MagicMock()
    guild.get_channel.return_value = None
    assert await standings_post.redraw(guild, _command()) is None


def test_bar_colour_follows_board_order_not_rank() -> None:
    teams = _command()["teams"]
    approved: Any = totals_figure(teams).data[0]
    by_name = dict(zip(approved.y, approved.marker.color, strict=True))
    assert by_name["Iron Hartley"] == TEAM_COLORS[1]
    assert by_name["Abyssal Ashes"] == TEAM_COLORS[0]


async def test_a_burst_draws_the_newest_card_once() -> None:
    service = FrenzyService(guild=MagicMock(), client=MagicMock())
    drawn: list[dict[str, Any]] = []

    async def _redraw(_guild: Any, command: dict[str, Any]) -> int:
        drawn.append(command)
        return 55

    with (
        patch.object(standings_post, "redraw", side_effect=_redraw),
        patch("features.frenzy.service.post_result", AsyncMock(return_value=True)),
    ):
        service._on_command(_command(event_name="first"))
        service._on_command(_command(event_name="second"))
        await asyncio.gather(*service._pending)

    assert [c["event_name"] for c in drawn] == ["second"]
