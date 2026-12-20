"""`Client.pin_chat_message` — pin a message in a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def pin_chat_message(
    self: Client,
    chat_id: int | str,
    message_id: int,
    disable_notification: bool = False,
    both_sides: bool = False,
    *,
    business_connection_id: str | None = None,
) -> Message | None:
    """Pin a message in a chat.

    In groups you need the right to pin messages.

    Args:
        chat_id: The chat to pin in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message to pin.
        disable_notification: Pin silently: members get no notification about
            the pin.
        both_sides: In a private chat, pin the message for the other person
            too. Without it the pin is only on your side.
        business_connection_id: The id of the business connection to pin the message
            through, in a business account's chat; bots only. A business message's
            :attr:`~oxigram.types.Message.business_connection_id` names it.

    Returns:
        The service message announcing the pin, or ``None`` when Telegram sends
        none.

    Example:
        ```python
        await app.pin_chat_message(chat_id, message.id)

        # In a private chat, for both sides and without a notification
        await app.pin_chat_message(
            chat_id, message.id, disable_notification=True, both_sides=True
        )
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().pin_chat_message,
        resolved,
        message_id,
        disable_notification,
        both_sides,
        business_connection_id,
    )
    return await Message._parse(self, payload) if payload else None
