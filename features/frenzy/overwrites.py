"""Permission overwrites for the frenzy info category and the team categories."""

from __future__ import annotations

import discord

Overwrites = dict[
    "discord.Role | discord.Member | discord.Object", discord.PermissionOverwrite
]


def staff_grant() -> discord.PermissionOverwrite:
    return discord.PermissionOverwrite(
        view_channel=True, send_messages=True, manage_messages=True
    )


def member_grant() -> discord.PermissionOverwrite:
    """What a team role holds in its own category and channels, pins included.

    `pin_messages` is Discord's own permission (discord.py 2.7), apart from
    `manage_messages`, so a team pins without deleting each other's messages.
    """
    return discord.PermissionOverwrite(
        view_channel=True,
        send_messages=True,
        pin_messages=True,
        connect=True,
        speak=True,
    )


def team(
    guild: discord.Guild, role: discord.Role, staff: discord.Role | None
) -> Overwrites:
    """Only the team's role, staff and the bot can see a team's category."""
    result: Overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        role: member_grant(),
    }
    if staff is not None:
        result[staff] = staff_grant()
    return result


def info(guild: discord.Guild, staff: discord.Role | None) -> Overwrites:
    """The whole server reads the info channels. Only staff and the bot post."""
    result: Overwrites = {
        guild.default_role: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=False,
            create_public_threads=False,
            create_private_threads=False,
            add_reactions=False,
        ),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }
    if staff is not None:
        result[staff] = staff_grant()
    return result
