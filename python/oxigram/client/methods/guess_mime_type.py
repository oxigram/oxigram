"""`Client.guess_mime_type` — the MIME type of a file name."""

from __future__ import annotations

import mimetypes
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


def guess_mime_type(self: Client, filename: str) -> str | None:
    """The MIME type a file name's extension stands for (``"photo.jpg"`` ->
    ``"image/jpeg"``), or None for an unknown one."""
    return mimetypes.guess_type(filename, strict=False)[0]
