"""`Client.search_stories` — public stories with a hashtag or cashtag."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import Story

if TYPE_CHECKING:
    from .. import Client


async def search_stories(
    self: Client, hashtag: str, chat_id: int | str | None = None, limit: int = 0
) -> AsyncIterator[Story]:
    """Iterate over public stories whose caption has ``hashtag`` (``#tag``,
    or a ``$CASHTAG``), across Telegram or in one chat's stories.
    ``limit`` 0 means all of them."""
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset = ""
    while True:
        payload = await self._call(
            self._require_client().search_stories_page,
            hashtag,
            resolved,
            offset,
            min(100, total - current),
        )
        page = json.loads(payload)
        for data in page["stories"]:
            yield Story._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset") or ""
        if not page["stories"] or not offset:
            return
