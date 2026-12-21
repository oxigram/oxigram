"""`Client.guess_mime_type` — the MIME type of a file name."""

from __future__ import annotations

import mimetypes
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

# Telegram's animated stickers, which Python's registry does not know
TGS_MIME_TYPE = "application/x-tgsticker"


def guess_mime_type(self: Client, filename: str) -> str | None:
    """Guess the MIME type of a file from its name's extension.

    The guess comes from Python's :mod:`mimetypes` registry, including its
    non-standard types, plus ``.tgs`` (animated stickers) as
    ``"application/x-tgsticker"``.

    Args:
        filename: A file name or path, such as ``"photo.jpg"``.

    Returns:
        The MIME type, such as ``"image/jpeg"``, or ``None`` for an unknown
        extension.

    Example:
        ```python
        app.guess_mime_type("photo.jpg")  # "image/jpeg"
        ```
    """
    if filename.lower().endswith(".tgs"):
        return TGS_MIME_TYPE
    return mimetypes.guess_type(filename, strict=False)[0]
