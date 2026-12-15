"""A frenzy text channel with no stored id is reused by name in its category."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from features.frenzy import channels


@pytest.mark.parametrize(
    ("present", "creates"), [("anvil-drops", 0), ("anvil-general", 1)]
)
async def test_missing_id_reuses_channel_by_name(present: str, creates: int) -> None:
    category = MagicMock(spec=discord.CategoryChannel)
    category.id = 7
    found = MagicMock(spec=discord.TextChannel)
    found.name = present
    found.category_id = 7
    category.text_channels = [found]
    made = MagicMock(spec=discord.TextChannel)
    guild = MagicMock()
    guild.get_channel.return_value = None
    guild.create_text_channel = AsyncMock(return_value=made)

    channel = await channels.ensure_text(guild, category, None, "anvil-drops", {})

    assert guild.create_text_channel.await_count == creates
    assert channel is (made if creates else found)
