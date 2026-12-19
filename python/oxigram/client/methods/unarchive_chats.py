"""`Client.unarchive_chats` — move archived dialogs back to the main list."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unarchive_chats(self: Client, chat_ids: int | str | Iterable[int | str]) -> bool:
    """Move archived dialogs back to the main list. ``chat_ids`` is one chat or several."""
    if isinstance(chat_ids, (int, str)):
        chat_ids = [chat_ids]
    resolved = [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
    await self._call(self._require_client().set_chats_folder, resolved, 0)
    return True
