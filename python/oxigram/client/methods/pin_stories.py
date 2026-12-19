"""`Client.pin_stories` — keep stories on the profile."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def pin_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[int]:
    """Keep stories on the profile after they expire; returns the ids that changed."""
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return list(await self._call(self._require_client().toggle_stories_pinned, resolved, ids, True))
