"""`Client.delete_chat_admin_invite_links` — delete the revoked invite links of an admin."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_chat_admin_invite_links(
    self: Client, chat_id: int | str, admin_id: int | str
) -> bool:
    """Delete every revoked invite link ``admin_id`` made in a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    admin = await self._resolve_chat_id(admin_id)
    return bool(
        await self._call(self._require_client().delete_chat_admin_invite_links, resolved, admin)
    )
