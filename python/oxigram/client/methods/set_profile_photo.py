"""`Client.set_profile_photo` — set the account's profile photo."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def set_profile_photo(self: Client, *, photo: Any = None, video: Any = None) -> bool:
    """Upload a new profile photo for the account: ``photo`` or an animated
    ``video``, each a local path or a binary file object."""
    photo, _ = _normalize_media_input(photo, None, "photo")
    video, _ = _normalize_media_input(video, None, "video")
    return bool(await self._call(self._require_client().set_profile_photo, photo, video))
