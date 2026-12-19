from __future__ import annotations

from .handler import Handler


class MessageReactionUpdatedHandler(Handler):
    """Handler for a user changing their reactions to a message; the
    callback gets a MessageReactionUpdated. Use via ``Client.add_handler``
    or ``@Client.on_message_reaction``. Past Pyrogram 2.0.106."""
