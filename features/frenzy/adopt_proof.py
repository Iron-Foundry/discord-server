"""The checks that prove an existing guild object is one the frenzy bot made.

A name is never proof alone, and an id in *taken* (held by another event, or
already claimed in this setup) never counts:

- a team category hides from @everyone, and the bot and the team role each
  hold their own view overwrite on it;
- the team role is that role, and it is not managed, not @everyone, not the
  staff role, below the bot's top role, and holds no permission @everyone lacks;
- the info category stops @everyone from posting, the bot holds its own
  overwrite on it, and it holds at least one `frenzy-*` channel.

A server role that only shares a team name fails these checks, so its members
are never changed.
"""

from __future__ import annotations

import discord

from . import naming


def is_team_role(
    guild: discord.Guild, role: discord.Role, staff: discord.Role | None
) -> bool:
    extra = role.permissions.value & ~guild.default_role.permissions.value
    return (
        not role.managed
        and not role.is_default()
        and (staff is None or role.id != staff.id)
        and role < guild.me.top_role
        and extra == 0
    )


def team_category(
    guild: discord.Guild, name: str, staff: discord.Role | None, taken: set[str]
) -> tuple[discord.CategoryChannel, discord.Role] | None:
    for category in guild.categories:
        if category.name != name or str(category.id) in taken:
            continue
        overwrites = category.overwrites
        hidden = category.overwrites_for(guild.default_role).view_channel is False
        if not hidden or guild.me not in overwrites:
            continue
        for target, overwrite in overwrites.items():
            if (
                isinstance(target, discord.Role)
                and target.name == name
                and overwrite.view_channel
                and str(target.id) not in taken
                and is_team_role(guild, target, staff)
            ):
                return category, target
    return None


def info_category(
    guild: discord.Guild, name: str, taken: set[str]
) -> discord.CategoryChannel | None:
    ours = {naming.info_channel_name(p) for p in naming.INFO_CHANNELS}
    for category in guild.categories:
        read_only = category.overwrites_for(guild.default_role).send_messages is False
        if (
            category.name == name
            and str(category.id) not in taken
            and read_only
            and guild.me in category.overwrites
            and any(c.name in ours for c in category.channels)
        ):
            return category
    return None
