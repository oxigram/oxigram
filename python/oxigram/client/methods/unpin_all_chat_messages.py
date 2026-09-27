"""`Client.unpin_all_chat_messages` — unpin every message of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unpin_all_chat_messages(self: Client, chat_id: int | str) -> bool:
    """Unpin every message of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().unpin_all_chat_messages, resolved)
    return True
