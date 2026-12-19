from __future__ import annotations

from .handler import Handler


class StoriesReadHandler(Handler):
    """Handler for the account seeing a chat's stories (on any of its devices); the
    callback gets a StoriesRead. Use via ``Client.add_handler`` or
    ``@Client.on_stories_read``. Past Pyrogram 2.0.106."""
