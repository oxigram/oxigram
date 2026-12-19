"""`Client.get_forum_topics_by_id` — some of a forum's topics, by id."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import ForumTopic

if TYPE_CHECKING:
    from .. import Client


async def get_forum_topics_by_id(
    self: Client, chat_id: int | str, message_thread_ids: int | Iterable[int]
) -> ForumTopic | list[ForumTopic]:
    """One topic for a single id, else a list in the order asked. A topic
    that no longer exists comes back with ``is_deleted`` set."""
    single = isinstance(message_thread_ids, int)
    ids = [message_thread_ids] if isinstance(message_thread_ids, int) else list(message_thread_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_forum_topics_by_id, resolved, ids)
    topics = [ForumTopic._from_dict(self, data) for data in json.loads(payload)["topics"]]
    return topics[0] if single and topics else topics
