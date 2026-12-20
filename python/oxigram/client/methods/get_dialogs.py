"""`Client.get_dialogs` — the account's dialogs, newest first."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import Dialog
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


def _next_position(dialog: Dialog) -> tuple[int, int, int] | None:
    """The ``(offset_date, offset_id, offset_peer_id)`` the page after this
    dialog starts from — Pyrogram's continuation (the dialog's top
    message position and its chat) — or ``None`` when the dialog has no
    top message to continue from (the wire's ``messageEmpty``)."""
    top = dialog.top_message
    if (
        top is None
        or top.id is None
        or top.date is None
        or dialog.chat is None
        or dialog.chat.id is None
    ):
        return None
    return datetime_to_timestamp(top.date), top.id, dialog.chat.id


async def get_dialogs(self: Client, limit: int = 0) -> AsyncIterator[Dialog]:
    """Iterate over your dialogs, newest first.

    Dialogs are fetched 100 at a time as you iterate, each page starting after
    the last dialog of the previous one. User accounts only: bots have no
    dialog list.

    Args:
        limit: How many dialogs to yield at most. ``0``, the default, yields
            all of them.

    Yields:
        Your dialogs, the most recently active first.

    Example:
        ```python
        async for dialog in app.get_dialogs(limit=20):
            print(dialog.chat.id, dialog.unread_messages_count)
        ```
    """
    current = 0
    total = limit or (1 << 31) - 1
    limit = min(100, total)

    offset_date = 0
    offset_id = 0
    offset_peer_id: int | None = None

    while True:
        payload = await self._call(
            self._require_client().get_dialogs,
            offset_date,
            offset_id,
            offset_peer_id,
            limit,
        )
        dialogs = [await Dialog._parse(self, d) for d in payload]
        if not dialogs:
            return

        position = _next_position(dialogs[-1])

        for dialog in dialogs:
            yield dialog
            current += 1
            if current >= total:
                return

        if position is None:
            # a page with no usable position to continue from
            return
        offset_date, offset_id, offset_peer_id = position
