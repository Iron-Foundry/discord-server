"""Build, refresh and remove the Discord shape of a frenzy event.

`apply` is idempotent: setup and sync run the same code. Ids land in the sink as
each object exists, so a run that fails part-way still reports what it made. The
info channels and each team are separate parts: a Discord error in one part is
logged and the other parts still apply.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import discord
from loguru import logger

from core import guild_objects

from . import channels, naming, overwrites
from .channels import REASON
from .rules_post import ensure_rules
from .team_shape import apply_team, int_or_none, teardown_team

_INFO_KEYS = tuple(f"{p}_channel_id" for p in naming.INFO_CHANNELS)
_EVENT_KEYS = ("category_id", *_INFO_KEYS, "rules_message_id")
_TEAM_KEYS = ("role_id", "category_id", "general_channel_id", "planning_channel_id")

__all__ = ["apply", "empty_result", "seed_result", "teardown", "teardown_team"]


def empty_result() -> dict[str, Any]:
    return {**dict.fromkeys(_EVENT_KEYS), "teams": []}


def _team_seed(team: dict[str, Any]) -> dict[str, Any]:
    return {
        "team_id": int(team["team_id"]),
        **{key: int_or_none(team.get(key)) for key in _TEAM_KEYS},
        "voice_channel_ids": [int(v) for v in team.get("voice_channel_ids") or []],
    }


def seed_result(command: dict[str, Any]) -> dict[str, Any]:
    """A result that holds the command's ids, so a part-way failure keeps them."""
    return {
        **{key: int_or_none(command.get(key)) for key in _EVENT_KEYS},
        "teams": [_team_seed(team) for team in command.get("teams", [])],
    }


async def _apply_info(
    guild: discord.Guild,
    command: dict[str, Any],
    staff: discord.Role | None,
    sink: dict[str, Any],
) -> None:
    shared = overwrites.info(guild, staff)
    category = await channels.ensure_category(
        guild,
        int_or_none(command.get("category_id")),
        naming.info_category_name(str(command.get("event_name") or "")),
        shared,
    )
    sink["category_id"] = category.id
    for purpose, key in zip(naming.INFO_CHANNELS, _INFO_KEYS, strict=True):
        channel = await channels.ensure_text(
            guild,
            category,
            int_or_none(command.get(key)),
            naming.info_channel_name(purpose),
            shared,
        )
        sink[key] = channel.id
        if purpose == "rules":
            sink["rules_message_id"] = await ensure_rules(
                channel,
                int_or_none(command.get("rules_message_id")),
                str(command.get("rules") or ""),
            )


async def _part(label: str, step: Awaitable[None]) -> bool:
    """Run one part. A Discord error fails this part only. Returns success."""
    try:
        await step
    except discord.HTTPException as exc:
        logger.error("FrenzyService: {} failed - {}", label, exc)
        return False
    return True


async def apply(
    guild: discord.Guild,
    command: dict[str, Any],
    staff: discord.Role | None,
    sink: dict[str, Any],
    report: Callable[[], Awaitable[object]] | None = None,
) -> list[str]:
    """Apply every part of the event. Returns the labels of the parts that failed.

    *report* runs after each part, so api-backend holds the ids while Discord
    rate limits slow the rest of a large setup.
    """
    failed: list[str] = []
    if not await _part("info channels", _apply_info(guild, command, staff, sink)):
        failed.append("info channels")
    if report is not None:
        await report()
    seeds = {t["team_id"]: t for t in sink["teams"]}
    for team in command.get("teams", []):
        label = f"team {team.get('name')!r}"
        step = apply_team(guild, team, staff, seeds[int(team["team_id"])])
        if not await _part(label, step):
            failed.append(label)
        if report is not None:
            await report()
    return failed


async def teardown(guild: discord.Guild, command: dict[str, Any]) -> dict[str, Any]:
    """Delete every object of the event and report every id as cleared."""
    for team in command.get("teams", []):
        await teardown_team(guild, team)
    for key in (*_INFO_KEYS, "category_id"):
        await guild_objects.delete_channel(guild, int_or_none(command.get(key)), REASON)
    return empty_result()
