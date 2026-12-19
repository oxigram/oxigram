"""`Client.get_story_reactions` — who reacted to a story."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import StoryInteraction
from ._stories import reaction_json

if TYPE_CHECKING:
    from .. import Client


async def get_story_reactions(
    self: Client,
    chat_id: int | str,
    story_id: int,
    reaction: str | int | None = None,
    limit: int = 0,
    forwards_first: bool = False,
) -> AsyncIterator[StoryInteraction]:
    """Iterate over who reacted to a channel's story (and who forwarded or
    reposted it). ``reaction`` (an emoji or a custom emoji id) keeps one
    reaction only; ``limit`` 0 means all of them."""
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset: str | None = None
    while True:
        payload = await self._call(
            self._require_client().get_story_reactions_page,
            resolved,
            story_id,
            reaction_json(reaction),
            forwards_first,
            offset,
            min(100, total - current),
        )
        page = json.loads(payload)
        for data in page["interactions"]:
            yield StoryInteraction._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset")
        if not page["interactions"] or not offset:
            return
