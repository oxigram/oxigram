"""`Client.decline_suggested_post` — decline a post suggested to a channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def decline_suggested_post(
    self: Client,
    chat_id: int | str,
    message_id: int,
    comment: str | None = None,
) -> bool:
    """Decline a post suggested to a channel.

    Suggested posts arrive in the channel's direct messages chat
    (:attr:`~oxigram.types.Message.suggested_post_info`). You need the right
    to post in the channel (bots: to manage its direct messages). New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel's direct messages chat: its numeric chat id or
            username (with or without ``@``).
        message_id: The id of the suggested post's message.
        comment: Why the post was declined, shown to its author; 0-128
            characters.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.decline_suggested_post(
            message.chat.id, message.id, comment="Off-topic for this channel"
        )
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().decline_suggested_post, resolved, message_id, comment)
    return True
