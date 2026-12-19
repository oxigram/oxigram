"""`Client.search_messages_count` — how many messages a search finds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import MessagesFilter
from .search_messages import _search_page

if TYPE_CHECKING:
    from .. import Client


async def search_messages_count(
    self: Client,
    chat_id: int | str,
    query: str = "",
    filter: MessagesFilter = MessagesFilter.EMPTY,
    from_user: int | str | None = None,
) -> int:
    """How many messages of a chat :meth:`search_messages` would find."""
    page = await _search_page(self, chat_id, query, filter, 0, 1, from_user)
    return page["count"]
