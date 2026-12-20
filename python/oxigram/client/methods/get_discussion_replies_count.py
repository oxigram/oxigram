"""`Client.get_discussion_replies_count` — how many replies a message has."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .get_discussion_replies import _replies_page

if TYPE_CHECKING:
    from .. import Client


async def get_discussion_replies_count(self: Client, chat_id: int | str, message_id: int) -> int:
    """Count the replies to a message, such as the comments on a channel post.

    Args:
        chat_id: The chat the message is in, such as the channel of a post: a
            numeric chat id, a username (with or without ``@``), or ``"me"`` /
            ``"self"`` for your own Saved Messages.
        message_id: The id of the message whose replies to count.

    Returns:
        How many replies the message has.

    Example:
        ```python
        count = await app.get_discussion_replies_count(channel_id, post.id)
        ```
    """
    page = await _replies_page(self, chat_id, message_id, 0, 1)
    return page["count"]
