"""`Client.create_story_album` — make an album of profile stories."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import StoryAlbum

if TYPE_CHECKING:
    from .. import Client


async def create_story_album(
    self: Client, chat_id: int | str, title: str, story_ids: Iterable[int] = ()
) -> StoryAlbum:
    """Create a story album named ``title`` holding some of the chat's
    profile stories, and return it."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().create_story_album, resolved, title, list(story_ids)
    )
    return StoryAlbum._parse(json.loads(payload))
