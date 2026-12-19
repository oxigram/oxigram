"""`Client.add_chat_members` — add users to a group or channel."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def add_chat_members(
    self: Client,
    chat_id: int | str,
    user_ids: int | str | Iterable[int | str],
    forward_limit: int = 100,
) -> bool:
    """Add one user or several to a group or channel. In a basic group the
    new members see up to ``forward_limit`` earlier messages."""
    if isinstance(user_ids, (int, str)):
        user_ids = [user_ids]
    resolved = await self._resolve_chat_id(chat_id)
    users = [await self._resolve_chat_id(user_id) for user_id in user_ids]
    await self._call(self._require_client().add_chat_members, resolved, users, forward_limit)
    return True
