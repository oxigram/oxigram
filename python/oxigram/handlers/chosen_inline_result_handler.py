from __future__ import annotations

from .handler import Handler


class ChosenInlineResultHandler(Handler):
    """Handler for an inline result a user picked; the callback gets a
    ChosenInlineResult. Use via ``Client.add_handler`` or
    ``@Client.on_chosen_inline_result``."""
