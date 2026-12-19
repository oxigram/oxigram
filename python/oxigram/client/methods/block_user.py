"""`Client.block_user` — block a user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def block_user(self: Client, user_id: int | str) -> bool:
    """Block a user."""
    resolved = await self._resolve_chat_id(user_id)
    return bool(await self._call(self._require_client().block_user, resolved, True))
