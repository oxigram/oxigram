from __future__ import annotations

from .handler import Handler


class ChatMemberUpdatedHandler(Handler):
    """Handler for a member joining, leaving, or being promoted, restricted or
    banned in a chat; the callback gets a ChatMemberUpdated. Use via
    ``Client.add_handler`` or ``@Client.on_chat_member_updated``."""
