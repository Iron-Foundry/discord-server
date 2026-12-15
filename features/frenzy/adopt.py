"""Claim objects an earlier setup made but api-backend never stored.

A setup whose id report never reached api-backend leaves its objects in the
guild with no ids on the website. A new setup fills each missing id with the
object that run made, so it links the existing channels instead of making a
second set. Only a setup claims a category or a role: a sync never does. A sync
reuses a text channel by name only inside a category it holds by id
(`channels.py`). The proof that an object is the bot's own is `adopt_proof.py`.
"""

from __future__ import annotations

from typing import Any

import discord

from . import naming
from .adopt_proof import info_category, team_category

_INFO_KEYS = tuple(f"{p}_channel_id" for p in naming.INFO_CHANNELS)
_VOICE_CHANNELS = 3


def _named(channels: list[Any], name: str, taken: set[str]) -> Any | None:
    return next(
        (c for c in channels if c.name == name and str(c.id) not in taken), None
    )


def _adopt_info(
    guild: discord.Guild, command: dict[str, Any], taken: set[str]
) -> dict[str, Any]:
    event_name = str(command.get("event_name") or "")
    if command.get("category_id") or not event_name:
        return {}
    category = info_category(guild, naming.info_category_name(event_name), taken)
    if category is None:
        return {}
    found: dict[str, Any] = {"category_id": str(category.id)}
    for purpose, key in zip(naming.INFO_CHANNELS, _INFO_KEYS, strict=True):
        name = naming.info_channel_name(purpose)
        channel = _named(category.text_channels, name, taken)
        if channel is not None and not command.get(key):
            found[key] = str(channel.id)
    taken.update(str(v) for v in found.values())
    return found


def _adopt_team(
    guild: discord.Guild,
    team: dict[str, Any],
    staff: discord.Role | None,
    taken: set[str],
) -> dict[str, Any]:
    if team.get("category_id") or team.get("role_id"):
        return team
    name = str(team.get("name") or "")
    match = team_category(guild, naming.team_name(name), staff, taken)
    if match is None:
        return team
    category, role = match
    adopted = {**team, "category_id": str(category.id), "role_id": str(role.id)}
    for purpose, key in zip(
        naming.TEAM_TEXT_CHANNELS, naming.TEAM_TEXT_KEYS, strict=True
    ):
        text_name = naming.team_text_name(name, str(team.get("slug") or ""), purpose)
        channel = _named(category.text_channels, text_name, taken)
        if channel is not None and not team.get(key):
            adopted[key] = str(channel.id)
    if not team.get("voice_channel_ids"):
        voices: list[str] = []
        for number in range(1, _VOICE_CHANNELS + 1):
            voice_name = naming.team_voice_name(name, number)
            voice = _named(category.voice_channels, voice_name, taken)
            if voice is None:
                break
            voices.append(str(voice.id))
        adopted["voice_channel_ids"] = voices
    for key in ("category_id", "role_id", *naming.TEAM_TEXT_KEYS):
        if adopted.get(key):
            taken.add(str(adopted[key]))
    taken.update(adopted.get("voice_channel_ids") or [])
    return adopted


def adopt_ids(
    guild: discord.Guild, command: dict[str, Any], staff: discord.Role | None
) -> dict[str, Any]:
    """A copy of a setup *command* with each missing id taken from a proven object."""
    taken = {str(i) for i in command.get("claimed_ids") or []}
    info = _adopt_info(guild, command, taken)
    teams = [
        _adopt_team(guild, team, staff, taken) for team in command.get("teams", [])
    ]
    return {**command, **info, "teams": teams}
