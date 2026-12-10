"""A setup claims the objects a run made before its report was lost, and only those."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from features.frenzy import provisioning
from features.frenzy.adopt import adopt_ids


def _named(spec: type, oid: int, name: str) -> MagicMock:
    obj = MagicMock(spec=spec)
    obj.id = oid
    obj.name = name
    return obj


def _category(oid: int, name: str, overwrites: dict[Any, Any]) -> MagicMock:
    category = _named(discord.CategoryChannel, oid, name)
    category.overwrites = overwrites
    category.text_channels = []
    category.voice_channels = []
    category.channels = []
    return category


def _team_guild(linked: bool) -> MagicMock:
    role = _named(discord.Role, 10, "Abyssal Ashes")
    grant = discord.PermissionOverwrite(view_channel=True)
    category = _category(11, "Abyssal Ashes", {role: grant} if linked else {})
    category.text_channels = [
        _named(discord.TextChannel, 12, "abyssal-ashes-general"),
        _named(discord.TextChannel, 13, "abyssal-ashes-planning"),
    ]
    category.voice_channels = [
        _named(discord.VoiceChannel, 14 + n, f"Abyssal Ashes {n + 1}") for n in range(3)
    ]
    info = _category(20, "PVM Frenzy", {})
    rules = _named(discord.TextChannel, 21, "frenzy-rules")
    info.text_channels = info.channels = [rules]
    guild = MagicMock()
    guild.categories = [info, category]
    return guild


def _command() -> dict[str, Any]:
    team = {"team_id": "41", "name": "Abyssal Ashes", "slug": "abyssal-ashes"}
    return {"event_name": "PVM Frenzy", "category_id": None, "teams": [team]}


@pytest.mark.parametrize("linked", [True, False])
def test_setup_claims_only_linked_team_objects(linked: bool) -> None:
    adopted = adopt_ids(_team_guild(linked), _command())

    team = adopted["teams"][0]
    if linked:
        assert (team["role_id"], team["category_id"]) == ("10", "11")
        assert team["general_channel_id"] == "12"
        assert team["voice_channel_ids"] == ["14", "15", "16"]
    else:
        assert team.get("role_id") is None
        assert team.get("category_id") is None
    assert adopted["category_id"] == "20"
    assert adopted["rules_channel_id"] == "21"


def test_info_category_needs_a_frenzy_channel() -> None:
    guild = MagicMock()
    guild.categories = [_category(30, "PVM Frenzy", {})]
    assert adopt_ids(guild, _command())["category_id"] is None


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
