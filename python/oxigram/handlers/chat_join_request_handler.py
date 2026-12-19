from __future__ import annotations

from .handler import Handler


class ChatJoinRequestHandler(Handler):
    """Handler for a request to join a chat the bot administers; the callback
    gets a ChatJoinRequest. Use via ``Client.add_handler`` or
    ``@Client.on_chat_join_request``."""
