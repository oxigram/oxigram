"""`Client.guess_extension` — the file extension of a MIME type."""

from __future__ import annotations

import mimetypes
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


def guess_extension(self: Client, mime_type: str) -> str | None:
    """Guess the usual file extension of a MIME type.

    The guess comes from Python's :mod:`mimetypes` registry, including its
    non-standard types.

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
    return mimetypes.guess_extension(mime_type, strict=False)
