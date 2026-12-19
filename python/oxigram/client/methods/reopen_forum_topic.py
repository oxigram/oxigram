"""`Client.reopen_forum_topic` — reopen a closed forum topic."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def reopen_forum_topic(self: Client, chat_id: int | str, message_thread_id: int) -> bool:
    """Reopen a closed forum topic.
    The General topic is ``message_thread_id`` 1."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().edit_forum_topic, resolved, message_thread_id, closed=False
    )
    return True
