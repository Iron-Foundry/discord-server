"""A setup claims the objects an earlier setup made, and never a server's own objects."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from features.frenzy import provisioning
from features.frenzy.adopt import adopt_ids

_EVERYONE_PERMS = discord.Permissions(view_channel=True, send_messages=True)


def _named(spec: type, oid: int, name: str) -> MagicMock:
    obj = MagicMock(spec=spec)
    obj.id = oid
    obj.name = name
    return obj


def _role(oid: int, name: str, **flags: bool) -> MagicMock:
    role = _named(discord.Role, oid, name)
    role.managed = False
    role.is_default.return_value = False
    role.permissions = discord.Permissions(_EVERYONE_PERMS.value, **flags)
    role.__lt__ = lambda self, other: True
    return role


def _category(oid: int, name: str, overwrites: dict[Any, Any]) -> MagicMock:
    category = _named(discord.CategoryChannel, oid, name)
    category.overwrites = overwrites
    category.overwrites_for = lambda target: overwrites.get(
        target, discord.PermissionOverwrite()
    )
    category.text_channels = category.voice_channels = category.channels = []
    return category


def _guild(role: MagicMock) -> MagicMock:
    guild = MagicMock()
    guild.default_role.permissions = _EVERYONE_PERMS
    seen = discord.PermissionOverwrite(view_channel=True)
    team = _category(
        11,
        "Abyssal Ashes",
        {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: seen,
            role: seen,
        },
    )
    team.text_channels = [
        _named(discord.TextChannel, 12, "abyssal-ashes-general"),
        _named(discord.TextChannel, 13, "abyssal-ashes-planning"),
    ]
    team.voice_channels = [
        _named(discord.VoiceChannel, 14 + n, f"Abyssal Ashes {n + 1}") for n in range(3)
    ]
    info = _category(
        20,
        "PVM Frenzy",
        {
            guild.default_role: discord.PermissionOverwrite(send_messages=False),
            guild.me: seen,
        },
    )
    info.text_channels = info.channels = [
        _named(discord.TextChannel, 21, "frenzy-rules")
    ]
    guild.categories = [info, team]
    return guild


def _command(claimed: list[str] | None = None) -> dict[str, Any]:
    team = {"team_id": "41", "name": "Abyssal Ashes", "slug": "abyssal-ashes"}
    return {
        "event_name": "PVM Frenzy",
        "category_id": None,
        "claimed_ids": claimed or [],
        "teams": [team],
    }


def test_setup_claims_the_bot_made_objects() -> None:
    adopted = adopt_ids(_guild(_role(10, "Abyssal Ashes")), _command(), None)

    team = adopted["teams"][0]
    assert (team["role_id"], team["category_id"]) == ("10", "11")
    assert team["general_channel_id"] == "12"
    assert team["voice_channel_ids"] == ["14", "15", "16"]
    assert (adopted["category_id"], adopted["rules_channel_id"]) == ("20", "21")


@pytest.mark.parametrize(
    "case", ["role_with_permissions", "staff_role", "other_event", "not_private"]
)
def test_setup_never_claims_a_server_object(case: str) -> None:
    role = _role(10, "Abyssal Ashes", administrator=case == "role_with_permissions")
    guild = _guild(role)
    if case == "not_private":
        guild.categories[1].overwrites_for = lambda _t: discord.PermissionOverwrite()
    staff = role if case == "staff_role" else None
    claimed = ["11"] if case == "other_event" else []

    team = adopt_ids(guild, _command(claimed), staff)["teams"][0]
    assert team.get("role_id") is None
    assert team.get("category_id") is None


def test_two_teams_never_claim_one_category() -> None:
    command = _command()
    command["teams"] = [command["teams"][0], {**command["teams"][0], "team_id": "42"}]
    teams = adopt_ids(_guild(_role(10, "Abyssal Ashes")), command, None)["teams"]
    assert teams[0]["category_id"] == "11"
    assert teams[1].get("category_id") is None


async def test_setup_reports_after_each_part() -> None:
    command = {**_command(), "teams": [*_command()["teams"], {"team_id": "42"}]}
    report = AsyncMock()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(provisioning, "_apply_info", AsyncMock())
        mp.setattr(provisioning, "apply_team", AsyncMock())
        await provisioning.apply(
            MagicMock(), command, None, provisioning.seed_result(command), report
        )
    assert report.await_count == 3
