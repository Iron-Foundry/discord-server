"""Post or edit the standings card, with a new graph drawn for each update."""

from __future__ import annotations

import asyncio
import io
from datetime import UTC, datetime
from typing import Any

import discord
from loguru import logger

from .own_message import find_own_message
from .standings_card import GRAPH_FILE, standings_view
from .standings_graph import totals_webp

_NO_MENTIONS = discord.AllowedMentions.none()


def _int_or_none(value: Any) -> int | None:
    return int(value) if value not in (None, "") else None


async def redraw(guild: discord.Guild, command: dict[str, Any]) -> int | None:
    """Edit the bot's card in place, or post it when there is none. Returns its id.

    None means the standings channel is gone. The next sync makes the channel
    again, and api-backend then asks for a new card.
    """
    channel = guild.get_channel(_int_or_none(command.get("standings_channel_id")) or 0)
    if not isinstance(channel, discord.TextChannel):
        logger.warning(
            "FrenzyService: no standings channel for event {}", command.get("event_id")
        )
        return None
    graph = await asyncio.to_thread(totals_webp, command.get("teams") or [])
    view = standings_view(command, datetime.now(UTC))

    def attachment() -> discord.File:
        return discord.File(io.BytesIO(graph), filename=GRAPH_FILE)

    message = await find_own_message(
        channel, _int_or_none(command.get("standings_message_id"))
    )
    if message is not None:
        await message.edit(
            view=view, attachments=[attachment()], allowed_mentions=_NO_MENTIONS
        )
        return message.id
    sent = await channel.send(
        view=view, file=attachment(), allowed_mentions=_NO_MENTIONS
    )
    return sent.id
