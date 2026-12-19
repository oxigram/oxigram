from __future__ import annotations

from .handler import Handler


class StoryHandler(Handler):
    """Handler for a story being posted, edited or deleted by a chat the
    account follows (user accounts); the callback gets a Story. Use via
    ``Client.add_handler`` or ``@Client.on_story``. Past Pyrogram 2.0.106."""
