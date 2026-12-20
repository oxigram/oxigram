"""`Client.reorder_story_albums` — set the order of story albums."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def reorder_story_albums(self: Client, chat_id: int | str, album_ids: Iterable[int]) -> bool:
    """Set the order of a chat's story albums.

    Args:
        chat_id: The chat the albums belong to: ``"me"`` / ``"self"`` for your
            own, or a channel you manage, by numeric chat id or username (with
            or without ``@``).
        album_ids: The album ids, in the order to show them.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.reorder_story_albums("me", [album_id, other_album_id])
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().reorder_story_albums, resolved, list(album_ids))
    )
