"""Single guild objects a provisioning feature owns: get or create, rename, delete.

Each call is safe when the object is gone, so a feature can repeat a command and
reach the same guild state. The caller names the audit-log reason.
"""

from __future__ import annotations

import contextlib

import discord
from loguru import logger


async def ensure_role(
    guild: discord.Guild, role_id: int | None, name: str, reason: str
) -> discord.Role:
    """Fetch the role by id and rename it, or create it when it is missing."""
    role = guild.get_role(role_id) if role_id else None
    if role is None:
        return await guild.create_role(name=name, mentionable=True, reason=reason)
    if role.name != name:
        await role.edit(name=name, reason=reason)
    return role


async def reconcile_members(
    guild: discord.Guild, role: discord.Role, wanted_ids: set[int], reason: str
) -> None:
    """Make the role's holders exactly *wanted_ids*, adding and removing.

    A roster edit on the website must take access away as well as grant it.
    """
    current = {m.id for m in role.members}
    for user_id in wanted_ids - current:
        member = guild.get_member(user_id)
        if member is None:
            logger.debug("provisioning: user {} not in guild, skipping role", user_id)
            continue
        with contextlib.suppress(discord.HTTPException):
            await member.add_roles(role, reason=reason)
    for user_id in current - wanted_ids:
        member = guild.get_member(user_id)
        if member is None:
            continue
        with contextlib.suppress(discord.HTTPException):
            await member.remove_roles(role, reason=reason)


async def sync_role_overwrite(
    channel: discord.abc.GuildChannel,
    role: discord.Role | discord.Member,
    desired: discord.PermissionOverwrite,
    reason: str,
) -> bool:
    """Bring one target's overwrite in line, touching nothing else on the channel.

    `set_permissions` replaces only this target's overwrite, so an overwrite
    added by hand in Discord stays. An unchanged channel costs no API call.
    """
    if channel.overwrites_for(role) == desired:
        return False
    await channel.set_permissions(role, overwrite=desired, reason=reason)
    return True


async def delete_channel(
    guild: discord.Guild, channel_id: int | None, reason: str
) -> None:
    channel = guild.get_channel(channel_id) if channel_id else None
    if channel is not None:
        with contextlib.suppress(discord.HTTPException):
            await channel.delete(reason=reason)


async def delete_role(guild: discord.Guild, role_id: int | None, reason: str) -> None:
    role = guild.get_role(role_id) if role_id else None
    if role is not None:
        with contextlib.suppress(discord.HTTPException):
            await role.delete(reason=reason)
