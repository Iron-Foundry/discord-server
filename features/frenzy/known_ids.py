"""Fill a command's missing ids from the last result this bot reported.

api-backend can publish a second sync before it has stored the ids of the first.
That command carries null ids for objects that exist, and applying it would make
duplicates. The service runs commands one at a time and fills such gaps here.
"""

from __future__ import annotations

from typing import Any

from . import naming

_TEAM_KEYS = ("role_id", "category_id", *naming.TEAM_TEXT_KEYS)


def _filled(value: Any, known: Any) -> Any:
    return known if value in (None, "", []) and known not in (None, []) else value


def fill_known(command: dict[str, Any], known: dict[str, Any] | None) -> dict[str, Any]:
    """A copy of *command* with each missing id taken from *known*."""
    if not known:
        return command
    result = dict(command)
    for key, value in known.items():
        if key != "teams" and key in result:
            result[key] = _filled(result[key], value)
    by_team = {str(t["team_id"]): t for t in known.get("teams", [])}
    teams = []
    for team in command.get("teams", []):
        merged = dict(team)
        seen = by_team.get(str(team.get("team_id")), {})
        for key in (*_TEAM_KEYS, "voice_channel_ids"):
            merged[key] = _filled(merged.get(key), seen.get(key))
        teams.append(merged)
    result["teams"] = teams
    return result


def without_team(known: dict[str, Any], team_id: Any) -> dict[str, Any]:
    teams = [t for t in known.get("teams", []) if str(t["team_id"]) != str(team_id)]
    return {**known, "teams": teams}
