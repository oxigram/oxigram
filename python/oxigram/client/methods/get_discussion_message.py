"""`Client.get_discussion_message` — where a channel post's comments live."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def get_discussion_message(self: Client, chat_id: int | str, message_id: int) -> Message:
    """Get the copy of a channel post in the channel's linked discussion group.

    Replying to that copy comments on the post.

    Args:
        chat_id: The channel the post is in: a numeric chat id or a username
            (with or without ``@``).
        message_id: The id of the channel post.

    Returns:
        The post's copy in the discussion group.

    Example:
        ```python
        discussion = await app.get_discussion_message(channel_id, post.id)
        await discussion.reply_text("First comment!")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_discussion_message, resolved, message_id)
    return await Message._parse(self, payload)
