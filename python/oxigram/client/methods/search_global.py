"""`Client.search_global` — search the messages of every chat."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from ...enums import MessagesFilter
from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def _search_global_page(
    client: Client,
    query: str,
    filter: MessagesFilter,
    limit: int,
    after: Message | None = None,
) -> dict[str, Any]:
    """One ``messages.searchGlobal`` page (``{"count", "messages"}``),
    starting after the message ``after``."""
    payload = await client._call(
        client._require_client().search_global,
        query,
        MessagesFilter(filter).value,
        (datetime_to_timestamp(after.date) or 0) if after else 0,
        after.chat.id if after and after.chat else None,
        (after.id or 0) if after else 0,
        limit,
    )
    return payload


async def search_global(
    self: Client,
    query: str = "",
    filter: MessagesFilter = MessagesFilter.EMPTY,
    limit: int = 0,
) -> AsyncIterator[Message]:
    """Iterate over the messages of all your chats that match a search, newest first.

    User accounts only. Results are fetched 100 at a time as you iterate.

    Args:
        query: The text to search for. Empty, the default, matches every
            message, so ``filter`` alone picks the results.
        filter: The kind of message to keep, such as
            :attr:`~oxigram.enums.MessagesFilter.PHOTO`;
            :attr:`~oxigram.enums.MessagesFilter.EMPTY`, the default, keeps every
            kind. See :class:`~oxigram.enums.MessagesFilter`.
        limit: How many messages to yield at most. ``0``, the default, yields
            all of them.

    Yields:
        The matching messages, newest first.

    Example:
        ```python
        async for message in app.search_global("oxigram", limit=50):
            print(message.chat.id, message.text)
        ```
    """
    current = 0
    total = abs(limit) or 1 << 31
    page_size = min(100, total)
    last: Message | None = None
    while True:
        page = await _search_global_page(self, query, filter, page_size, last)
        messages = [await Message._parse(self, data, replies=0) for data in page["messages"]]
        if not messages:
            return
        last = messages[-1]
        for message in messages:
            yield message
            current += 1
            if current >= total:
                return
