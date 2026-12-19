"""`Client.delete_channel` — delete a channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_channel(self: Client, chat_id: int | str) -> bool:
    """Delete a channel the account owns."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().delete_channel, resolved)
    return True
