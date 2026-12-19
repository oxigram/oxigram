"""`Client.delete_stories` — delete stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[int]:
    """Delete stories; returns the ids that were deleted (one id gives a list too)."""
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return list(await self._call(self._require_client().delete_stories, resolved, ids))
