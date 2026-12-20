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
    """Count the messages of a chat that match a search.

    The count is what :meth:`Client.search_messages` would find with the same
    arguments.

    Args:
        chat_id: The chat to search: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        query: The text to search for. Empty, the default, matches every
            message, so ``filter`` and ``from_user`` alone pick the results.
        filter: The kind of message to count, such as
            :attr:`~oxigram.enums.MessagesFilter.PHOTO`;
            :attr:`~oxigram.enums.MessagesFilter.EMPTY`, the default, counts every
            kind. See :class:`~oxigram.enums.MessagesFilter`.
        from_user: Count only the messages sent by this user: a numeric user id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            yourself.

    Returns:
        How many messages match.

    Example:
        ```python
        from oxigram import enums

        photos = await app.search_messages_count(chat_id, filter=enums.MessagesFilter.PHOTO)
        ```
    """
    page = await _search_page(self, chat_id, query, filter, 0, 1, from_user)
    return page["count"]
