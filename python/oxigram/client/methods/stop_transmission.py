"""`Client.stop_transmission` — abort a transfer from its progress callback."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

from ...errors import StopTransmission

if TYPE_CHECKING:
    from .. import Client


def stop_transmission(self: Client) -> NoReturn:
    """Stop the upload or download whose progress callback calls this.

    Call it from inside a ``progress`` callback. It works by raising
    :class:`~oxigram.StopTransmission`, so nothing after it in the callback runs.
    :meth:`Client.download_media` and the ``send_*`` upload methods then return
    ``None``, while :meth:`Client.save_file` lets the exception propagate.

    Raises:
        StopTransmission: Always; this is how the transfer is stopped.

    Example:
        ```python
        async def progress(current, total):
            if current > 10 * 1024 * 1024:
                app.stop_transmission()

        message = await app.send_document("me", "big_file.zip", progress=progress)
        if message is None:
            print("Upload stopped")
        ```
    """
    raise StopTransmission
