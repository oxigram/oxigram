"""`Client.delete_profile_photos` — delete profile photos."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_profile_photos(self: Client, photo_ids: str | Iterable[str]) -> bool:
    """Delete one or more of your own profile photos.

    Args:
        photo_ids: The ``file_id`` of a profile photo, or an iterable of them,
            to delete. Take them from the photos :meth:`Client.get_chat_photos`
            yields for ``"me"``.

    Returns:
        ``True`` if any photo was deleted, ``False`` otherwise.

    Example:
        ```python
        photos = [photo async for photo in app.get_chat_photos("me")]

        # Delete the current photo
        await app.delete_profile_photos(photos[0].file_id)

        # Delete all of them
        await app.delete_profile_photos([photo.file_id for photo in photos])
        ```
    """
    ids = [photo_ids] if isinstance(photo_ids, str) else list(photo_ids)
    return bool(await self._call(self._require_client().delete_profile_photos, ids))
