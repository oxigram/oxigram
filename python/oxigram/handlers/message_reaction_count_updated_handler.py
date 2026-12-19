from __future__ import annotations

from .handler import Handler


class MessageReactionCountUpdatedHandler(Handler):
    """Handler for the anonymous reaction counts of a message changing; the
    callback gets a MessageReactionCountUpdated. Use via
    ``Client.add_handler`` or ``@Client.on_message_reaction_count``. Past
    Pyrogram 2.0.106."""
