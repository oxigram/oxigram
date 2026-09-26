from __future__ import annotations

from .handler import Handler


class MessageHandler(Handler):
    """Handler for new messages; use via ``Client.add_handler`` or ``@app.on_message``."""
