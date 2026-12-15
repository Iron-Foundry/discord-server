"""Get-or-create for frenzy categories and channels, put back in shape on each sync.

A sync finds each object by id, so a hand rename or move never loses it. It then
renames the object, moves a channel back into its category, and re-applies the
overwrite of each target the bot manages: the default role, the bot, the team
role and staff. A channel synced to another category in the Discord client keeps
no grants of its own, so the re-applied overwrites give the team and the bot
their access back. Overwrites for any other target stay as staff set them.

A text channel with no stored id is first looked for by its name in its own
category. A sync whose id report never reached api-backend then reuses the
channel it made, and the next sync makes no second one.
"""

from __future__ import annotations

from typing import cast

import discord

from core import guild_objects

from .overwrites import Overwrites

REASON = "Frenzy provisioning"

_Managed = discord.CategoryChannel | discord.TextChannel | discord.VoiceChannel


async def _settle(
    channel: _Managed,
    name: str,
    overwrites: Overwrites,
    category: discord.CategoryChannel | None,
) -> None:
    if channel.name != name:
        await channel.edit(name=name, reason=REASON)
    if (
        category is not None
        and not isinstance(channel, discord.CategoryChannel)
        and channel.category_id != category.id
    ):
        await channel.edit(category=category, reason=REASON)
    for target, overwrite in overwrites.items():
        # Every key the frenzy overwrite sets use is a role or the bot member.
        member_or_role = cast("discord.Role | discord.Member", target)
        await guild_objects.sync_role_overwrite(
            channel, member_or_role, overwrite, REASON
        )


def _existing(guild: discord.Guild, channel_id: int | None) -> object:
    return guild.get_channel(channel_id) if channel_id else None


async def ensure_category(
    guild: discord.Guild, category_id: int | None, name: str, overwrites: Overwrites
) -> discord.CategoryChannel:
    existing = _existing(guild, category_id)
    if isinstance(existing, discord.CategoryChannel):
        await _settle(existing, name, overwrites, None)
        return existing
    return await guild.create_category(name, overwrites=overwrites, reason=REASON)


async def ensure_text(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    channel_id: int | None,
    name: str,
    overwrites: Overwrites,
) -> discord.TextChannel:
    existing = _existing(guild, channel_id) or next(
        (c for c in category.text_channels if c.name == name), None
    )
    if isinstance(existing, discord.TextChannel):
        await _settle(existing, name, overwrites, category)
        return existing
    return await guild.create_text_channel(
        name, category=category, overwrites=overwrites, reason=REASON
    )


async def ensure_voice(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    channel_id: int | None,
    name: str,
    overwrites: Overwrites,
) -> discord.VoiceChannel:
    existing = _existing(guild, channel_id)
    if isinstance(existing, discord.VoiceChannel):
        await _settle(existing, name, overwrites, category)
        return existing
    return await guild.create_voice_channel(
        name, category=category, overwrites=overwrites, reason=REASON
    )
