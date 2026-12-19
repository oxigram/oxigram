"""`Client.get_stories_views` — the current view counts of stories."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types.story import StoryViews, _views

if TYPE_CHECKING:
    from .. import Client


async def get_stories_views(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[StoryViews]:
    """The current views, forwards and reactions of a chat's stories, in
    the order asked."""
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_stories_views, resolved, ids)
    return [views for data in json.loads(payload) if (views := _views(self, data)) is not None]
