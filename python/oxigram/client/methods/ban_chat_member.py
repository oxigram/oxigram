"""`Client.ban_chat_member` — ban (and kick) a member of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def ban_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    until_date: int | None = None,
) -> bool:
    """Ban (and kick) a member of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    await self._call(
        self._require_client().ban_chat_member,
        resolved,
        resolved_user,
        int(until_date) if until_date else None,
    )
    return True
