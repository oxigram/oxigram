"""`Client.get_saved_history` — the Saved Messages from one chat."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def get_saved_history(
    self: Client,
    chat_id: int | str,
    limit: int = 0,
    offset_id: int = 0,
    offset_date: datetime | None = None,
) -> AsyncIterator[Message]:
    """Iterate over the messages in your Saved Messages that came from one chat, newest first.

    User accounts only. Messages are fetched 100 at a time as you iterate.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the messages were forwarded from: a numeric chat id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            the messages you saved yourself.
        limit: How many messages to yield at most. ``0``, the default, yields
            all of them.
        offset_id: Start below the message with this id (it is not included).
        offset_date: Start below the messages sent at this date.

    Yields:
        The saved messages, newest first.

    Example:
        ```python
        async for message in app.get_saved_history("durov", limit=10):
            print(message.id, message.text)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    current = 0
    total = abs(limit) or (1 << 31) - 1
    date = datetime_to_timestamp(offset_date) or 0
    while True:
        payload = await self._call(
            self._require_client().get_saved_history,
            resolved,
            min(100, total - current),
            offset_id,
            date,
        )
        messages = [await Message._parse(self, data, replies=0) for data in payload]
        if not messages:
            return
        for message in messages:
            yield message
            current += 1
            if current >= total:
                return
        last_id = messages[-1].id
        if last_id is None:
            return
        offset_id, date = last_id, 0
