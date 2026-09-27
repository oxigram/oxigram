"""Media-argument normalizers shared by the document-family senders."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def _normalize_thumb(thumb: Any) -> Any:
    """A thumbnail argument as the native core wants it: a path str or
    bytes (file objects are read, like the media themselves)."""
    if thumb is None:
        return None
    if isinstance(thumb, Path):
        return str(thumb)
    read = getattr(thumb, "read", None)
    if callable(read):
        data = read()
        if not isinstance(data, bytes):
            raise TypeError(f"unsupported thumb {thumb!r}: must be opened in binary mode")
        return data
    return thumb


def _normalize_media_input(media: Any, file_name: str | None, what: str) -> tuple[Any, str | None]:
    """A media argument as (native input, file_name): Pyrogram's four
    kinds — path/`Path`, an HTTP(S) URL, a file_id, or a binary file
    object (read into bytes, named by the object's ``.name``)."""
    if isinstance(media, Path):
        return str(media), file_name
    if hasattr(media, "read") and callable(media.read):
        data = media.read()
        if not isinstance(data, bytes):
            raise TypeError(f"unsupported {what} {media!r}: must be opened in binary mode")
        name = getattr(media, "name", None)
        if file_name is None and isinstance(name, str):
            file_name = os.path.basename(name)
        return data, file_name
    return media, file_name
