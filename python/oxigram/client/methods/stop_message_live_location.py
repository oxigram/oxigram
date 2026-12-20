"""`Client.stop_message_live_location` — stop updating a live location."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def stop_message_live_location(
    self: Client,
    chat_id: int | str,
    message_id: int,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    business_connection_id: str | None = None,
) -> Message:
    """Stop a live location before its period ends.

    The location stays where it was last moved to, and can't be moved again.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the live location's message.
        reply_markup: A new inline keyboard. Left out, the keyboard is removed.
        business_connection_id: The id of the business connection to edit the message
            through, when it is a business account's message; bots only. A business
            message's :attr:`~oxigram.types.Message.business_connection_id` names
            it.

    Returns:
        The edited message.

    Example:
        ```python
        await app.stop_message_live_location(chat_id, sent.id)
        ```
    """
    return await self._send(
        self._require_client().stop_message_live_location,
        chat_id,
        message_id,
        await self._reply_markup(reply_markup),
        business_connection_id,
    )
