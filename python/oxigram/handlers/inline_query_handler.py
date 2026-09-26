from __future__ import annotations

from .handler import Handler


class InlineQueryHandler(Handler):
    """Handler for inline queries (``@bot query``); use via ``Client.add_handler``
    or the ``@Client.on_inline_query`` decorator."""
