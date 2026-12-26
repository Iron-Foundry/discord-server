"""One Discord event for each site event: competitions, PVM Frenzy and Tile Race.

The site is the master. An event is known by its location, the address of its page
on the site, so no id is stored and a restart makes no second event. The bot only
changes events it made itself.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

import discord
from loguru import logger

from core.provision_report import post_result

from .commands import REASON, close_event
from .report import cover_url

COVER_PATH = "/calendar/discord/covers"
ReadBanner = Callable[[str], Awaitable[bytes]]


def changed_fields(
    desired: dict[str, Any], event: discord.ScheduledEvent
) -> dict[str, Any]:
    """The fields of the Discord event that differ from the site event."""
    starts_at = datetime.fromisoformat(desired["starts_at"])
    ends_at = datetime.fromisoformat(desired["ends_at"])
    fields: dict[str, Any] = {}
    if event.name != desired["name"]:
        fields["name"] = desired["name"]
    if (event.description or "") != desired["description"]:
        fields["description"] = desired["description"]
    is_planned = event.status is discord.EventStatus.scheduled
    if is_planned and event.start_time != starts_at:
        fields["start_time"] = starts_at
    if event.end_time != ends_at:
        fields["end_time"] = ends_at
    return fields


class SiteEventKeeper:
    """Makes the bot's own events equal to the site events.

    Discord can store a text or an image in another form than the one it got. The
    keeper remembers what is left different after its edit and does not repeat that
    edit, because each edit starts the next comparison.
    """

    def __init__(self, guild: discord.Guild, read_banner: ReadBanner) -> None:
        self._guild = guild
        self._read_banner = read_banner
        self._leftovers: dict[str, dict[str, Any]] = {}
        self._covers: dict[str, str | None] = {}

    async def keep(self, wanted: dict[str, Any]) -> None:
        """Create, edit and close events. One failure stops no other event."""
        found: dict[str, list[discord.ScheduledEvent]] = {}
        events = await self._guild.fetch_scheduled_events()
        for event in sorted(events, key=lambda event: event.id):
            if event.location and event.location.startswith(wanted["site_url"]):
                found.setdefault(event.location, []).append(event)
        desired = {event["location"]: event for event in wanted["events"]}
        for location in desired.keys() | found.keys():
            try:
                await self._keep_page(desired.get(location), found.get(location, []))
            except Exception as exc:
                logger.warning("calendar: {} not kept in Discord - {}", location, exc)

    async def _keep_page(
        self, desired: dict[str, Any] | None, events: list[discord.ScheduledEvent]
    ) -> None:
        """Keep the oldest own event of one page, and close its copies."""
        own = [event for event in events if event.creator_id == self._guild.me.id]
        for extra in own[1:] if desired else own:
            await close_event(extra)
        if desired and (own or not events):
            await self._keep_one(desired, own[0] if own else None)

    async def _keep_one(
        self, desired: dict[str, Any], event: discord.ScheduledEvent | None
    ) -> None:
        if event is None:
            event = await self._create(desired)
            if event is None:
                return
        location = desired["location"]
        fields = changed_fields(desired, event)
        if fields and fields != self._leftovers.get(location):
            event = await event.edit(**fields, reason=REASON)
            self._leftovers[location] = changed_fields(desired, event)
        await self._keep_cover(desired, event)

    async def _create(self, desired: dict[str, Any]) -> discord.ScheduledEvent | None:
        """A new event, or None for one that runs already: Discord refuses a past start."""
        starts_at = datetime.fromisoformat(desired["starts_at"])
        if starts_at <= datetime.now(UTC):
            return None
        return await self._guild.create_scheduled_event(
            name=desired["name"],
            description=desired["description"],
            start_time=starts_at,
            end_time=datetime.fromisoformat(desired["ends_at"]),
            entity_type=discord.EntityType.external,
            privacy_level=discord.PrivacyLevel.guild_only,
            location=desired["location"],
            reason=REASON,
        )

    async def _keep_cover(
        self, desired: dict[str, Any], event: discord.ScheduledEvent
    ) -> None:
        path = desired["banner_path"]
        current = cover_url(event)
        if path is None:
            if current is not None:
                await event.edit(image=None, reason=REASON)  # pyright: ignore[reportArgumentType]
            return
        if current is not None and current == desired["cover_url"]:
            return
        if path in self._covers and self._covers[path] == current:
            return
        edited = await event.edit(image=await self._read_banner(path), reason=REASON)
        made = cover_url(edited)
        self._covers[path] = made
        if made is not None:
            await post_result(
                COVER_PATH,
                {
                    "kind": desired["kind"],
                    "event_id": desired["event_id"],
                    "banner_path": path,
                    "image_url": made,
                },
            )
