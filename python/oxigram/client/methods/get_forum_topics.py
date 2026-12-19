"""`Client.get_forum_topics` — iterate over a forum's topics."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import ForumTopic
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def get_forum_topics(
    self: Client, chat_id: int | str, limit: int = 0, query: str | None = None
) -> AsyncIterator[ForumTopic]:
    """Iterate over a forum's topics, pinned ones first, then the most
    recently active. ``limit`` 0 means all of them; ``query`` keeps only
    the topics whose name matches it."""
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset_date = offset_id = offset_topic = 0
    seen: set[int] = set()
    while True:
        payload = await self._call(
            self._require_client().get_forum_topics,
            resolved,
            query,
            min(100, total - current),
            offset_date,
            offset_id,
            offset_topic,
        )
        topics = [ForumTopic._from_dict(self, data) for data in json.loads(payload)["topics"]]
        # pinned topics lead every page; a page of nothing new is the end
        fresh = [topic for topic in topics if topic.message_thread_id not in seen]
        if not fresh:
            return
        for topic in fresh:
            seen.add(topic.message_thread_id)
            yield topic
            current += 1
            if current >= total:
                return
        last = topics[-1]
        top = last.top_message
        offset_date = (datetime_to_timestamp(top.date) if top is not None else None) or 0
        offset_id = (top.id if top is not None else None) or 0
        offset_topic = last.message_thread_id
