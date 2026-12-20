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
    """React to a message, or take your reactions back.

    The reactions given replace the ones you had on the message.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own
            Saved Messages.
        message_id: The id of the message to react to.
        emoji: The reaction: an emoji, a custom emoji id (an ``int``), or a
            list of them to set several at once (Premium accounts and
            channels can). ``""`` (the default), ``None`` or an empty list
            removes your reactions.
        big: Play a bigger, longer animation for the reaction.
        add_to_recent: Add the reaction to your recently used ones.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.send_reaction(chat_id, message.id, "👍")

        # Take it back
        await app.send_reaction(chat_id, message.id)
        ```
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
