"""`Client.edit_story_album` — rename an album or change its stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import StoryAlbum

if TYPE_CHECKING:
    from .. import Client


def _ids(values: Iterable[int] | None) -> list[int] | None:
    return list(values) if values is not None else None


async def edit_story_album(
    self: Client,
    chat_id: int | str,
    album_id: int,
    title: str | None = None,
    add_story_ids: Iterable[int] | None = None,
    remove_story_ids: Iterable[int] | None = None,
    order: Iterable[int] | None = None,
) -> StoryAlbum:
    """Rename a story album, add or remove stories, or reorder them.

    Only what you pass changes; arguments left ``None`` keep the album as
    it is.

    Args:
        chat_id: The chat the album belongs to: ``"me"`` / ``"self"`` for your
            own, or a channel you manage, by numeric chat id or username (with
            or without ``@``).
        album_id: The id of the album to edit.
        title: A new title.
        add_story_ids: The ids of profile stories to add.
        remove_story_ids: The ids of stories to remove from the album.
        order: The album's story ids, in the order to show them.

    Returns:
        The edited album.

    Example:
        ```python
        await app.edit_story_album("me", album_id, title="Summer 2026")
        await app.edit_story_album("me", album_id, add_story_ids=[story_id])
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().update_story_album,
        resolved,
        album_id,
        title,
        _ids(remove_story_ids),
        _ids(add_story_ids),
        _ids(order),
    )
    return StoryAlbum._parse(payload)
