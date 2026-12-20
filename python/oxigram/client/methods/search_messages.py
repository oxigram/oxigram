"""`Client.search_messages` — search a chat's messages."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from ...enums import MessagesFilter
from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def _search_page(
    client: Client,
    chat_id: int | str,
    query: str,
    filter: MessagesFilter,
    offset: int,
    limit: int,
    from_user: int | str | None,
) -> dict[str, Any]:
    """One ``messages.search`` page: ``{"count", "messages"}``."""
    resolved = await client._resolve_chat_id(chat_id)
    sender = await client._resolve_chat_id(from_user) if from_user else None
    payload = await client._call(
        client._require_client().search_messages,
        resolved,
        query,
        MessagesFilter(filter).value,
        offset,
        limit,
        sender,
    )
    return payload


async def search_messages(
    self: Client,
    chat_id: int | str,
    query: str = "",
    offset: int = 0,
    filter: MessagesFilter = MessagesFilter.EMPTY,
    limit: int = 0,
    from_user: int | str | None = None,
) -> AsyncIterator[Message]:
    """Iterate over the messages of a chat that match a search, newest first.

    Results are fetched 100 at a time as you iterate.

    Args:
        chat_id: The chat to search: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        query: The text to search for. Empty, the default, matches every
            message, so ``filter`` and ``from_user`` alone pick the results.
        offset: How many of the matching messages to skip, newest first.
        filter: The kind of message to keep, such as
            :attr:`~oxigram.enums.MessagesFilter.PHOTO`;
            :attr:`~oxigram.enums.MessagesFilter.EMPTY`, the default, keeps every
            kind. See :class:`~oxigram.enums.MessagesFilter`.
        limit: How many messages to yield at most. ``0``, the default, yields
            all of them.
        from_user: Keep only the messages sent by this user: a numeric user id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            yourself.

    Yields:
        The matching messages, newest first.

    Example:
        ```python
        from oxigram import enums

        async for message in app.search_messages(chat_id, "hello", limit=20):
            print(message.text)

        # The photos in a chat
        async for message in app.search_messages(chat_id, filter=enums.MessagesFilter.PHOTO):
            print(message.photo.file_id)
        ```
    """
    current = 0
    total = abs(limit) or (1 << 31) - 1
    page_size = min(100, total)
    while True:
        page = await _search_page(self, chat_id, query, filter, offset, page_size, from_user)
        messages = page["messages"]
        if not messages:
            return
        offset += len(messages)
        for data in messages:
            yield await Message._parse(self, data, replies=0)
            current += 1
            if current >= total:
                return
