"""`Client.save_file` — upload a file for raw requests."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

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
    for no ``path``. Uploads stream inside the native core, so ``file_id``
    and ``file_part`` (resuming) and ``progress`` are not used."""
    if path is None:
        return None
    from ...dispatcher import _read_tl

    value, name = _normalize_media_input(path, None, "file")
    data = await self._call(self._require_client().save_file, value, name)
    return _read_tl(bytes(data))
