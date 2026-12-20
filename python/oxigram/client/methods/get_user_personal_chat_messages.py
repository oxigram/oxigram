"""`Client.get_user_personal_chat_messages` — the last posts of a user's personal channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def get_user_personal_chat_messages(
    self: Client,
    user_id: int | str,
    limit: int = 20,
) -> list[Message]:
    """Get the last messages of a user's personal chat: the channel they
    show on their profile (:attr:`~oxigram.types.Chat.personal_chat`).

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user whose personal chat to read: a numeric user id or a
            username (with or without ``@``).
        limit: How many messages to return, 1 to 20.

    Returns:
        The messages, newest first; an empty list when the user has no
        personal chat.

    Example:
        ```python
        for message in await app.get_user_personal_chat_messages("durov", 5):
            print(message.text)
        ```
    """
    payload = await self._call(
        self._require_client().get_personal_channel_history,
        await self._resolve_chat_id(user_id),
        limit,
    )
    return [await Message._parse(self, message, replies=0) for message in payload]
