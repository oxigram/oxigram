"""`Client.get_forum_topics_by_id` — some of a forum's topics, by id."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import ForumTopic

if TYPE_CHECKING:
    from .. import Client


async def get_forum_topics_by_id(
    self: Client, chat_id: int | str, message_thread_ids: int | Iterable[int]
) -> ForumTopic | list[ForumTopic]:
    """Get some of a forum's topics by their ids.

    New in oxigram: Pyrogram 2.0.106 has no forum topic methods.

    Args:
        chat_id: The forum: a numeric chat id or a username (with or without
            ``@``).
        message_thread_ids: The id of a topic, or an iterable of ids, to get
            (each the id of the topic's first message).

    Returns:
        The topic, for a single id; otherwise a list of topics in the order
        asked. A topic that no longer exists comes back with only its id and
        ``is_deleted`` set.

    Example:
        ```python
        topic = await app.get_forum_topics_by_id(chat_id, message_thread_id)
        topics = await app.get_forum_topics_by_id(chat_id, [1, 42, 57])
        ```
    """
    single = isinstance(message_thread_ids, int)
    ids = [message_thread_ids] if isinstance(message_thread_ids, int) else list(message_thread_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_forum_topics_by_id, resolved, ids)
    topics = [ForumTopic._from_dict(self, data) for data in payload["topics"]]
    return topics[0] if single and topics else topics
