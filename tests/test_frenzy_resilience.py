"""A frenzy sync puts a channel back after a hand rename, move or permission sync."""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import discord

from features.frenzy import service as frenzy_service
from features.frenzy.channels import REASON
from features.frenzy.service import FrenzyService
from features.frenzy.team_shape import apply_team


def _channel(spec: type, oid: int, name: str, category_id: int | None) -> MagicMock:
    channel = MagicMock(spec=spec)
    channel.id = oid
    channel.name = name
    channel.category_id = category_id
    channel.edit = AsyncMock()
    channel.set_permissions = AsyncMock()
    channel.overwrites_for = MagicMock(return_value=discord.PermissionOverwrite())
    return channel


def _guild(objects: dict[int, Any], role: MagicMock) -> MagicMock:
    guild = MagicMock()
    guild.get_channel = MagicMock(side_effect=objects.get)
    guild.get_role = MagicMock(side_effect={role.id: role}.get)
    guild.get_member.return_value = None
    for name in ("create_role", "create_category", "create_text_channel"):
        setattr(guild, name, AsyncMock())
    guild.create_voice_channel = AsyncMock(
        side_effect=lambda *a, **kw: MagicMock(id=30)
    )
    return guild


async def test_sync_restores_moved_renamed_unsynced_channel() -> None:
    role = MagicMock(id=10, members=[])
    role.name = "Abyssal Ashes"
    category = _channel(discord.CategoryChannel, 11, "Abyssal Ashes", None)
    general = _channel(discord.TextChannel, 12, "renamed-by-hand", 99)
    guild = _guild({11: category, 12: general}, role)
    team = {
        "team_id": "41",
        "name": "Abyssal Ashes",
        "slug": "abyssal-ashes",
        "role_id": "10",
        "category_id": "11",
        "general_channel_id": "12",
        "member_user_ids": [],
    }
    sink: dict[str, Any] = {"team_id": 41, "voice_channel_ids": []}

    await apply_team(guild, team, None, sink)

    general.edit.assert_any_await(name="abyssal-ashes-general", reason=REASON)
    general.edit.assert_any_await(category=category, reason=REASON)
    granted = {
        call.args[0]: call.kwargs["overwrite"]
        for call in general.set_permissions.await_args_list
    }
    assert granted[role].view_channel is True
    assert granted[role].pin_messages is True
    assert granted[guild.default_role].view_channel is False
    assert granted[guild.me].view_channel is True
    assert sink["general_channel_id"] == 12
    guild.create_category.assert_not_awaited()


async def test_ready_twice_listens_once_and_resyncs() -> None:
    service = FrenzyService(guild=MagicMock(), client=MagicMock())
    commands = [
        {"action": "sync", "event_id": "7"},
        {"action": "standings", "event_id": "7"},
    ]

    async def _forever(*_a: Any) -> None:
        await asyncio.Event().wait()

    listen = AsyncMock(side_effect=_forever)
    with (
        patch.object(frenzy_service.command_channel, "listen", listen),
        patch.object(
            frenzy_service, "fetch_commands", AsyncMock(return_value=commands)
        ),
        patch.object(FrenzyService, "handle", AsyncMock()) as handle,
    ):
        await service.post_ready()
        await service.post_ready()
        while service._pending:
            await asyncio.gather(*list(service._pending))

    assert listen.await_count == 1
    handled = [call.args[0]["action"] for call in handle.await_args_list]
    assert sorted(handled) == ["standings", "sync", "sync"]
    assert service._task is not None
    service._task.cancel()
