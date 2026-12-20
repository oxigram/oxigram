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
    """Count the messages of all your chats that match a search.

    User accounts only. The count is what :meth:`Client.search_global` would
    find with the same arguments.

    Args:
        query: The text to search for. Empty, the default, matches every
            message, so ``filter`` alone picks the results.
        filter: The kind of message to count, such as
            :attr:`~oxigram.enums.MessagesFilter.PHOTO`;
            :attr:`~oxigram.enums.MessagesFilter.EMPTY`, the default, counts every
            kind. See :class:`~oxigram.enums.MessagesFilter`.

    Returns:
        How many messages match.

    Example:
        ```python
        from oxigram import enums

        count = await app.search_global_count(filter=enums.MessagesFilter.VIDEO)
        ```
    """
    page = await _search_global_page(self, query, filter, 1)
    return page["count"]
