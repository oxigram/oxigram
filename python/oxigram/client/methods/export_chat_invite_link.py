"""`Client.export_chat_invite_link` — renew the primary invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def export_chat_invite_link(self: Client, chat_id: int | str) -> str:
    """Generate a new primary invite link for a chat, revoking the previous
    one, and return it."""
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().export_chat_invite_link, resolved)
