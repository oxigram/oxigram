"""`Client.delete_chat_admin_invite_links` — delete the revoked invite links of an admin."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_chat_admin_invite_links(
    self: Client, chat_id: int | str, admin_id: int | str
) -> bool:
    """Delete every revoked invite link an administrator made in a chat.

    Links that are still active are left alone.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        admin_id: The administrator who made the links: a numeric user id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            yourself.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_chat_admin_invite_links(chat_id, "me")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    admin = await self._resolve_chat_id(admin_id)
    return bool(
        await self._call(self._require_client().delete_chat_admin_invite_links, resolved, admin)
    )
