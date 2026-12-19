from __future__ import annotations

from .handler import Handler


class PollHandler(Handler):
    """Handler for a poll changing state (new votes, closing); the callback
    gets the Poll. Use via ``Client.add_handler`` or ``@Client.on_poll``."""
