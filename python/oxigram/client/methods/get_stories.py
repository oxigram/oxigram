"""`Client.get_stories` — stories of a chat, by id."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> Story | list[Story]:
    """One story for a single id, else a list. A story that no longer
    exists comes back with ``is_deleted`` set."""
    single = isinstance(story_ids, int)
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_stories_by_id, resolved, ids)
    stories = stories_from(self, payload)
    return stories[0] if single and stories else stories
