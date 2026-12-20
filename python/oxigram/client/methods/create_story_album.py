"""`Client.create_story_album` — make an album of profile stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import StoryAlbum

if TYPE_CHECKING:
    from .. import Client


async def create_story_album(
    self: Client, chat_id: int | str, title: str, story_ids: Iterable[int] = ()
) -> StoryAlbum:
    """Create a story album.

    An album groups some of a chat's profile stories under a title.

    Args:
        chat_id: The chat the album belongs to: ``"me"`` / ``"self"`` for your
            own, or a channel you manage, by numeric chat id or username (with
            or without ``@``).
        title: The album's title.
        story_ids: The ids of the profile stories to put in the album. Empty
            by default.

    Returns:
        The new album.

    Example:
        ```python
        album = await app.create_story_album("me", "Holidays", [story_id])
        print(album.album_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().create_story_album, resolved, title, list(story_ids)
    )
    return StoryAlbum._parse(payload)
