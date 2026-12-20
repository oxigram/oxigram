"""`Client.get_chat_admin_invite_links_count` — how many invite links an admin made."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .get_chat_admin_invite_links import _links_page

if TYPE_CHECKING:
    from .. import Client


async def get_chat_admin_invite_links_count(
    self: Client, chat_id: int | str, admin_id: int | str, revoked: bool = False
) -> int:
    """Count the invite links an administrator made in a chat.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        admin_id: The administrator who made the links: a numeric user id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            yourself.
        revoked: Count the administrator's revoked links instead of the
            active ones.

    Returns:
        How many links the administrator made, active or revoked depending on
        ``revoked``.

    Example:
        ```python
        active = await app.get_chat_admin_invite_links_count(chat_id, "me")
        revoked = await app.get_chat_admin_invite_links_count(chat_id, "me", revoked=True)
        ```
    """
    page = await _links_page(self, chat_id, admin_id, revoked, 1)
    return page["count"]
