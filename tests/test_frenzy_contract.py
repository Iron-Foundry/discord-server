"""The frenzy Discord seam against the shared fixture, with a mocked guild."""

from __future__ import annotations

import json
from itertools import count
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from _channel_history import history, own_message

from features.frenzy import naming, provisioning, rules_post
from features.frenzy.known_ids import fill_known
from features.frenzy.service import CHANNEL

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"

pytestmark = pytest.mark.skipif(
    not _FIXTURES.exists(),
    reason="root fixtures/ not present (submodule-only checkout)",
)


def _fixture() -> dict[str, Any]:
    return json.loads((_FIXTURES / "frenzy_discord.json").read_text())


def _guild() -> MagicMock:
    ids = count(920000000000000001)
    guild = MagicMock()
    guild.get_role.return_value = None
    guild.get_channel.return_value = None
    guild.get_member.return_value = None

    def _made(*_a: Any, **_kw: Any) -> AsyncMock:
        obj = AsyncMock()
        obj.id = next(ids)
        obj.members = []
        obj.history = history()
        return obj

    for name in (
        "create_role",
        "create_category",
        "create_text_channel",
        "create_voice_channel",
    ):
        setattr(guild, name, AsyncMock(side_effect=_made))
    return guild


def test_subscribed_channel_matches_contract() -> None:
    assert _fixture()["channel"] == CHANNEL


async def test_setup_result_matches_contract_shape() -> None:
    fixture = _fixture()
    command = fixture["command"]
    result = provisioning.seed_result(command)
    await provisioning.apply(_guild(), command, None, result)

    assert set(result) == set(fixture["result"])
    team = result["teams"][0]
    assert set(team) == set(fixture["result"]["teams"][0])
    assert team["team_id"] == 41
    assert len(team["voice_channel_ids"]) == fixture["voice_channels_per_team"]
    assert result["rules_message_id"] is not None


async def test_failed_info_part_keeps_ids_and_teams_apply() -> None:
    fixture = _fixture()
    command = {**fixture["command"], "standings_channel_id": "910000000000000003"}
    guild = _guild()
    made = guild.create_text_channel.side_effect

    def _text(name: str, **kw: Any) -> AsyncMock:
        if name.startswith("frenzy-"):
            raise discord.HTTPException(MagicMock(status=500), "boom")
        return made(name, **kw)

    guild.create_text_channel = AsyncMock(side_effect=_text)
    result = provisioning.seed_result(command)
    failed = await provisioning.apply(guild, command, None, result)

    assert failed == ["info channels"]
    assert result["standings_channel_id"] == 910000000000000003
    assert result["teams"][0]["general_channel_id"] is not None


async def test_teardown_reports_every_id_cleared() -> None:
    fixture = _fixture()
    result = await provisioning.teardown(_guild(), fixture["command"])
    assert result == fixture["teardown_result"]


@pytest.mark.parametrize(
    ("command_value", "known_value", "expected"),
    [(None, "9", "9"), ("5", "9", "5"), (None, None, None)],
)
def test_fill_known_fills_only_missing_ids(
    command_value: str | None, known_value: str | None, expected: str | None
) -> None:
    command = {
        "category_id": command_value,
        "teams": [{"team_id": "41", "role_id": command_value}],
    }
    known = {
        "category_id": known_value,
        "teams": [{"team_id": 41, "role_id": known_value}],
    }
    filled = fill_known(command, known)
    assert filled["category_id"] == expected
    assert filled["teams"][0]["role_id"] == expected


def test_team_channels_carry_the_team_name() -> None:
    assert (
        naming.team_text_name("Zamorak's Chosen", "z", "general")
        == "zamorak-s-chosen-general"
    )
    assert naming.team_voice_name("Abyssal Ashes", 2) == "Abyssal Ashes 2"
    assert len(naming.team_text_name("x" * 200, "x", "planning")) == 100


@pytest.mark.parametrize(
    ("stored_id", "posted", "rules", "edits"),
    [
        (5, "Be kind.", "Be kind.", 0),
        (5, "Old", "New", 1),
        (5, rules_post.PLACEHOLDER, "", 0),
        (None, "Old", "New", 1),
    ],
)
async def test_rules_message_is_edited_never_posted_twice(
    stored_id: int | None, posted: str, rules: str, edits: int
) -> None:
    message = own_message(1, 5, posted)
    channel = MagicMock()
    channel.guild.me.id = 1
    channel.fetch_message = AsyncMock(return_value=message)
    channel.history = history(message)
    channel.send = AsyncMock()

    assert await rules_post.ensure_rules(channel, stored_id, rules) == 5
    assert message.edit.call_count == edits
    channel.send.assert_not_awaited()
