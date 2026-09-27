"""`Client.unban_chat_member` — unban a member of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unban_chat_member(self: Client, chat_id: int | str, user_id: int | str) -> bool:
    """Unban a member of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    await self._call(self._require_client().unban_chat_member, resolved, resolved_user)
    return True
