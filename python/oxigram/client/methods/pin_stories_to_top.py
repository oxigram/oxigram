"""`Client.pin_stories_to_top` — show some profile stories first."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def pin_stories_to_top(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> bool:
    """Show these stories first on the chat's profile, in this order; an
    empty list unpins them all (``Story.is_pinned_to_top``)."""
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().toggle_stories_pinned_to_top, resolved, ids)
    )
