"""The frenzy feed command posts a team's lines into its drops channel."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from features.frenzy.service import FrenzyService

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"

pytestmark = pytest.mark.skipif(
    not _FIXTURES.exists(),
    reason="root fixtures/ not present (submodule-only checkout)",
)


def _command() -> dict[str, Any]:
    fixture = json.loads((_FIXTURES / "frenzy_discord.json").read_text("utf-8"))
    return fixture["feed_command"]


@pytest.mark.parametrize("has_channel", [True, False])
async def test_feed_posts_to_the_drops_channel(has_channel: bool) -> None:
    command = _command()
    channel = MagicMock(spec=discord.TextChannel)
    channel.send = AsyncMock()
    guild = MagicMock()
    guild.get_channel.return_value = channel if has_channel else None

    await FrenzyService(guild, MagicMock()).handle(command)

    if has_channel:
        guild.get_channel.assert_called_once_with(int(command["channel_id"]))
        channel.send.assert_awaited_once()
        call = channel.send.await_args
        assert call is not None
        assert call.args == (command["messages"][0],)
        none = discord.AllowedMentions.none().to_dict()
        assert call.kwargs["allowed_mentions"].to_dict() == none
    else:
        channel.send.assert_not_awaited()
