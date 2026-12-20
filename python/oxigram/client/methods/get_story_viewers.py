"""`Client.get_story_viewers` — who saw one of the account's stories."""

from __future__ import annotations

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
    """Iterate over who saw one of your stories, and who forwarded or reposted it.

    Works for your own stories and those of channels you manage. Entries are
    fetched 100 at a time as you iterate.

    Args:
        chat_id: The chat that posted the story: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_id: The id of the story.
        limit: How many entries to yield at most. ``0``, the default, yields
            all of them.
        query: Keep only the viewers whose name matches this text.
        only_contacts: Keep only viewers in your contacts.
        reactions_first: List the viewers who reacted first.
        forwards_first: List forwards and reposts first.

    Yields:
        One :class:`~oxigram.types.StoryInteraction` per view, forward or
        repost, newest first unless sorted otherwise.

    Example:
        ```python
        async for viewer in app.get_story_viewers("me", story_id):
            if viewer.user:
                print(viewer.type, viewer.user.first_name, viewer.date)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset = ""
    while True:
        page = await self._call(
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
        for data in page["interactions"]:
            yield StoryInteraction._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset") or ""
        if not page["interactions"] or not offset:
            return
