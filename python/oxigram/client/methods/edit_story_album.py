"""`Client.edit_story_album` — rename an album or change its stories."""

from __future__ import annotations

import json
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
    """Rename a story album, add or remove stories, or set their ``order``
    (story ids); what is left None stays. Returns the album."""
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
    return StoryAlbum._parse(json.loads(payload))
