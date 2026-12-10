"""The standings graph: one bar per team, approved points and pending points.

The sizes, colours and fonts match the picked bench candidate, G2 Totals in
`previews/frenzy/discord-standings.html`. The colours are the website's team
colours, indexed by board order, so a team keeps its colour when its rank moves.
"""

from __future__ import annotations

import io
from typing import Any

import plotly.graph_objects as go
from PIL import Image

WIDTH, HEIGHT = 1100, 560
TEAM_COLORS = [
    "hsl(220,70%,55%)",
    "hsl(140,60%,45%)",
    "hsl(280,65%,60%)",
    "hsl(30,80%,55%)",
    "hsl(0,65%,55%)",
    "hsl(180,55%,45%)",
    "hsl(55,75%,50%)",
    "hsl(320,65%,60%)",
]
CARD = "#2b2d31"
TEXT = "#dbdee1"
GRID = "#3f4147"
PENDING = "#4e5058"
FONT = {"family": "Noto Sans, Helvetica, Arial, sans-serif", "size": 20, "color": TEXT}


def team_colour(colour_index: int) -> str:
    return TEAM_COLORS[colour_index % len(TEAM_COLORS)]


def totals_figure(teams: list[dict[str, Any]]) -> go.Figure:
    """Ranked teams drawn top to bottom, most points first."""
    ranked = teams[::-1]
    names = [str(t["name"]) for t in ranked]
    fig = go.Figure()
    fig.add_bar(
        y=names,
        x=[int(t["total_points"]) for t in ranked],
        orientation="h",
        name="Approved",
        marker_color=[team_colour(int(t["colour_index"])) for t in ranked],
    )
    fig.add_bar(
        y=names,
        x=[int(t["pending_points"]) for t in ranked],
        orientation="h",
        name="Pending",
        marker_color=PENDING,
    )
    fig.update_layout(
        barmode="stack",
        width=WIDTH,
        height=HEIGHT,
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=FONT,
        margin={"l": 80, "r": 30, "t": 20, "b": 50},
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickformat=",", ticksuffix="  ")
    return fig


def totals_webp(teams: list[dict[str, Any]]) -> bytes:
    """The graph as lossless WebP. Blocking: kaleido runs a renderer process."""
    png = totals_figure(teams).to_image(format="png", width=WIDTH, height=HEIGHT)
    out = io.BytesIO()
    Image.open(io.BytesIO(png)).save(out, "WEBP", lossless=True)
    return out.getvalue()
