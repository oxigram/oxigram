"""`Client.get_saved_dialogs` — the chats Saved Messages came from."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import SavedDialog
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def get_saved_dialogs(
    self: Client, limit: int = 0, *, exclude_pinned: bool = False
) -> AsyncIterator[SavedDialog]:
    """Iterate over the chats the messages in your Saved Messages came from, newest first.

    Telegram groups Saved Messages by the chat each message was forwarded
    from; messages you saved yourself count under your own chat. User
    accounts only. They are fetched 100 at a time as you iterate. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        limit: How many chats to yield at most. ``0``, the default, yields
            all of them.
        exclude_pinned: Leave out the chats pinned in Saved Messages.

    Yields:
        The chats, with the newest message saved from each.

    Example:
        ```python
        async for dialog in app.get_saved_dialogs():
            print(dialog.chat.id, dialog.top_message.id)
        ```
    """
    current = 0
    total = abs(limit) or (1 << 31) - 1
    offset_date = 0
    offset_id = 0
    offset_peer_id: int | None = None
    while True:
        payload = await self._call(
            self._require_client().get_saved_dialogs,
            offset_date,
            offset_id,
            offset_peer_id,
            min(100, total - current),
            exclude_pinned,
        )
        dialogs = [await SavedDialog._parse(self, data) for data in payload]
        if not dialogs:
            return
        for dialog in dialogs:
            yield dialog
            current += 1
            if current >= total:
                return
        last = dialogs[-1]
        top = last.top_message
        if top is None or top.id is None or last.chat is None or last.chat.id is None:
            return
        offset_date = datetime_to_timestamp(top.date) or 0
        offset_id = top.id
        offset_peer_id = last.chat.id
