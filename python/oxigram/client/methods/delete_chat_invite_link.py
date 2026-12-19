"""`Client.delete_chat_invite_link` — delete a revoked invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_chat_invite_link(self: Client, chat_id: int | str, invite_link: str) -> bool:
    """Delete a revoked invite link of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().delete_chat_invite_link, resolved, invite_link)
    )
