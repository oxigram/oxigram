"""`Client.get_story_albums` — a chat's story albums."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import StoryAlbum

if TYPE_CHECKING:
    from .. import Client


async def get_story_albums(self: Client, chat_id: int | str) -> list[StoryAlbum]:
    """A chat's story albums, in their order."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_story_albums, resolved)
    return [StoryAlbum._parse(data) for data in json.loads(payload)]
