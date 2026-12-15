"""One frenzy team in Discord: its role, its category, three text and three voice channels."""

from __future__ import annotations

from typing import Any

import discord

from core import guild_objects

from . import channels, naming, overwrites
from .channels import REASON

VOICE_CHANNELS = 3


def int_or_none(value: Any) -> int | None:
    return int(value) if value not in (None, "") else None


async def apply_team(
    guild: discord.Guild,
    team: dict[str, Any],
    staff: discord.Role | None,
    sink: dict[str, Any],
) -> None:
    """Create or put back each object of the team, writing each id into *sink*."""
    name = str(team.get("name") or "")
    slug = str(team.get("slug") or "")
    role = await guild_objects.ensure_role(
        guild, int_or_none(team.get("role_id")), naming.team_name(name), REASON
    )
    sink["role_id"] = role.id
    shape = overwrites.team(guild, role, staff)
    category = await channels.ensure_category(
        guild, int_or_none(team.get("category_id")), naming.team_name(name), shape
    )
    sink["category_id"] = category.id
    for purpose, key in zip(
        naming.TEAM_TEXT_CHANNELS, naming.TEAM_TEXT_KEYS, strict=True
    ):
        text = await channels.ensure_text(
            guild,
            category,
            int_or_none(team.get(key)),
            naming.team_text_name(name, slug, purpose),
            shape,
        )
        sink[key] = text.id
    voices: list[int] = list(sink["voice_channel_ids"])
    for number in range(1, VOICE_CHANNELS + 1):
        voice = await channels.ensure_voice(
            guild,
            category,
            voices[number - 1] if number <= len(voices) else None,
            naming.team_voice_name(name, number),
            shape,
        )
        voices[number - 1 : number] = [voice.id]
        sink["voice_channel_ids"] = list(voices)
    wanted = {int(uid) for uid in team.get("member_user_ids", [])}
    await guild_objects.reconcile_members(guild, role, wanted, REASON)


async def teardown_team(guild: discord.Guild, team: dict[str, Any]) -> None:
    """Delete one team's channels, category and role. A missing object is skipped."""
    channel_ids = [
        *(team.get(key) for key in naming.TEAM_TEXT_KEYS),
        *(team.get("voice_channel_ids") or []),
        team.get("category_id"),
    ]
    for channel_id in channel_ids:
        await guild_objects.delete_channel(guild, int_or_none(channel_id), REASON)
    await guild_objects.delete_role(guild, int_or_none(team.get("role_id")), REASON)
