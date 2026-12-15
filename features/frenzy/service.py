"""Frenzy service: applies the Discord commands api-backend publishes for an event.

Every command carries the full desired shape. The service runs one command at a
time. It keeps the last ids it reported per event, to fill the gaps of a command
published before api-backend stored them, and the newest standings command per
event, so a burst of point changes draws the card once.
"""

from __future__ import annotations

import asyncio
from typing import Any

import discord
from loguru import logger

from core import command_channel
from core.config import get_staff_role_ids
from core.provision_report import fetch_commands, post_result
from core.service_base import Service

from . import provisioning, standings_post
from .adopt import adopt_ids
from .feed_post import post_feed
from .known_ids import fill_known, without_team

CHANNEL = "foundry:frenzy_discord"
RESYNC_PATH = "/frenzy/discord/commands"
_ACTIONS = ("setup", "sync", "teardown", "teardown_team", "standings", "feed")


class FrenzyService(Service):
    def __init__(self, guild: discord.Guild, client: discord.Client) -> None:
        self._guild = guild
        self._client = client
        self._task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._pending: set[asyncio.Task[None]] = set()
        self._known: dict[str, dict[str, Any]] = {}
        self._standings: dict[str, dict[str, Any]] = {}

    async def initialize(self) -> None:
        pass

    async def post_ready(self) -> None:
        """Start the listener once, then resync every event that has channels.

        discord.py can fire `on_ready` again after a reconnect. The listener
        stays single, and the resync runs again, which costs nothing when the
        guild is already in shape.
        """
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(
                command_channel.listen(CHANNEL, self._on_command),
                name="frenzy-discord-sub",
            )
        self._track(asyncio.create_task(self.resync()))

    async def resync(self) -> None:
        """Queue a sync and a standings redraw for each event that has channels."""
        commands = await fetch_commands(RESYNC_PATH)
        for command in commands:
            self._on_command(command)
        logger.info("FrenzyService: resync queued {} commands", len(commands))

    def _track(self, task: asyncio.Task[None]) -> None:
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    def _on_command(self, command: dict[str, Any]) -> None:
        if command.get("action") == "standings":
            self._standings[str(command.get("event_id") or "")] = command
        self._track(asyncio.create_task(self._run(command)))

    async def _run(self, command: dict[str, Any]) -> None:
        async with self._lock:
            if command.get("action") == "standings":
                newest = self._standings.pop(str(command.get("event_id") or ""), None)
                if newest is None:
                    return
                command = newest
            try:
                await self.handle(command)
            except Exception:
                logger.exception(
                    "FrenzyService: {} for event {} stopped",
                    command.get("action"),
                    command.get("event_id"),
                )

    async def handle(self, command: dict[str, Any]) -> None:
        action = command.get("action")
        event_id = str(command.get("event_id") or "")
        if not event_id or action not in _ACTIONS:
            logger.warning("FrenzyService: ignoring {} for {!r}", action, event_id)
            return
        if action == "standings":
            await self._redraw(event_id, command)
            return
        if action == "feed":
            await post_feed(self._guild, command)
            return
        known = self._known.get(event_id, {})
        if action == "teardown_team":
            team = command.get("team") or {}
            await provisioning.teardown_team(self._guild, team)
            self._known[event_id] = without_team(known, team.get("team_id"))
            return
        filled = fill_known(command, known)
        staff = await self._staff_role()
        if action == "setup":
            filled = adopt_ids(self._guild, filled, staff)
        result = provisioning.seed_result(filled)
        path = f"/frenzy/events/{event_id}/discord/result"
        failed: list[str] = []

        async def report_progress() -> bool:
            return await post_result(path, result)

        try:
            if action == "teardown":
                result = await provisioning.teardown(self._guild, filled)
            else:
                progress = report_progress if action == "setup" else None
                failed = await provisioning.apply(
                    self._guild, filled, staff, result, progress
                )
        finally:
            self._known[event_id] = result
            await post_result(path, result)
        logger.info(
            "FrenzyService: {} for event {} done, {} teams, failed parts: {}",
            action,
            event_id,
            len(result["teams"]),
            failed or "none",
        )

    async def _redraw(self, event_id: str, command: dict[str, Any]) -> None:
        message_id = await standings_post.redraw(self._guild, command)
        if str(message_id) != str(command.get("standings_message_id")):
            await post_result(
                f"/frenzy/events/{event_id}/discord/standings",
                {"standings_message_id": message_id},
            )

    async def _staff_role(self) -> discord.Role | None:
        role_ids = await get_staff_role_ids()
        staff_id = role_ids.get("staff_role_id")
        return self._guild.get_role(staff_id) if staff_id else None
