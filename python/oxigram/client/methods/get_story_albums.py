"""`Client.get_story_albums` — a chat's story albums."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StoryAlbum

if TYPE_CHECKING:
    from .. import Client


async def get_story_albums(self: Client, chat_id: int | str) -> list[StoryAlbum]:
    """Get a chat's story albums.

    Args:
        chat_id: The user or channel whose albums to get: a numeric chat id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for your
            own.

    Returns:
        The albums, in their order.

    Example:
        ```python
        for album in await app.get_story_albums("username"):
            print(album.album_id, album.title)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_story_albums, resolved)
    return [StoryAlbum._parse(data) for data in payload]
