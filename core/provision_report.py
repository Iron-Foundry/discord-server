"""Exchange provisioning data with api-backend: report ids, read resync commands."""

from __future__ import annotations

import os
from typing import Any

import httpx
from loguru import logger

_TIMEOUT = 15


def _api() -> tuple[str, str] | None:
    api_url = os.getenv("API_BACKEND_URL", "").rstrip("/")
    api_key = os.getenv("METRICS_API_KEY", "")
    if not api_url or not api_key:
        logger.warning("provisioning: API_BACKEND_URL or METRICS_API_KEY not set")
        return None
    return api_url, api_key


async def post_result(path: str, result: dict[str, Any]) -> bool:
    """Send *result* to api-backend at *path* with the service key. Returns success."""
    api = _api()
    if api is None:
        return False
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
            response = await http.post(
                f"{api[0]}{path}",
                json=result,
                headers={"verification-code": api[1]},
            )
    except Exception as exc:
        logger.warning("provisioning: failed to report {} - {}", path, exc)
        return False
    if response.status_code >= 400:
        logger.warning(
            "provisioning: {} returned HTTP {} - {}",
            path,
            response.status_code,
            response.text,
        )
        return False
    return True


async def fetch_commands(path: str) -> list[dict[str, Any]]:
    """Read a list of commands from api-backend. A failure reads as no commands.

    A start-up resync that cannot reach api-backend skips: the next change on
    the website syncs again.
    """
    commands = await _read_json(path)
    return commands if isinstance(commands, list) else []


async def fetch_object(path: str) -> dict[str, Any] | None:
    """Read one JSON object from api-backend, or None when the read fails."""
    body = await _read_json(path)
    return body if isinstance(body, dict) else None


async def fetch_file(path: str) -> bytes:
    """Read an uploaded file from api-backend. A failure raises."""
    api = _api()
    if api is None:
        raise RuntimeError("API_BACKEND_URL or METRICS_API_KEY not set")
    async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
        response = await http.get(f"{api[0]}{path}")
    response.raise_for_status()
    return response.content


async def _read_json(path: str) -> Any:
    api = _api()
    if api is None:
        return None
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
            response = await http.get(
                f"{api[0]}{path}", headers={"verification-code": api[1]}
            )
        response.raise_for_status()
    except Exception as exc:
        logger.warning("provisioning: could not read {} - {}", path, exc)
        return None
    return response.json()
