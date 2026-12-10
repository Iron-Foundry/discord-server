"""Report provisioned ids back to api-backend, which owns the tile race tables."""

from __future__ import annotations

from typing import Any

from core.provision_report import post_result


async def report_result(event_id: str, result: dict[str, Any]) -> bool:
    """POST the created (or cleared) ids for one event. Returns success."""
    return await post_result(f"/tilerace/events/{event_id}/discord/result", result)
