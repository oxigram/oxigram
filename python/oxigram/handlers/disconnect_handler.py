from __future__ import annotations

from collections.abc import Callable

from .handler import Handler


class DisconnectHandler(Handler):
    """Handler called with the client once it disconnects (when it stops;
    grammers reconnects dropped connections on its own). A client keeps one:
    adding another replaces it, as in Pyrogram."""

    def __init__(self, callback: Callable) -> None:
        super().__init__(callback)
