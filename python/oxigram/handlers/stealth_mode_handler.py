from __future__ import annotations

from .handler import Handler


class StealthModeHandler(Handler):
    """Handler for the account's story stealth mode changing; the callback gets a
    StealthMode. Use via ``Client.add_handler`` or
    ``@Client.on_stealth_mode``. Past Pyrogram 2.0.106."""
