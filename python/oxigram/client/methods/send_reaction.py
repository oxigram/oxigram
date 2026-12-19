"""`Client.send_reaction` — send (or retract) reactions on a message."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


def native_reactions(emoji: int | str | list[int | str] | None) -> list[dict[str, Any]] | None:
    """Reactions (emoji, custom emoji ids, or a list of them) as the core
    takes them; nothing retracts them."""
    listed = emoji if isinstance(emoji, list) else [emoji]
    reactions = [
        {"custom_emoji_id": reaction} if isinstance(reaction, int) else {"emoji": reaction}
        for reaction in listed
        if reaction is not None and reaction != ""
    ]
    return reactions or None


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
            native_reactions(emoji),
            big,
            add_to_recent,
        )
    )
