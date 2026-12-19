"""`Client.get_chat_event_log` — a supergroup's or channel's admin log."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterable
from typing import TYPE_CHECKING

from ...types import ChatEvent

if TYPE_CHECKING:
    from ...types import ChatEventFilter
    from .. import Client


async def get_chat_event_log(
    self: Client,
    chat_id: int | str,
    query: str = "",
    offset_id: int = 0,
    limit: int = 0,
    filters: ChatEventFilter | None = None,
    user_ids: Iterable[int | str] | None = None,
) -> AsyncIterator[ChatEvent]:
    """Iterate over the admin log of a supergroup or channel, newest
    first, from below event ``offset_id``: events matching ``query``, of
    the kinds ``filters`` picks, by the admins in ``user_ids``. ``limit`` 0
    means all of them (the log keeps the last 48 hours)."""
    resolved = await self._resolve_chat_id(chat_id)
    admins = [await self._resolve_chat_id(user) for user in user_ids] if user_ids else None
    filter_json = json.dumps(filters._to_dict()) if filters else None
    current = 0
    total = abs(limit) or 1 << 31
    page_size = min(100, total)
    while True:
        payload = await self._call(
            self._require_client().get_chat_event_log,
            resolved,
            query,
            offset_id,
            page_size,
            filter_json,
            admins,
        )
        events = json.loads(payload)
        if not events:
            return
        offset_id = events[-1]["id"]
        for data in events:
            yield await ChatEvent._parse(self, data)
            current += 1
            if current >= total:
                return
