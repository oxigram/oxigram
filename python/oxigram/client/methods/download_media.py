"""`Client.download_media` — download a message's media."""

from __future__ import annotations

import asyncio
import inspect
import io
import mimetypes
import os
from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...errors import StopTransmission
from ..base import random_id

if TYPE_CHECKING:
    from .. import Client

# Pyrogram's probing order for a message's downloadable media.
_MEDIA_KINDS = (
    "audio",
    "document",
    "photo",
    "sticker",
    "animation",
    "video",
    "voice",
    "video_note",
    "new_chat_photo",
)

# Extensions for media that carry no file name, when the MIME type does not
# give one either.
_DEFAULT_EXTENSION = {
    "photo": ".jpg",
    "new_chat_photo": ".jpg",
    "voice": ".ogg",
    "video": ".mp4",
    "animation": ".mp4",
    "video_note": ".mp4",
    "sticker": ".webp",
    "audio": ".mp3",
}


def _media_of(message: Any) -> tuple[str, Any]:
    """(kind, media object) of a message's first downloadable media; a media
    object passed directly is its own media."""
    if getattr(message, "file_id", None):
        kind = type(message).__name__.lower()
        return ("video_note" if kind == "videonote" else kind), message
    for kind in _MEDIA_KINDS:
        media = getattr(message, kind, None)
        if media is not None and getattr(media, "file_id", None):
            return kind, media
    raise ValueError("This message doesn't contain any downloadable media")


def _file_name(kind: str, media: Any) -> str:
    """The name a download gets when the caller gives none: the media's own
    file name, else ``<kind>_<date>_<random><extension>``."""
    own = getattr(media, "file_name", None)
    if own:
        return own
    mime_type = getattr(media, "mime_type", None)
    extension = (
        mimetypes.guess_extension(mime_type) if mime_type else None
    ) or _DEFAULT_EXTENSION.get(kind, "")
    if kind == "sticker":
        if getattr(media, "is_video", False):
            extension = ".webm"
        elif getattr(media, "is_animated", False):
            extension = ".tgs"
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return f"{kind}_{stamp}_{random_id()}{extension}"


async def download_media(
    self: Client,
    message: Any,
    file_name: str = "downloads/",
    in_memory: bool = False,
    block: bool = True,
    progress: Callable[..., Any] | None = None,
    progress_args: tuple = (),
) -> str | io.BytesIO | None:
    """Download the media of a message, a media object or a ``file_id``.

    ``file_name`` ending in a separator is a directory (default
    ``downloads/``). Returns the absolute path of the written file, or a
    named ``BytesIO`` with ``in_memory``. ``progress(current, total,
    *progress_args)`` is called after every chunk. With ``block=False`` the
    download runs in the background and this returns ``None``.
    """
    if isinstance(message, str):
        kind, media, file_id = "document", None, message
    else:
        kind, media = _media_of(message)
        file_id = media.file_id

    directory, name = os.path.split(file_name)
    name = name or _file_name(kind, media)
    path = os.path.abspath(os.path.join(directory or "downloads", name))
    total = getattr(media, "file_size", None) or 0

    async def run() -> str | io.BytesIO | None:
        if progress is None:
            # one native call: streamed to the file, or returned as bytes
            if not in_memory:
                os.makedirs(os.path.dirname(path), exist_ok=True)
            data = await self._call(
                self._require_client().download_media, file_id, None if in_memory else path
            )
            if not in_memory:
                return path
            buffer = io.BytesIO(data)
            buffer.name = name
            return buffer
        buffer = io.BytesIO()
        try:
            async for chunk in self.get_file(file_id):
                buffer.write(chunk)
                outcome = progress(buffer.tell(), total, *progress_args)
                if inspect.isawaitable(outcome):
                    await outcome
        except StopTransmission:
            # `stop_transmission()` from the progress callback.
            return None
        if in_memory:
            buffer.name = name
            buffer.seek(0)
            return buffer
        os.makedirs(os.path.dirname(path), exist_ok=True)
        await asyncio.get_running_loop().run_in_executor(None, _write_file, path, buffer.getvalue())
        return path

    if block:
        return await run()
    task = asyncio.create_task(run())
    self._background_tasks.add(task)
    task.add_done_callback(self._background_tasks.discard)
    return None


def _write_file(path: str, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)
