"""A stand-in for `TextChannel.history`, which discord.py returns as an async iterator."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import MagicMock


class _Messages:
    def __init__(self, messages: list[Any]) -> None:
        self._messages = messages

    def __aiter__(self) -> AsyncIterator[Any]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[Any]:
        for message in self._messages:
            yield message


def history(*messages: Any) -> MagicMock:
    """A `history(limit=...)` mock that yields *messages*, newest first."""
    return MagicMock(side_effect=lambda **_kw: _Messages(list(messages)))


def own_message(bot_id: int, message_id: int, content: str = "") -> MagicMock:
    """A bot message with one text display, as the frenzy cards post."""
    import discord

    message = MagicMock()
    message.id = message_id
    message.author.id = bot_id
    message.components = [
        discord.components.TextDisplay({"type": 10, "content": content})
    ]
    message.edit = MagicMock(side_effect=_async_none)
    return message


async def _async_none(*_a: Any, **_kw: Any) -> None:
    return None
