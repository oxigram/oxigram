"""`Client.stop_transmission` — abort a download from its progress callback."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

from ...errors import StopTransmission

if TYPE_CHECKING:
    from .. import Client


def stop_transmission(self: Client) -> NoReturn:
    """Abort the download whose progress callback calls this;
    ``download_media`` then returns ``None``."""
    raise StopTransmission
