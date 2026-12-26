"""The calendar Discord seam against the shared fixture, with a mocked guild."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from features.calendar import report, site_events
from features.calendar.commands import apply_command
from features.calendar.service import CHANNEL, CalendarService
from features.calendar.site_events import SiteEventKeeper

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
_BOT = 1

pytestmark = pytest.mark.skipif(
    not _FIXTURES.exists(),
    reason="root fixtures/ not present (submodule-only checkout)",
)


def _fixture() -> dict[str, Any]:
    return json.loads((_FIXTURES / "calendar_discord.json").read_text())


def _cover(url: str | None) -> MagicMock | None:
    if url is None:
        return None
    asset = MagicMock()
    asset.with_size.return_value.url = url
    return asset


def _event(source: dict[str, Any], cover: str | None = None) -> MagicMock:
    """A planned event of the bot that looks like `source`. An edit changes it."""
    event = MagicMock(
        id=int(source.get("id", 7)),
        description=source["description"],
        start_time=datetime.fromisoformat(source["starts_at"]),
        end_time=datetime.fromisoformat(source["ends_at"]),
        location=source["location"],
        status=discord.EventStatus.scheduled,
        creator_id=_BOT,
        cover_image=_cover(cover),
    )
    event.name = source["name"]
    event.cancel, event.end = AsyncMock(), AsyncMock()

    async def edit(**fields: Any) -> MagicMock:
        for name in fields.keys() - {"image", "reason"}:
            setattr(event, name, fields[name])
        if "image" in fields:
            event.cover_image = _cover("made" if fields["image"] else None)
        return event

    event.edit = AsyncMock(side_effect=edit)
    return event


def _guild(*events: MagicMock) -> MagicMock:
    guild = MagicMock()
    guild.me.id = _BOT
    guild.fetch_scheduled_events = AsyncMock(return_value=list(events))
    guild.fetch_scheduled_event = AsyncMock(side_effect=events)
    guild.create_scheduled_event = AsyncMock(
        side_effect=lambda **fields: _event(
            {
                **_fixture()["site_events"]["events"][0],
                "location": fields.get("location"),
            }
        )
    )
    return guild


@pytest.fixture
def posted(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    post = AsyncMock(return_value=True)
    monkeypatch.setattr(report, "post_result", post)
    monkeypatch.setattr(site_events, "post_result", post)
    return post


def _keeper(guild: MagicMock) -> SiteEventKeeper:
    return SiteEventKeeper(guild, AsyncMock(return_value=b"image"))


def test_channel_matches_contract() -> None:
    assert _fixture()["channel"] == CHANNEL


async def test_report_matches_contract(posted: AsyncMock) -> None:
    expected = _fixture()["report"]
    source = expected["events"][0]
    event = _event(source, source["image_url"])
    event.channel_id = int(source["channel_id"])
    event.channel.name = source["channel_name"]
    event.user_count = source["interested"]
    event.url = source["url"]
    people = [MagicMock(display_name=name) for name in source["interested_names"]]

    async def users(limit: int) -> Any:
        for person in people[:limit]:
            yield person

    event.users = users
    host = MagicMock(display_name=source["host_name"], bot=False)
    guild = _guild(event)
    guild.get_member = lambda user_id: host if user_id == _BOT else None

    await report.report_events(guild)

    posted.assert_awaited_once_with(report.REPORT_PATH, expected)


async def test_new_site_event_is_created_with_cover(posted: AsyncMock) -> None:
    fixture = _fixture()
    guild = _guild()

    await _keeper(guild).keep(fixture["site_events"])

    made = guild.create_scheduled_event.await_args.kwargs
    assert made["location"] == fixture["site_events"]["events"][0]["location"]
    assert made["entity_type"] is discord.EntityType.external
    posted.assert_awaited_once_with(
        site_events.COVER_PATH, {**fixture["cover"], "image_url": "made"}
    )


async def test_hand_change_is_put_back_once(posted: AsyncMock) -> None:
    wanted = _fixture()["site_events"]
    wanted["events"][0]["banner_path"] = None
    event = _event({**wanted["events"][0], "name": "Renamed by hand"})
    keeper = _keeper(_guild(event))

    await keeper.keep(wanted)
    await keeper.keep(wanted)

    assert event.name == wanted["events"][0]["name"]
    assert event.edit.await_count == 1


async def test_text_discord_rewrites_is_sent_once(posted: AsyncMock) -> None:
    wanted = _fixture()["site_events"]
    wanted["events"][0]["banner_path"] = None
    event = _event({**wanted["events"][0], "description": "stored form"})
    event.edit = AsyncMock(return_value=event)
    wanted["events"][0]["description"] = "sent form"
    keeper = _keeper(_guild(event))

    await keeper.keep(wanted)
    await keeper.keep(wanted)

    assert event.edit.await_count == 1


@pytest.mark.parametrize(("creator_id", "cancelled"), [(_BOT, 1), (99, 0)])
async def test_only_own_dropped_event_closes(creator_id: int, cancelled: int) -> None:
    wanted = _fixture()["site_events"]
    event = _event(wanted["events"][0])
    event.creator_id = creator_id

    await _keeper(_guild(event)).keep({**wanted, "events": []})

    assert event.cancel.await_count == cancelled


async def test_copy_of_a_site_event_closes(posted: AsyncMock) -> None:
    wanted = _fixture()["site_events"]
    wanted["events"][0]["banner_path"] = None
    newer = _event({**wanted["events"][0], "id": 9})
    older = _event({**wanted["events"][0], "id": 8})
    guild = _guild(newer, older)

    await _keeper(guild).keep(wanted)

    assert (older.cancel.await_count, newer.cancel.await_count) == (0, 1)
    guild.create_scheduled_event.assert_not_awaited()


class _Valkey:
    """One Valkey that two bots share. `lock_is_free` answers the compare lock."""

    def __init__(self, lock_is_free: bool = True) -> None:
        self.claimed: set[str] = set()
        self.get = AsyncMock(return_value=None)
        self.held = AsyncMock()
        self.held.acquire.return_value = lock_is_free

    async def set(self, key: str, _value: str, *, nx: bool, ex: int) -> bool | None:
        assert nx and ex
        if key in self.claimed:
            return None
        self.claimed.add(key)
        return True

    @asynccontextmanager
    async def pipeline(self) -> AsyncGenerator[MagicMock]:
        yield MagicMock(execute=AsyncMock())

    def lock(self, _name: str, timeout: int) -> AsyncMock:
        assert timeout
        return self.held


def _share(monkeypatch: pytest.MonkeyPatch, valkey: _Valkey) -> None:
    @asynccontextmanager
    async def connected() -> AsyncGenerator[_Valkey]:
        yield valkey

    monkeypatch.setattr("core.command_channel.connected", connected)


async def test_two_bots_create_one_event(monkeypatch: pytest.MonkeyPatch) -> None:
    _share(monkeypatch, _Valkey())
    monkeypatch.setattr("features.calendar.service.report_events", AsyncMock())
    guild = _guild()
    bots = [CalendarService(guild, MagicMock()) for _ in range(2)]
    command = _fixture()["commands"]["create"]

    await asyncio.gather(*(bot._answer(command) for bot in bots))

    assert guild.create_scheduled_event.await_count == 1


@pytest.mark.parametrize(("is_free", "created"), [(True, 1), (False, 0)])
async def test_only_lock_holder_compares(
    monkeypatch: pytest.MonkeyPatch, posted: AsyncMock, is_free: bool, created: int
) -> None:
    valkey = _Valkey(lock_is_free=is_free)
    _share(monkeypatch, valkey)
    wanted = _fixture()["site_events"]
    wanted["events"][0]["banner_path"] = None
    monkeypatch.setattr(
        "features.calendar.service.fetch_object", AsyncMock(return_value=wanted)
    )
    guild = _guild()

    await CalendarService(guild, MagicMock())._keep_site_events()

    assert guild.create_scheduled_event.await_count == created
    assert valkey.held.release.await_count == created


async def test_create_command_reaches_discord() -> None:
    command = _fixture()["commands"]["create"]
    guild = _guild()

    await apply_command(guild, command, None)

    made = guild.create_scheduled_event.await_args.kwargs
    assert made["location"] == command["event"]["location"]
    assert made["start_time"] == datetime.fromisoformat(command["event"]["starts_at"])


async def test_edit_command_moves_the_event() -> None:
    fixture = _fixture()
    command = fixture["commands"]["edit"]
    event = _event(fixture["report"]["events"][0])
    guild = _guild(event)
    guild.get_channel.return_value = MagicMock(spec=discord.VoiceChannel)

    event_id = await apply_command(guild, command, None)

    assert str(event_id) == command["event_id"]
    assert event.start_time == datetime.fromisoformat(command["event"]["starts_at"])


async def test_cancel_command_ends_a_running_event() -> None:
    fixture = _fixture()
    event = _event(fixture["report"]["events"][0])
    event.status = discord.EventStatus.active

    await apply_command(_guild(event), fixture["commands"]["cancel"], None)

    assert (event.end.await_count, event.cancel.await_count) == (1, 0)
