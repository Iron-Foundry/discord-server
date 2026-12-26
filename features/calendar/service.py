"""Calendar service: keeps the website's calendar and the guild's events equal.

A change in Discord sends the full event list to api-backend. A staff change on the
website arrives as a Valkey command, and the website waits for the answer. Site
events are compared every ten minutes and after a change on either side.
"""

from __future__ import annotations

import asyncio
import base64
import json
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

import discord
from loguru import logger

from core import command_channel
from core.provision_report import fetch_file, fetch_object
from core.service_base import Service

from .commands import apply_command
from .report import report_events
from .site_events import SiteEventKeeper

if TYPE_CHECKING:
    from core.discord_client import DiscordClient

CHANNEL = "foundry:calendar"
SITE_EVENTS_PATH = "/calendar/discord/site-events"
_REPLY_SECONDS = 60
_CLAIM_SECONDS = 3600
_COMPARE_LOCK_SECONDS = 300
_COMPARE_SECONDS = 600
_SETTLE_SECONDS = 5
_CHANGES = ("create", "update", "delete", "user_add", "user_remove")


class CalendarService(Service):
    def __init__(self, guild: discord.Guild, client: DiscordClient) -> None:
        self._guild = guild
        self._client = client
        self._loops: list[asyncio.Task[None]] = []
        self._pending: set[asyncio.Task[None]] = set()
        self._lock = asyncio.Lock()
        self._changed = asyncio.Event()
        self._keeper = SiteEventKeeper(guild, fetch_file)

    async def initialize(self) -> None:
        for change in _CHANGES:
            name = f"on_scheduled_event_{change}"
            self._client.add_listener(self._on_change, name)

    async def post_ready(self) -> None:
        """Start the two loops once. A later `on_ready` only asks for a comparison."""
        self._changed.set()
        if self._loops:
            return
        self._loops = [
            asyncio.create_task(command_channel.listen(CHANNEL, self._on_command)),
            asyncio.create_task(self._compare_loop()),
        ]

    async def _on_change(self, *_args: object) -> None:
        self._changed.set()

    async def _compare_loop(self) -> None:
        """Compare after a change, once it settles, and at least every ten minutes."""
        while True:
            try:
                async with asyncio.timeout(_COMPARE_SECONDS):
                    await self._changed.wait()
                await asyncio.sleep(_SETTLE_SECONDS)
            except TimeoutError:
                logger.debug("calendar: no change, comparing on schedule")
            self._changed.clear()
            async with self._lock:
                await self._isolated("site events", self._keep_site_events)
                await self._isolated("report", self._report)

    async def _isolated(self, part: str, run: Callable[[], Awaitable[None]]) -> None:
        try:
            await run()
        except Exception as exc:
            logger.warning("calendar: {} failed - {}", part, exc)

    async def _keep_site_events(self) -> None:
        """Compare while no other bot does. Two bots at once would both create."""
        async with command_channel.connected() as valkey:
            lock = valkey.lock(f"{CHANNEL}:compare", timeout=_COMPARE_LOCK_SECONDS)
            if not await lock.acquire(blocking=False):
                logger.info("calendar: another bot compares the site events")
                self._changed.set()
                return
            try:
                wanted = await fetch_object(SITE_EVENTS_PATH)
                if wanted is not None:
                    await self._keeper.keep(wanted)
            finally:
                await lock.release()

    async def _report(self) -> None:
        await report_events(self._guild)

    def _on_command(self, command: dict[str, Any]) -> None:
        if command.get("action") == "refresh":
            self._changed.set()
            return
        task = asyncio.create_task(self._answer(command))
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    async def _answer(self, command: dict[str, Any]) -> None:
        """Apply the command, report the new list, then answer the waiting request.

        Each bot receives the command, and the first claim applies it. The website
        claims a command it no longer waits for, so that one never starts.
        """
        request = f"{CHANNEL}:{{}}:{command.get('request_id')}"
        async with self._lock, command_channel.connected() as valkey:
            claim = request.format("claim")
            if not await valkey.set(claim, "bot", nx=True, ex=_CLAIM_SECONDS):
                logger.info("calendar: {} is already claimed", command.get("action"))
                return
            try:
                raw = await valkey.get(request.format("image"))
                if command.get("has_image") and raw is None:
                    raise ValueError("The image expired. Upload it again.")
                image = base64.b64decode(raw) if raw else None
                reply = {
                    "event_id": str(await apply_command(self._guild, command, image))
                }
                await self._isolated("report", self._report)
            except Exception as exc:
                logger.warning("calendar: {} failed - {}", command.get("action"), exc)
                reason = exc.text if isinstance(exc, discord.HTTPException) else ""
                reply = {"error": reason or str(exc)}
            async with valkey.pipeline() as pipe:
                pipe.rpush(request.format("reply"), json.dumps(reply))
                pipe.expire(request.format("reply"), _REPLY_SECONDS)
                await pipe.execute()
