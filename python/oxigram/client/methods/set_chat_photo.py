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
    """Set the photo of a group, supergroup or channel.

    Pass ``photo`` for a still photo, or ``video`` for an animated one. You
    need the right to change the chat's info.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        photo: The photo: a local file path, the ``file_id`` of a photo already
            on Telegram, or raw bytes or a binary file object. With a
            ``file_id``, ``video`` is ignored.
        video: An animated photo: a local file path, or raw bytes or a binary
            file object.
        video_start_ts: The moment of ``video``, in seconds, to show as the
            still image.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user, or ``photo`` is the ``file_id``
            of something other than a photo.
        TypeError: When a file object is not opened in binary mode.

    Example:
        ```python
        await app.set_chat_photo(chat_id, photo="photo.jpg")

        await app.set_chat_photo(chat_id, video="animation.mp4", video_start_ts=1.5)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    photo, _ = _normalize_media_input(photo, None, "photo")
    video, _ = _normalize_media_input(video, None, "video")
    await self._call(self._require_client().set_chat_photo, resolved, photo, video, video_start_ts)
    return True
