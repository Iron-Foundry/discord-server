"""Find the bot's own card in a frenzy info channel, so it is edited, never posted twice.

The rules and standings channels hold one bot message each. When the stored id
is missing or stale, as after a lost report, the bot's newest message with
components in the channel is that card.
"""

from __future__ import annotations

import discord

_SCAN_LIMIT = 25


async def find_own_message(
    channel: discord.TextChannel, message_id: int | None
) -> discord.Message | None:
    if message_id is not None:
        try:
            return await channel.fetch_message(message_id)
        except discord.NotFound:
            pass
    bot_id = channel.guild.me.id
    async for message in channel.history(limit=_SCAN_LIMIT):
        if message.author.id == bot_id and message.components:
            return message
    return None
