"""`Client.get_story_reactions` — who reacted to a story."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import StoryInteraction
from ._stories import native_reaction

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
    """Iterate over who reacted to a channel's story, and who forwarded or reposted it.

    Entries are fetched 100 at a time as you iterate.

    Args:
        chat_id: The channel that posted the story: a numeric chat id or a
            username (with or without ``@``).
        story_id: The id of the story.
        reaction: Keep only this reaction: an emoji (``str``) or the id of
            a custom emoji (``int``). All reactions if omitted.
        limit: How many entries to yield at most. ``0``, the default, yields
            all of them.
        forwards_first: List forwards and reposts first.

    Yields:
        One :class:`~oxigram.types.StoryInteraction` per reaction, forward
        or repost.

    Example:
        ```python
        async for entry in app.get_story_reactions(-1001234567890, story_id):
            print(entry.type, entry.reaction)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset: str | None = None
    while True:
        page = await self._call(
            self._require_client().get_story_reactions_page,
            resolved,
            story_id,
            native_reaction(reaction),
            forwards_first,
            offset,
            min(100, total - current),
        )
        for data in page["interactions"]:
            yield StoryInteraction._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset")
        if not page["interactions"] or not offset:
            return
