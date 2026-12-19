"""`Client.delete_messages` — delete one or more messages."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_messages(
    self: Client,
    chat_id: int | str,
    message_ids: int | Iterable[int],
    revoke: bool = True,
) -> int:
    """Delete one message or an iterable of messages; returns how many were
    deleted. ``revoke=False`` deletes them only for yourself, which works in
    private chats and basic groups only."""
    ids = [message_ids] if isinstance(message_ids, int) else list(message_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().delete_messages, resolved, ids, revoke)
