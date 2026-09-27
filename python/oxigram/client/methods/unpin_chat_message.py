"""`Client.unpin_chat_message` — unpin one message of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unpin_chat_message(self: Client, chat_id: int | str, message_id: int) -> bool:
    """Unpin one message of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().unpin_chat_message, resolved, int(message_id))
    return True
