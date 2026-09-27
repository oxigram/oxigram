"""`Client.delete_messages` — delete one or more messages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def delete_messages(
    self: Client,
    chat_id: int | str,
    message_ids: Any,
    revoke: bool = True,
) -> bool:
    """Delete one or more messages. Returns True on success."""
    if not isinstance(message_ids, list):
        message_ids = [message_ids]
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().delete_messages,
        resolved,
        [int(m) for m in message_ids],
    )
    return True
