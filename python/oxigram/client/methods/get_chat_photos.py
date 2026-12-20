"""`Client.get_chat_photos` — a user's or chat's profile photos."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...enums import MessagesFilter
from ...types import Photo
from ...utils import get_peer_type

if TYPE_CHECKING:
    from .. import Client


async def get_chat_photos(self: Client, chat_id: int | str, limit: int = 0) -> AsyncIterator[Photo]:
    """Iterate over the profile photos of a user, group or channel.

    A user's photos are fetched 100 at a time as you iterate. A group's or
    channel's photos come from the service messages announcing each photo
    change, so a photo whose message was deleted is not yielded.

    Args:
        chat_id: The user, group or channel: a numeric id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for yourself.
        limit: How many photos to yield at most. ``0``, the default, yields all
            of them.

    Yields:
        The profile photos, newest first.

    Example:
        ```python
        async for photo in app.get_chat_photos("me"):
            print(photo.file_id, photo.date)
        ```
    """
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
        photos = [Photo._from_dict(data) for data in payload["photos"]]
        if not photos:
            return
        for photo in photos:
            if photo is not None:
                yield photo
            current += 1
            if current >= total:
                return
