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
    """Upload a local file (a path or a binary file object) and return the
    raw ``InputFile`` that raw requests (``Client.invoke``) take; ``None``
    for no ``path``. ``progress(current, total, *progress_args)`` follows
    the upload; stopping it from there raises `StopTransmission`. Uploads
    stream inside the native core, so ``file_id`` and ``file_part``
    (resuming) are not used."""
    if path is None:
        return None
    from ...dispatcher import _read_tl

    value, name = _normalize_media_input(path, None, "file")
    native = self._require_client()
    if progress is None:
        data = await self._call(native.save_file, value, name)
        return _read_tl(bytes(data))
    reporter = UploadProgress(asyncio.get_running_loop(), progress, progress_args)
    try:
        data = await self._call(native.save_file, value, name, progress=reporter)
    except Exception as e:
        if reporter.stopped:
            raise StopTransmission from e
        raise
    finally:
        await reporter.drain()
    return _read_tl(bytes(data))
