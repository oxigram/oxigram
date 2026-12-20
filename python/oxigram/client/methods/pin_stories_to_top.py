"""`Client.pin_stories_to_top` — show some profile stories first."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def pin_stories_to_top(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> bool:
    """Show some profile stories first, in the order given.

    The stories pinned to the top have
    :attr:`~oxigram.types.Story.is_pinned_to_top` set. Each call replaces
    the previous selection.

    Args:
        chat_id: The chat that posted the stories: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to show first,
            in that order. An empty list unpins them all from the top.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.pin_stories_to_top("me", [story_id, other_story_id])

        # Unpin them all from the top
        await app.pin_stories_to_top("me", [])
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().toggle_stories_pinned_to_top, resolved, ids)
    )
