"""`Client.mark_chat_unread` — mark a dialog as unread."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def mark_chat_unread(self: Client, chat_id: int | str) -> bool:
    """Mark a dialog as unread."""
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().mark_chat_unread, resolved))
