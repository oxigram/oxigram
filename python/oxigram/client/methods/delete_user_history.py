"""`Client.delete_user_history` — delete every message a user sent in a supergroup."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_user_history(self: Client, chat_id: int | str, user_id: int | str) -> bool:
    """Delete every message ``user_id`` sent in a supergroup. True when
    anything was deleted."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    return bool(
        await self._call(self._require_client().delete_user_history, resolved, resolved_user)
    )
