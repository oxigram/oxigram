"""`Client.get_chat_history` — a chat's messages, newest first."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def _get_chunk(
    client: Client,
    chat_id: int | str,
    limit: int = 100,
    offset: int = 0,
    from_message_id: int = 0,
    from_date: datetime | None = None,
) -> list[Message]:
    """One ``messages.getHistory`` window, newest first (Pyrogram's `get_chunk`)."""
    resolved = await client._resolve_chat_id(chat_id)
    payload = await client._call(
        client._require_client().get_chat_history,
        resolved,
        limit,
        offset,
        from_message_id,
        int(from_date.timestamp()) if from_date is not None else 0,
    )
    return [await Message._parse(client, m, replies=0) for m in json.loads(payload)]


async def get_chat_history(
    self: Client,
    chat_id: int | str,
    limit: int = 0,
    offset: int = 0,
    offset_id: int = 0,
    offset_date: datetime | None = None,
) -> AsyncIterator[Message]:
    """Iterate over a chat's messages, newest first.

    Pyrogram's contract: a generator paging ``messages.getHistory`` 100 at
    a time, each window positioned after the previous one's last message.
    ``offset`` is the wire's ``add_offset`` (negative values become useful
    once ``offset_id``/``offset_date`` pick a starting point), and a
    ``datetime`` ``offset_date`` starts below that date.
    """
    current = 0
    total = limit or (1 << 31) - 1
    limit = min(100, total)

    while True:
        messages = await _get_chunk(
            client=self,
            chat_id=chat_id,
            limit=limit,
            offset=offset,
            from_message_id=offset_id,
            from_date=offset_date,
        )
        if not messages:
            return

        last_id = messages[-1].id
        if last_id is None:
            # a page with no usable position to continue from
            return
        offset_id = last_id

        for message in messages:
            yield message
            current += 1
            if current >= total:
                return
