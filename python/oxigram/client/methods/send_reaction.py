"""`Client.send_reaction` — send (or retract) reactions on a message."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


def reactions_json(emoji: int | str | list[int | str] | None) -> str | None:
    """Reactions (emoji, custom emoji ids, or a list of them) as the core's
    JSON; nothing retracts them."""
    listed = emoji if isinstance(emoji, list) else [emoji]
    reactions = [
        {"custom_emoji_id": reaction} if isinstance(reaction, int) else {"emoji": reaction}
        for reaction in listed
        if reaction is not None and reaction != ""
    ]
    return json.dumps(reactions) if reactions else None


async def send_reaction(
    self: Client,
    chat_id: int | str,
    message_id: int,
    emoji: int | str | list[int | str] | None = "",
    big: bool = False,
    *,
    add_to_recent: bool = False,
) -> bool:
    """Send a reaction to a message.

    Returns ``True`` on success.

    ``emoji`` is an emoji, a custom emoji id (``int``), or a list of them
    (Premium accounts and channels set several at once); ``""`` (the
    default) retracts the account's reactions. ``big=True`` shows a bigger
    and longer animation, and ``add_to_recent`` puts the reaction among the
    account's recently used ones.
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(
            self._require_client().send_reaction,
            resolved,
            message_id,
            reactions_json(emoji),
            big,
            add_to_recent,
        )
    )
