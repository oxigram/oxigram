"""`Client.delete_profile_photos` — delete profile photos."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_profile_photos(self: Client, photo_ids: str | Iterable[str]) -> bool:
    """Delete one of the account's profile photos or several, by the photo
    file ids :meth:`get_chat_photos` gives."""
    ids = [photo_ids] if isinstance(photo_ids, str) else list(photo_ids)
    return bool(await self._call(self._require_client().delete_profile_photos, ids))
