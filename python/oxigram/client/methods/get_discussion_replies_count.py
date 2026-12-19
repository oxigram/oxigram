"""`Client.get_discussion_replies_count` — how many replies a message has."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .get_discussion_replies import _replies_page

if TYPE_CHECKING:
    from .. import Client


async def get_discussion_replies_count(self: Client, chat_id: int | str, message_id: int) -> int:
    """How many replies (comments) a message has."""
    page = await _replies_page(self, chat_id, message_id, 0, 1)
    return page["count"]
