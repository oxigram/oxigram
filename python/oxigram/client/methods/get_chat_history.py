"""`Client.get_chat_history` — a chat's messages, newest first."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...utils import datetime_to_timestamp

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
        datetime_to_timestamp(from_date) or 0,
    )
    return [await Message._parse(client, m, replies=0) for m in payload]


async def get_chat_history(
    self: Client,
    chat_id: int | str,
    limit: int = 0,
    offset: int = 0,
    offset_id: int = 0,
    offset_date: datetime | None = None,
) -> AsyncIterator[Message]:
    """Iterate over a chat's messages, newest first.

    Messages are fetched 100 at a time as you iterate, each page starting
    where the previous one ended.

    Args:
        chat_id: The chat to read: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        limit: How many messages to yield at most. ``0``, the default, yields
            the whole history.
        offset: How many messages to skip from the starting point. A negative
            value starts that many messages newer than it, which is useful
            with ``offset_id`` or ``offset_date``.
        offset_id: Start below the message with this id (it is not included).
        offset_date: Start below the messages sent at this date.

    Yields:
        The chat's messages, newest first.

    Example:
        ```python
        async for message in app.get_chat_history("me", limit=10):
            print(message.id, message.text)
        ```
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
