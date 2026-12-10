"""The standings card: the picked bench candidate C2 Podium with the G2 graph.

The heading, the graph, the top three with their own headings, the other teams
as short lines, the update time and a link to the site. Bench page:
`previews/frenzy/discord-standings.html`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import discord
from discord.utils import escape_markdown

from core.site_url import SITE_URL

ACCENT = discord.Colour(0xF0B232)
GRAPH_FILE = "standings.webp"
STANDINGS_PATH = "/activities/frenzy"


def _podium_line(rank: int, team: dict[str, Any]) -> str:
    pending = int(team["pending_points"])
    extra = f" · {pending:,} pending" if pending else ""
    name = escape_markdown(str(team["name"]))
    return f"### {rank}. {name}\n**{int(team['total_points']):,}** points{extra}"


def _rest_lines(teams: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"{rank}. {escape_markdown(str(t['name']))} · {int(t['total_points']):,}"
        for rank, t in enumerate(teams, start=4)
    )


def card_children(command: dict[str, Any], now: datetime) -> list[discord.ui.Item[Any]]:
    teams: list[dict[str, Any]] = command.get("teams") or []
    title = escape_markdown(str(command.get("event_name") or "PVM Frenzy"))
    children: list[discord.ui.Item[Any]] = [
        discord.ui.TextDisplay(content=f"## {title} standings"),
        discord.ui.MediaGallery(
            discord.MediaGalleryItem(
                f"attachment://{GRAPH_FILE}",
                description="Points per team, with pending points in grey",
            )
        ),
    ]
    children += [
        discord.ui.TextDisplay(content=_podium_line(rank, team))
        for rank, team in enumerate(teams[:3], start=1)
    ]
    if not teams:
        children.append(discord.ui.TextDisplay(content="No teams yet."))
    if teams[3:]:
        children += [
            discord.ui.Separator(),
            discord.ui.TextDisplay(content=_rest_lines(teams[3:])),
        ]
    children += [
        discord.ui.Separator(),
        discord.ui.TextDisplay(content=f"-# Updated <t:{int(now.timestamp())}:R>"),
        discord.ui.ActionRow(
            discord.ui.Button(
                label="Open the standings", url=f"{SITE_URL}{STANDINGS_PATH}"
            )
        ),
    ]
    return children


def standings_view(command: dict[str, Any], now: datetime) -> discord.ui.LayoutView:
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(
        discord.ui.Container(*card_children(command, now), accent_colour=ACCENT)
    )
    return view
