"""The rules message in the frenzy rules channel, kept equal to the website's text."""

from __future__ import annotations

import discord

from .own_message import find_own_message

_NO_MENTIONS = discord.AllowedMentions.none()
PLACEHOLDER = "No rules yet."


def rules_view(rules: str) -> discord.ui.LayoutView:
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(discord.ui.TextDisplay(content=rules))
    return view


def posted_text(message: discord.Message) -> str | None:
    """The text of a rules message this module posted, or None for another shape."""
    first = message.components[0] if message.components else None
    return first.content if isinstance(first, discord.components.TextDisplay) else None


async def ensure_rules(
    channel: discord.TextChannel, message_id: int | None, rules: str
) -> int:
    """Post or edit the rules message, the placeholder when there are no rules.

    An unchanged text costs one fetch and no edit, because every roster sync
    reaches this function. Returns the message id.
    """
    text = rules or PLACEHOLDER
    message = await find_own_message(channel, message_id)
    if message is None:
        sent = await channel.send(view=rules_view(text), allowed_mentions=_NO_MENTIONS)
        return sent.id
    if posted_text(message) != text:
        await message.edit(view=rules_view(text), allowed_mentions=_NO_MENTIONS)
    return message.id
