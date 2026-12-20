"""`Client.pin_stories` — keep stories on the profile."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def pin_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[int]:
    """Keep stories on the profile after they expire.

    Pinned stories stay visible on the profile, where
    :meth:`Client.get_pinned_stories` lists them. Undo with
    :meth:`Client.unpin_stories`.

    Args:
        chat_id: The chat that posted the stories: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to pin.

    Returns:
        The ids of the stories that changed.

    Example:
        ```python
        await app.pin_stories("me", [story_id])
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return list(await self._call(self._require_client().toggle_stories_pinned, resolved, ids, True))
