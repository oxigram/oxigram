"""`Client.approve_chat_join_request` — approve a request to join a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def approve_chat_join_request(self: Client, chat_id: int | str, user_id: int | str) -> bool:
    """Approve ``user_id``'s request to join a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    user = await self._resolve_chat_id(user_id)
    await self._call(self._require_client().hide_chat_join_request, resolved, user, True)
    return True
