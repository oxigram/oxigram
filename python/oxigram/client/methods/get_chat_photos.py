"""`Client.get_chat_photos` — a user's or chat's profile photos."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...enums import MessagesFilter
from ...types import Photo
from ...utils import get_peer_type

if TYPE_CHECKING:
    from .. import Client


async def get_chat_photos(self: Client, chat_id: int | str, limit: int = 0) -> AsyncIterator[Photo]:
    """Iterate over the profile photos of a user, newest first, or of a
    group or channel (from its photo-change messages). ``limit`` 0 means
    all of them."""
    resolved = await self._resolve_chat_id(chat_id)
    current = 0
    total = limit or 1 << 31
    if get_peer_type(resolved) != "user":
        async for message in self.search_messages(
            resolved, filter=MessagesFilter.CHAT_PHOTO, limit=limit
        ):
            if message.new_chat_photo is not None:
                yield message.new_chat_photo
        return
    page_size = min(100, total)
    while True:
        payload = await self._call(
            self._require_client().get_user_photos, resolved, current, page_size
        )
        photos = [Photo._from_dict(data) for data in json.loads(payload)["photos"]]
        if not photos:
            return
        for photo in photos:
            if photo is not None:
                yield photo
            current += 1
            if current >= total:
                return
