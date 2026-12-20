"""`Client.approve_suggested_post` — approve a post suggested to a channel."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def approve_suggested_post(
    self: Client,
    chat_id: int | str,
    message_id: int,
    send_date: datetime | None = None,
) -> bool:
    """Approve a post suggested to a channel, to be published there.

    Suggested posts arrive in the channel's direct messages chat
    (:attr:`~oxigram.types.Message.suggested_post_info`). Approving one
    publishes it at the time asked for, and a paid post's price is then
    charged to its author. You need the right to post in the channel (bots:
    to manage its direct messages). New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel's direct messages chat: its numeric chat id or
            username (with or without ``@``).
        message_id: The id of the suggested post's message.
        send_date: When to publish the post, at most 30 days from now. Left
            out, it is published at the time its author asked for, or at once
            if they asked for none.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.approve_suggested_post(message.chat.id, message.id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().approve_suggested_post,
        resolved,
        message_id,
        datetime_to_timestamp(send_date),
    )
    return True
