"""`Client.stop_transmission` — abort a transfer from its progress callback."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

from ...errors import StopTransmission

if TYPE_CHECKING:
    from .. import Client


def stop_transmission(self: Client) -> NoReturn:
    """Abort the download or upload whose progress callback calls this:
    ``download_media`` and the ``send_*`` methods then return ``None``,
    and ``save_file`` raises `StopTransmission`."""
    raise StopTransmission
