"""`Client.set_chat_photo` — set the photo of a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def set_chat_photo(
    self: Client,
    chat_id: int | str,
    *,
    photo: Any = None,
    video: Any = None,
    video_start_ts: float | None = None,
) -> bool:
    """Set the photo of a group or channel: ``photo`` is a local path, a
    binary file object or a photo file_id; ``video`` (an animated photo) a
    path or file object, shown from ``video_start_ts`` seconds.

    Raises:
        ValueError: ``chat_id`` is a user.
    """
    resolved = await self._resolve_chat_id(chat_id)
    photo, _ = _normalize_media_input(photo, None, "photo")
    video, _ = _normalize_media_input(video, None, "video")
    await self._call(self._require_client().set_chat_photo, resolved, photo, video, video_start_ts)
    return True
