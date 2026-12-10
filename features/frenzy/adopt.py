"""Claim objects an earlier run made but api-backend never stored, by their names.

A setup whose id report never reached api-backend leaves its objects in the
guild with no ids on the website. Before `apply` creates an object, this fills
each missing id with the object that run made, so the next setup or sync links
the existing channels instead of making a second set.

A name alone is not proof for every object. A category with the team's name
counts only when a role with that name holds view access on it, as the bot
grants. That role is the team role. A server role that only shares a team name
is never claimed, so its members are never changed.
"""

from __future__ import annotations

from typing import Any

import discord

from . import naming

_INFO_KEYS = tuple(f"{p}_channel_id" for p in naming.INFO_CHANNELS)
_VOICE_CHANNELS = 3


def _named(channels: list[Any], name: str) -> Any | None:
    return next((c for c in channels if c.name == name), None)


def _info_category(guild: discord.Guild, name: str) -> discord.CategoryChannel | None:
    ours = {naming.info_channel_name(p) for p in naming.INFO_CHANNELS}
    for category in guild.categories:
        if category.name == name and any(c.name in ours for c in category.channels):
            return category
    return None


def _team_category(
    guild: discord.Guild, name: str
) -> tuple[discord.CategoryChannel, discord.Role] | None:
    for category in guild.categories:
        if category.name != name:
            continue
        for target, overwrite in category.overwrites.items():
            if (
                isinstance(target, discord.Role)
                and target.name == name
                and overwrite.view_channel
            ):
                return category, target
    return None


def _adopt_info(guild: discord.Guild, command: dict[str, Any]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    name = naming.info_category_name(str(command.get("event_name") or ""))
    category = None if command.get("category_id") else _info_category(guild, name)
    if category is None:
        return found
    found["category_id"] = str(category.id)
    for purpose, key in zip(naming.INFO_CHANNELS, _INFO_KEYS, strict=True):
        channel = _named(category.text_channels, naming.info_channel_name(purpose))
        if channel is not None and not command.get(key):
            found[key] = str(channel.id)
    return found


def _adopt_team(guild: discord.Guild, team: dict[str, Any]) -> dict[str, Any]:
    if team.get("category_id"):
        return team
    name = str(team.get("name") or "")
    match = _team_category(guild, naming.team_name(name))
    if match is None:
        return team
    category, role = match
    adopted = {**team, "category_id": str(category.id)}
    adopted["role_id"] = team.get("role_id") or str(role.id)
    for purpose in ("general", "planning"):
        key = f"{purpose}_channel_id"
        text_name = naming.team_text_name(name, str(team.get("slug") or ""), purpose)
        channel = _named(category.text_channels, text_name)
        if channel is not None and not team.get(key):
            adopted[key] = str(channel.id)
    if not team.get("voice_channel_ids"):
        voices: list[str] = []
        for number in range(1, _VOICE_CHANNELS + 1):
            voice = _named(
                category.voice_channels, naming.team_voice_name(name, number)
            )
            if voice is None:
                break
            voices.append(str(voice.id))
        adopted["voice_channel_ids"] = voices
    return adopted


def adopt_ids(guild: discord.Guild, command: dict[str, Any]) -> dict[str, Any]:
    """A copy of *command* with each missing id taken from an object already made."""
    return {
        **command,
        **_adopt_info(guild, command),
        "teams": [_adopt_team(guild, team) for team in command.get("teams", [])],
    }
