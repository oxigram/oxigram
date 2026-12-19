"""`Client.search_messages` — search a chat's messages."""

from __future__ import annotations

import json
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
    return json.loads(payload)


async def search_messages(
    self: Client,
    chat_id: int | str,
    query: str = "",
    offset: int = 0,
    filter: MessagesFilter = MessagesFilter.EMPTY,
    limit: int = 0,
    from_user: int | str | None = None,
) -> AsyncIterator[Message]:
    """Iterate over the messages of a chat matching ``query`` (and
    ``filter``, and the sender ``from_user``), newest first, skipping the
    first ``offset``. ``limit`` 0 means all of them."""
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
