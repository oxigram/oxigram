"""`Client.get_discussion_replies` — the replies to a message."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def _replies_page(
    client: Client, chat_id: int | str, message_id: int, offset: int, limit: int
) -> dict[str, Any]:
    """One ``messages.getReplies`` page: ``{"count", "messages"}``."""
    resolved = await client._resolve_chat_id(chat_id)
    payload = await client._call(
        client._require_client().get_discussion_replies, resolved, message_id, offset, limit
    )
    return json.loads(payload)


async def get_discussion_replies(
    self: Client, chat_id: int | str, message_id: int, limit: int = 0
) -> AsyncIterator[Message]:
    """Iterate over the replies to a message, such as the comments on a
    channel post, newest first. ``limit`` 0 means all of them."""
    current = 0
    total = limit or (1 << 31) - 1
    page_size = min(100, total)
    while True:
        page = await _replies_page(self, chat_id, message_id, current, page_size)
        if not page["messages"]:
            return
        for data in page["messages"]:
            yield await Message._parse(self, data, replies=0)
            current += 1
            if current >= total:
                return
