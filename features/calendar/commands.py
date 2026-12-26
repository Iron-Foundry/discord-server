"""One staff change from the website, applied to a scheduled event."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import discord

REASON = "Calendar on the website"


def _place(guild: discord.Guild, event: dict[str, Any]) -> dict[str, Any]:
    if event["channel_id"] is None:
        return {
            "entity_type": discord.EntityType.external,
            "location": event["location"],
        }
    channel = guild.get_channel(int(event["channel_id"]))
    if isinstance(channel, discord.StageChannel):
        return {"entity_type": discord.EntityType.stage_instance, "channel": channel}
    if isinstance(channel, discord.VoiceChannel):
        return {"entity_type": discord.EntityType.voice, "channel": channel}
    raise ValueError("The voice channel does not exist.")


def _fields(guild: discord.Guild, event: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": event["name"],
        "description": event["description"],
        "start_time": datetime.fromisoformat(event["starts_at"]),
        "end_time": datetime.fromisoformat(event["ends_at"]),
        **_place(guild, event),
        "reason": REASON,
    }


async def close_event(event: discord.ScheduledEvent) -> None:
    """End a running event, or cancel a planned one. Discord takes only the fitting act."""
    if event.status is discord.EventStatus.active:
        await event.end(reason=REASON)
    else:
        await event.cancel(reason=REASON)


async def apply_command(
    guild: discord.Guild, command: dict[str, Any], image: bytes | None
) -> int:
    """Apply a create, edit, cancel or cover command and return the event's id."""
    action = command["action"]
    if action == "create":
        created = await guild.create_scheduled_event(
            privacy_level=discord.PrivacyLevel.guild_only,
            **_fields(guild, command["event"]),
        )
        return created.id
    event = await guild.fetch_scheduled_event(int(command["event_id"]))
    if action == "edit":
        fields = _fields(guild, command["event"])
        if fields["start_time"] == event.start_time:
            del fields["start_time"]
        await event.edit(**fields)
    elif action == "cancel":
        await close_event(event)
    elif action == "cover":
        await event.edit(image=image, reason=REASON)  # pyright: ignore[reportArgumentType]
    else:
        raise ValueError(f"Unknown action {action!r}")
    return event.id
