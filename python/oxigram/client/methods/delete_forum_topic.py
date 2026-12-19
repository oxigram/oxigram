"""`Client.delete_forum_topic` — delete a forum topic and its messages."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_forum_topic(self: Client, chat_id: int | str, message_thread_id: int) -> bool:
    """Delete a forum topic with every message in it. The General topic
    cannot be deleted."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().delete_forum_topic, resolved, message_thread_id)
    return True
