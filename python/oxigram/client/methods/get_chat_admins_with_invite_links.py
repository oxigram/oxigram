"""`Client.get_chat_admins_with_invite_links` — the admins who made invite links."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatAdminWithInviteLinks

if TYPE_CHECKING:
    from .. import Client


async def get_chat_admins_with_invite_links(
    self: Client, chat_id: int | str
) -> list[ChatAdminWithInviteLinks]:
    """Get the administrators of a chat who made invite links.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).

    Returns:
        One entry per administrator, each with how many active and revoked
        links they made.

    Example:
        ```python
        for entry in await app.get_chat_admins_with_invite_links(chat_id):
            print(entry.admin.first_name, entry.chat_invite_links_count)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_chat_admins_with_invite_links, resolved)
    return [ChatAdminWithInviteLinks(**data) for data in payload]
