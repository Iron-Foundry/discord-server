"""Single-object guild operations, each safe to call when the object is gone."""

from __future__ import annotations

import discord

from core import guild_objects

from . import naming, overwrites, perms

_REASON = "Tile race provisioning"


async def ensure_role(
    guild: discord.Guild, role_id: int | None, name: str
) -> discord.Role:
    return await guild_objects.ensure_role(guild, role_id, name, _REASON)


async def ensure_category(
    guild: discord.Guild, category_id: int | None, name: str, staff: discord.Role | None
) -> discord.CategoryChannel:
    existing = guild.get_channel(category_id) if category_id else None
    if isinstance(existing, discord.CategoryChannel):
        if existing.name != name:
            await existing.edit(name=name, reason=_REASON)
        return existing
    return await guild.create_category(
        name, overwrites=overwrites.category(guild, staff), reason=_REASON
    )


async def ensure_text_channel(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    channel_id: int | None,
    name: str,
    role: discord.Role,
    staff: discord.Role | None,
    toggles: dict[str, bool] | None = None,
) -> discord.TextChannel:
    extra = perms.text_flags(toggles)
    existing = guild.get_channel(channel_id) if channel_id else None
    if isinstance(existing, discord.TextChannel):
        if existing.name != name:
            await existing.edit(name=name, reason=_REASON)
        await guild_objects.sync_role_overwrite(
            existing, role, overwrites.member_grant(extra), _REASON
        )
        return existing
    return await guild.create_text_channel(
        name,
        category=category,
        overwrites=overwrites.team_channel(guild, role, staff, extra),
        reason=_REASON,
    )


async def ensure_shared_channel(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    channel_id: int | None,
    name: str,
    team_roles: list[discord.Role],
    staff: discord.Role | None,
    toggles: dict[str, bool] | None = None,
) -> discord.TextChannel:
    """A channel every team can see, kept in step as teams come and go."""
    extra = perms.text_flags(toggles)
    existing = guild.get_channel(channel_id) if channel_id else None
    if isinstance(existing, discord.TextChannel):
        if existing.name != name:
            await existing.edit(name=name, reason=_REASON)
        for role in team_roles:
            await guild_objects.sync_role_overwrite(
                existing, role, overwrites.member_grant(extra), _REASON
            )
        return existing
    return await guild.create_text_channel(
        name,
        category=category,
        overwrites=overwrites.shared_channel(guild, team_roles, staff, extra),
        reason=_REASON,
    )


async def ensure_voice_channel(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    channel_id: int | None,
    name: str,
    role: discord.Role,
    staff: discord.Role | None,
    toggles: dict[str, bool] | None = None,
) -> discord.VoiceChannel:
    extra = perms.voice_flags(toggles)
    existing = guild.get_channel(channel_id) if channel_id else None
    if isinstance(existing, discord.VoiceChannel):
        if existing.name != name:
            await existing.edit(name=name, reason=_REASON)
        await guild_objects.sync_role_overwrite(
            existing, role, overwrites.member_grant(extra), _REASON
        )
        return existing
    return await guild.create_voice_channel(
        name,
        category=category,
        overwrites=overwrites.team_channel(guild, role, staff, extra),
        reason=_REASON,
    )


async def reconcile_members(
    guild: discord.Guild, role: discord.Role, wanted_ids: set[int]
) -> None:
    await guild_objects.reconcile_members(guild, role, wanted_ids, _REASON)


async def delete_channel(guild: discord.Guild, channel_id: int | None) -> None:
    await guild_objects.delete_channel(guild, channel_id, _REASON)


async def delete_role(guild: discord.Guild, role_id: int | None) -> None:
    await guild_objects.delete_role(guild, role_id, _REASON)


def team_names(team: dict[str, object]) -> tuple[str, str, str]:
    """Role, text-channel and voice-channel names for one team payload."""
    name = str(team.get("name") or "")
    slug = str(team.get("slug") or "")
    return (
        naming.role_name(name),
        naming.channel_name(name, slug),
        naming.voice_name(name),
    )
