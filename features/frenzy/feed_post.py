"""Post a team's feed lines into its drops channel."""

from __future__ import annotations

from typing import Any

import discord
from loguru import logger

_NO_MENTIONS = discord.AllowedMentions.none()


async def post_feed(guild: discord.Guild, command: dict[str, Any]) -> None:
    """Send each message of the command. A missing channel sends nothing.

    The next sync makes a deleted drops channel again. Lines sent before that
    are lost, the same as a lost event feed line.
    """
    channel_id = command.get("channel_id")
    channel = guild.get_channel(int(channel_id)) if channel_id else None
    if not isinstance(channel, discord.TextChannel):
        logger.warning(
            "FrenzyService: no drops channel {} for event {}",
            channel_id,
            command.get("event_id"),
        )
        return
    for message in command.get("messages") or []:
        await channel.send(str(message), allowed_mentions=_NO_MENTIONS)
