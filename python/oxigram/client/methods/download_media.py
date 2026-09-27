"""`Client.download_media` — download a message's media.

Also hosts the shared `_downloadable_file_id` probe and the
`_EXTENSION_BY_TYPE` table the path-naming below uses.
"""

from __future__ import annotations

import io
import os
from datetime import datetime
from time import time
from typing import TYPE_CHECKING, Any

from ..base import random_id

if TYPE_CHECKING:
    from .. import Client


def _downloadable_file_id(message: Any) -> str:
    """The file_id of a message's first downloadable media, probed in
    Pyrogram's fixed order (audio, document, photo, sticker, animation,
    video, voice, video_note, new_chat_photo)."""
    if isinstance(message, str):
        return message  # already a file_id
    for kind in (
        "audio",
        "document",
        "photo",
        "sticker",
        "animation",
        "video",
        "voice",
        "video_note",
        "new_chat_photo",
    ):
        media = getattr(message, kind, None)
        if media is not None and getattr(media, "file_id", None):
            return media.file_id
    raise ValueError("This message doesn't contain any downloadable media")


_EXTENSION_BY_TYPE: dict[str, str] = {
    "photo": ".jpg",
    "voice": ".ogg",
    "video": ".mp4",
    "animation": ".mp4",
    "video_note": ".mp4",
    "document": ".zip",
    "sticker": ".webp",
    "audio": ".mp3",
}


async def download_media(
    self: Client,
    message: Any,
    file_name: str = "downloads/",
    in_memory: bool = False,
    block: bool = True,
    progress: Any | None = None,
    progress_args: tuple = (),
) -> str | io.BytesIO | None:
    """Download the media of a message (or a bare ``file_id``).

    Returns the absolute path of the written file, the bytes themselves
    (``in_memory=True``), or ``None`` when the download failed. The
    native core streams the chunks (grammers' iterator — DC migration
    and parallel big-file parts included).
    """
    file_id = _downloadable_file_id(message)
    media = None if isinstance(message, str) else getattr(message, "media", None)

    directory, raw_name = os.path.split(file_name)
    kind: str | None = media if isinstance(media, str) else getattr(media, "value", None)
    media_file_name = None if isinstance(message, str) else getattr(message, "file_name", None)
    name: str = raw_name or media_file_name or ""
    directory = directory or "downloads"

    if in_memory:
        data = await self._call(self._require_client().download_media, file_id, None)
        buffer = io.BytesIO(data)
        fallback = _EXTENSION_BY_TYPE.get(kind or "", ".unknown")
        buffer.name = name or f"downloads{fallback}"
        return buffer

    if not name:
        date = int(time())
        extension = (
            os.path.splitext(media_file_name)[1]
            if media_file_name
            else _EXTENSION_BY_TYPE.get(kind or "", ".unknown")
        )
        name = "{kind}_{date}_{rand}{ext}".format(
            kind=kind or "file",
            date=datetime.fromtimestamp(date).strftime("%Y-%m-%d_%H-%M-%S"),
            rand=random_id(),
            ext=extension,
        )
    path = os.path.join(directory, name)
    os.makedirs(directory or ".", exist_ok=True)
    return await self._call(self._require_client().download_media, file_id, path)
