"""`Client.delete_story_album` — delete a story album."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_story_album(self: Client, chat_id: int | str, album_id: int) -> bool:
    """Delete a story album.

    Its stories stay on the profile.

    Args:
        chat_id: The chat the album belongs to: ``"me"`` / ``"self"`` for your
            own, or a channel you manage, by numeric chat id or username (with
            or without ``@``).
        album_id: The id of the album to delete.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_story_album("me", album_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().delete_story_album, resolved, album_id))
