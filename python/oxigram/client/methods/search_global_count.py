"""`Client.search_global_count` — how many messages a global search finds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import MessagesFilter
from .search_global import _search_global_page

if TYPE_CHECKING:
    from .. import Client


async def search_global_count(
    self: Client, query: str = "", filter: MessagesFilter = MessagesFilter.EMPTY
) -> int:
    """How many messages :meth:`search_global` would find."""
    page = await _search_global_page(self, query, filter, 1)
    return page["count"]
