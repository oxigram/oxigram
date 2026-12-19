"""`Client.get_story_viewers` — who saw one of the account's stories."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import StoryInteraction

if TYPE_CHECKING:
    from .. import Client


async def get_story_viewers(
    self: Client,
    chat_id: int | str,
    story_id: int,
    limit: int = 0,
    query: str | None = None,
    only_contacts: bool = False,
    reactions_first: bool = False,
    forwards_first: bool = False,
) -> AsyncIterator[StoryInteraction]:
    """Iterate over who saw a story the account (or a channel it
    administers) posted, and who forwarded or reposted it, newest first.

    ``limit`` 0 means all of them; ``query`` keeps the viewers whose name
    matches it; ``only_contacts`` keeps contacts; ``reactions_first`` and
    ``forwards_first`` sort those entries first.
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset = ""
    while True:
        payload = await self._call(
            self._require_client().get_story_views_page,
            resolved,
            story_id,
            query,
            only_contacts,
            reactions_first,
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
        offset = page.get("next_offset") or ""
        if not page["interactions"] or not offset:
            return
