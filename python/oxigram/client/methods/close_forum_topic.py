"""`Client.close_forum_topic` — close a forum topic."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def close_forum_topic(self: Client, chat_id: int | str, message_thread_id: int) -> bool:
    """Close a forum topic: only admins and the topic's creator can post in it.
    The General topic is ``message_thread_id`` 1."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().edit_forum_topic, resolved, message_thread_id, closed=True
    )
    return True
