"""The scheduled events of the guild, in the shape api-backend stores."""

from __future__ import annotations

from typing import Any

import discord

from core.provision_report import post_result

REPORT_PATH = "/calendar/discord/events"
_NAMES = 8
_COVER_SIZE = 2048
_OPEN = (discord.EventStatus.scheduled, discord.EventStatus.active)


def cover_url(event: discord.ScheduledEvent) -> str | None:
    return event.cover_image.with_size(_COVER_SIZE).url if event.cover_image else None


async def _entry(guild: discord.Guild, event: discord.ScheduledEvent) -> dict[str, Any]:
    users = [user async for user in event.users(limit=_NAMES)]
    names = [(guild.get_member(user.id) or user).display_name for user in users]
    creator = guild.get_member(event.creator_id or 0) or event.creator
    return {
        "id": str(event.id),
        "name": event.name,
        "description": event.description or "",
        "starts_at": event.start_time.isoformat(),
        "ends_at": event.end_time.isoformat() if event.end_time else None,
        "location": event.location,
        "channel_id": str(event.channel_id) if event.channel_id else None,
        "channel_name": event.channel.name if event.channel else None,
        "host_name": creator.display_name if creator and not creator.bot else None,
        "interested": event.user_count or 0,
        "interested_names": names,
        "image_url": cover_url(event),
        "url": event.url,
    }


async def report_events(guild: discord.Guild) -> bool:
    """Send all open events of the guild. The list is read from Discord, not the cache."""
    events = await guild.fetch_scheduled_events(with_counts=True)
    entries = [await _entry(guild, event) for event in events if event.status in _OPEN]
    return await post_result(REPORT_PATH, {"events": entries})
