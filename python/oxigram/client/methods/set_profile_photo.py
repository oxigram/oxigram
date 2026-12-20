"""`Client.set_profile_photo` — set the account's profile photo."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def set_profile_photo(self: Client, *, photo: Any = None, video: Any = None) -> bool:
    """Upload a new profile photo for your account.

    Give ``photo`` for a still photo or ``video`` for an animated one. Both are
    uploaded from your side: URLs and ``file_id`` values are not accepted.

    Args:
        photo: The photo to upload: a local file path, raw bytes, or a binary
            file object.
        video: An animated profile photo to upload, as a short video: a local
            file path, raw bytes, or a binary file object.

    Returns:
        ``True`` when Telegram set the new photo, ``False`` otherwise.

    Example:
        ```python
        await app.set_profile_photo(photo="avatar.jpg")

        # An animated profile photo
        await app.set_profile_photo(video="avatar.mp4")
        ```
    """
    photo, _ = _normalize_media_input(photo, None, "photo")
    video, _ = _normalize_media_input(video, None, "video")
    return bool(await self._call(self._require_client().set_profile_photo, photo, video))
