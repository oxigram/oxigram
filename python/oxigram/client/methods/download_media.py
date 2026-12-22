"""`Client.download_media` — download a message's media."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import inspect
import io
import mimetypes
import os
import re
from collections.abc import Callable
from datetime import datetime
from functools import partial
from typing import TYPE_CHECKING, Any

from ...errors import StopTransmission
from ..base import random_id, script_dir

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


# Pyrogram's FileType names, by the type id a file_id starts with.
_FILE_TYPES = (
    "thumbnail",
    "chat_photo",
    "photo",
    "voice",
    "video",
    "document",
    "encrypted",
    "temp",
    "sticker",
    "audio",
    "animation",
    "encrypted_thumbnail",
    "wallpaper",
    "video_note",
    "secure_raw",
    "secure",
    "background",
    "document_as_file",
)
_PHOTO_FILE_TYPES = {"thumbnail", "chat_photo", "photo", "encrypted_thumbnail", "wallpaper"}
# The file_id's type word carries these flags above the type.
_FILE_ID_FLAGS = 1 << 24 | 1 << 25


def _file_id_type(file_id: str) -> str | None:
    """The file type a ``file_id`` encodes (``"photo"``, ``"voice"``, ...),
    read from its first word; ``None`` when it does not decode."""
    try:
        packed = base64.urlsafe_b64decode(file_id + "=" * (-len(file_id) % 4))
    except (ValueError, TypeError):
        return None
    # zero-run-length encoded: a zero byte is followed by how many zeros
    head = bytearray()
    zeros = False
    for byte in packed:
        if zeros:
            head += bytes(byte)
            zeros = False
        elif byte == 0:
            zeros = True
        else:
            head.append(byte)
        if len(head) >= 4:
            break
    if len(head) < 4:
        return None
    type_id = int.from_bytes(head[:4], "little") & ~_FILE_ID_FLAGS
    return _FILE_TYPES[type_id] if 0 <= type_id < len(_FILE_TYPES) else None


def _file_id_name(file_id: str) -> str:
    """The name a bare ``file_id`` downloads under, as in Pyrogram: its file
    type, the time and an extension for that type."""
    kind = _file_id_type(file_id)
    if kind is None:
        return _file_name("document", None)
    if kind in _PHOTO_FILE_TYPES:
        extension = ".jpg"
    elif kind == "document":
        extension = ".zip"
    else:
        extension = _DEFAULT_EXTENSION.get(kind, ".unknown")
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return f"{kind}_{stamp}_{random_id()}{extension}"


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


# What separates the parts of a path; on Windows also a drive or a stream.
_PATH_SEPARATORS = re.compile(r"[\\/:]" if os.name == "nt" else "/")


def _safe_name(name: str) -> str:
    """The last part of a file name its sender chose, so that it can't lead
    out of the download directory; empty when that names no file."""
    name = _PATH_SEPARATORS.split(name.replace("\0", ""))[-1]
    return "" if name in (".", "..") else name


def _file_name(kind: str, media: Any) -> str:
    """The name a download gets when the caller gives none: the media's own
    file name without any directories in it, else ``<kind>_<date>_<random><extension>``."""
    own = _safe_name(getattr(media, "file_name", None) or "")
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

    A message's media is looked for in this order: audio, document, photo,
    sticker, animation, video, voice, video note, new chat photo; the first one
    found is downloaded.

    When ``file_name`` names a directory, the file keeps the media's own file
    name (without any directories in it, so it can't be saved elsewhere), or
    else gets one like ``photo_2024-01-31_12-00-00_<random>.jpg``, with an
    extension guessed from its MIME type or its kind (for a bare ``file_id``,
    the kind it encodes). A bare file name with no directory goes into
    ``downloads/``. Relative paths are relative to the current working
    directory (the running script's directory in the ``pyrogram`` and
    ``hydrogram`` shims, as in Pyrogram), and missing directories are created.

    Args:
        message: What to download: a :class:`~oxigram.types.Message` with
            media, a media object such as :class:`~oxigram.types.Photo` or
            :class:`~oxigram.types.Document`, or the ``file_id`` of a file on
            Telegram.
        file_name: Where to save the file. A path ending in a separator
            (``/``, the default ``"downloads/"``) is a directory to save it
            in under its own name; anything else is the file's path.
        in_memory: Keep the file in memory instead of writing it to disk:
            a :class:`io.BytesIO` is returned, named after the file
            (its ``.name``) and positioned at the start.
        block: Wait until the download is done. Turn it off to download in the
            background: this then returns ``None`` at once.
        progress: A callback to follow the download, called as
            ``progress(current, total, *progress_args)`` with the bytes
            received so far and the file's size (``0`` when unknown, as for a
            bare ``file_id``). It may be a coroutine function. Calling
            :meth:`Client.stop_transmission` in it cancels the download.
        progress_args: Extra arguments for ``progress``, passed after
            ``current`` and ``total``.

    Returns:
        The absolute path of the downloaded file; with ``in_memory``, the
        file as a :class:`io.BytesIO`. ``None`` if ``block`` is off or
        ``progress`` stopped the download.

    Raises:
        ValueError: When ``message`` holds no downloadable media.

    Example:
        ```python
        # Into downloads/, under the file's own name
        path = await app.download_media(message)

        # To a chosen path, following the progress
        async def progress(current, total):
            print(f"{current * 100 / total:.1f}%")

        await app.download_media(message, "files/photo.jpg", progress=progress)

        # In memory
        file = await app.download_media(message, in_memory=True)
        data = file.getvalue()
        ```
    """
    directory, name = os.path.split(file_name)
    if isinstance(message, str):
        media, file_id = None, message
        name = name or _file_id_name(file_id)
    else:
        kind, media = _media_of(message)
        file_id = media.file_id
        name = name or _file_name(kind, media)
    # Pyrogram resolves relative paths against the script's directory.
    base = script_dir() if self._legacy else ""
    path = os.path.abspath(os.path.join(base, directory or "downloads", name))
    total = getattr(media, "file_size", None) or 0

    async def run() -> str | io.BytesIO | None:
        if progress is None:
            # one native call: streamed to the file, or returned as bytes
            if not in_memory:
                os.makedirs(os.path.dirname(path), exist_ok=True)
            data = await self._call(
                self._require_client().download_media,
                file_id,
                None if in_memory else path,
                total or None,
            )
            if not in_memory:
                return path
            buffer = io.BytesIO(data)
            buffer.name = name
            return buffer
        if in_memory:
            buffer = io.BytesIO()
            if not await follow(buffer.write):
                return None
            buffer.name = name
            buffer.seek(0)
            return buffer
        os.makedirs(os.path.dirname(path), exist_ok=True)
        part = _part_path(path)
        try:
            with open(part, "wb") as file:
                if not await follow(lambda chunk: asyncio.to_thread(file.write, chunk)):
                    return None
            if part != path:
                os.replace(part, os.path.realpath(path))
        finally:
            # whatever ended the download early, no part of it stays behind
            if part != path:
                with contextlib.suppress(FileNotFoundError):
                    os.remove(part)
        return path

    async def follow(write: Callable[[bytes], Any]) -> bool:
        """Pass each chunk to ``write`` as it arrives, then report the
        progress; False when the callback stopped the download."""
        assert progress is not None
        received = 0
        try:
            async for chunk in self.get_file(file_id):
                written = write(chunk)
                if inspect.isawaitable(written):
                    await written
                received += len(chunk)
                if inspect.iscoroutinefunction(progress):
                    await progress(received, total, *progress_args)
                    continue
                # a plain function runs in the client's executor, as in Pyrogram
                call = partial(progress, received, total, *progress_args)
                outcome = await asyncio.get_running_loop().run_in_executor(self.executor, call)
                if inspect.isawaitable(outcome):
                    await outcome
        except StopTransmission:
            # `stop_transmission()` from the progress callback.
            return False
        return True

    if block:
        return await run()
    task = asyncio.create_task(run())
    self._background_tasks.add(task)
    task.add_done_callback(self._background_tasks.discard)
    return None


def _part_path(path: str) -> str:
    """Where a download to ``path`` is written until it is complete, so that
    one that stops leaves a file already there as it was: next to it, or
    ``path`` itself when that is something else than a file (a device, a
    pipe), which must not be replaced."""
    if os.path.exists(path) and not os.path.isfile(path):
        return path
    return os.path.join(os.path.dirname(os.path.realpath(path)), f".{random_id()}.part")
