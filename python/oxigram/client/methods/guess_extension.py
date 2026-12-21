"""`Client.guess_extension` — the file extension of a MIME type."""

from __future__ import annotations

import mimetypes
from typing import TYPE_CHECKING

from .guess_mime_type import TGS_MIME_TYPE

if TYPE_CHECKING:
    from .. import Client


def guess_extension(self: Client, mime_type: str) -> str | None:
    """Guess the usual file extension of a MIME type.

    The guess comes from Python's :mod:`mimetypes` registry, including its
    non-standard types, plus ``.tgs`` for ``"application/x-tgsticker"``
    (animated stickers).

    Args:
        mime_type: A MIME type, such as ``"image/jpeg"``.

    Returns:
        The extension with its leading dot, such as ``".jpg"``, or ``None`` for
        an unknown MIME type.

    Example:
        ```python
        app.guess_extension("image/jpeg")  # ".jpg"
        ```
    """
    if mime_type.lower() == TGS_MIME_TYPE:
        return ".tgs"
    return mimetypes.guess_extension(mime_type, strict=False)
