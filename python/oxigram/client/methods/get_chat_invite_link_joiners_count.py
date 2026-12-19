"""`Client.get_chat_invite_link_joiners_count` — how many users joined by a link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .get_chat_invite_link_joiners import _joiners_page

if TYPE_CHECKING:
    from .. import Client


async def get_chat_invite_link_joiners_count(
    self: Client, chat_id: int | str, invite_link: str
) -> int:
    """How many users joined a chat by ``invite_link``."""
    resolved = await self._resolve_chat_id(chat_id)
    page = await _joiners_page(self, resolved, invite_link, False, None, 1)
    return page["count"]
