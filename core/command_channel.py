"""Read JSON commands from one Valkey pubsub channel, reconnecting on a lost link."""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from loguru import logger

if TYPE_CHECKING:
    from valkey.asyncio import Valkey

_VALKEY_URI = os.getenv("VALKEY_URI", "redis://localhost:6379")
_RECONNECT_DELAY = 5


@asynccontextmanager
async def connected() -> AsyncGenerator[Valkey]:
    """A client for a short read or write, closed afterwards."""
    from valkey.asyncio import Valkey as ValkeyClient

    client: Valkey = ValkeyClient.from_url(_VALKEY_URI)
    try:
        yield client
    finally:
        await client.aclose()


async def listen(channel: str, on_command: Callable[[dict[str, Any]], None]) -> None:
    """Call *on_command* with each JSON object published on *channel*, until cancelled.

    The blocking read builds its own client with `socket_timeout=None`, because a
    pubsub read waits without a limit.
    """
    from valkey.asyncio import Valkey as ValkeyClient

    while True:
        client: ValkeyClient = ValkeyClient.from_url(_VALKEY_URI, socket_timeout=None)
        try:
            async with client.pubsub() as ps:
                await ps.subscribe(channel)
                logger.info("subscribed to {}", channel)
                async for raw in ps.listen():
                    if raw["type"] != "message":
                        continue
                    try:
                        command = json.loads(raw["data"])
                    except ValueError as exc:
                        logger.warning("{}: unreadable payload - {}", channel, exc)
                        continue
                    on_command(command)
        except asyncio.CancelledError:
            logger.info("{}: subscriber shutting down", channel)
            await client.aclose()
            return
        except Exception as exc:
            logger.warning(
                "{}: connection lost ({}), reconnecting in {}s",
                channel,
                exc,
                _RECONNECT_DELAY,
            )
            await client.aclose()
            await asyncio.sleep(_RECONNECT_DELAY)
