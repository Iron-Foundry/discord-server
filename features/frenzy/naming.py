"""Discord names for a frenzy event and its teams, computed from the website's names.

Discord lowercases and hyphenates text channel names, so the text names are
slugs. Each team channel name starts with the team name, so a search shows the
team it belongs to.
"""

from __future__ import annotations

import re

_NON_SLUG = re.compile(r"[^a-z0-9]+")
_LIMIT = 100

INFO_CHANNELS = ("rules", "standings", "announcements")
TEAM_TEXT_CHANNELS = ("general", "planning", "drops")
TEAM_TEXT_KEYS = tuple(f"{p}_channel_id" for p in TEAM_TEXT_CHANNELS)


def _slug(name: str, fallback: str) -> str:
    return _NON_SLUG.sub("-", name.lower()).strip("-") or fallback or "team"


def team_name(name: str) -> str:
    """The team's category and role name."""
    return (name or "Team")[:_LIMIT]


def team_text_name(name: str, fallback_slug: str, purpose: str) -> str:
    suffix = f"-{purpose}"
    return _slug(name, fallback_slug)[: _LIMIT - len(suffix)] + suffix


def team_voice_name(name: str, number: int) -> str:
    suffix = f" {number}"
    return (name or "Team")[: _LIMIT - len(suffix)] + suffix


def info_category_name(event_name: str) -> str:
    return (event_name or "PVM Frenzy")[:_LIMIT]


def info_channel_name(purpose: str) -> str:
    return f"frenzy-{purpose}"
