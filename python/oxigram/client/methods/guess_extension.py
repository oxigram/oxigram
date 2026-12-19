"""`Client.guess_extension` — the file extension of a MIME type."""

from __future__ import annotations

import mimetypes
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


def guess_extension(self: Client, mime_type: str) -> str | None:
    """The usual extension, dot included, of a MIME type (``"image/jpeg"``
    -> ``".jpg"``), or None for an unknown one."""
    return mimetypes.guess_extension(mime_type, strict=False)
