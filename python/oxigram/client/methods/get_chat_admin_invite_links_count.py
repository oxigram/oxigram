"""`Client.get_chat_admin_invite_links_count` — how many invite links an admin made."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .get_chat_admin_invite_links import _links_page

if TYPE_CHECKING:
    from .. import Client


async def get_chat_admin_invite_links_count(
    self: Client, chat_id: int | str, admin_id: int | str, revoked: bool = False
) -> int:
    """How many invite links (or, with ``revoked``, revoked ones)
    ``admin_id`` made in a chat."""
    page = await _links_page(self, chat_id, admin_id, revoked, 1)
    return page["count"]
