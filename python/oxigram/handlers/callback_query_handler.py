from __future__ import annotations

from .handler import Handler


class CallbackQueryHandler(Handler):
    """Handler for inline keyboard button presses; use via ``Client.add_handler``
    or the ``@Client.on_callback_query`` decorator."""
