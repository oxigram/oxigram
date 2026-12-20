"""`Client.unpin_stories` — stop keeping stories on the profile."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unpin_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[int]:
    """Stop keeping stories on the profile.

    They disappear from the profile, but stay in the archive (see
    :meth:`Client.get_stories_archive`).

    Args:
        chat_id: The chat that posted the stories: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to unpin.

    Returns:
        The ids of the stories that changed.

    Example:
        ```python
        await app.unpin_stories("me", story_id)
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return list(
        await self._call(self._require_client().toggle_stories_pinned, resolved, ids, False)
    )
