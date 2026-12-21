"""`Client.save_file` — upload a file for raw requests."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from ...errors import StopTransmission
from .._progress import UploadProgress
from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def save_file(
    self: Client,
    path: Any,
    file_id: int | None = None,
    file_part: int = 0,
    progress: Callable[..., Any] | None = None,
    progress_args: tuple = (),
) -> Any:
    """Upload a file to Telegram, for use in raw API calls.

    The typed ``send_*`` methods upload files themselves; this is for building
    raw requests with :meth:`Client.invoke`, which take the uploaded file as a
    raw ``InputFile`` object.

    Args:
        path: The file to upload: a local file path, raw bytes, or a binary
            file object (its ``.name``, if any, names the upload). ``None``
            uploads nothing.
        file_id: Not used: oxigram can't resume an upload. Accepted for
            compatibility.
        file_part: Not used, like ``file_id``.
        progress: A callback to follow the upload, called as
            ``progress(current, total, *progress_args)`` with the bytes sent so
            far and the file's size. It may be a coroutine function. Calling
            :meth:`Client.stop_transmission` in it cancels the upload.
        progress_args: Extra arguments for ``progress``, passed after
            ``current`` and ``total``.

    Returns:
        The uploaded file as a raw ``InputFile`` object, or ``None`` when
        ``path`` is ``None``.

    Raises:
        StopTransmission: When ``progress`` stopped the upload.
        TypeError: When a file object isn't opened in binary mode.

    Example:
        ```python
        from oxigram import raw

        file = await app.save_file("report.pdf")
        await app.invoke(
            raw.functions.messages.UploadMedia(
                peer=await app.resolve_peer("me"),
                media=raw.types.InputMediaUploadedDocument(
                    file=file, mime_type="application/pdf", attributes=[]
                ),
            )
        )
        ```
    """
    if path is None:
        return None
    from ...dispatcher import _read_tl

    value, name = _normalize_media_input(path, None, "file")
    native = self._require_client()
    if progress is None:
        data = await self._call(native.save_file, value, name)
        return _read_tl(bytes(data))
    reporter = UploadProgress(asyncio.get_running_loop(), progress, progress_args, self.executor)
    try:
        data = await self._call(native.save_file, value, name, progress=reporter)
    except Exception as e:
        if reporter.stopped:
            raise StopTransmission from e
        raise
    finally:
        await reporter.drain()
    return _read_tl(bytes(data))
