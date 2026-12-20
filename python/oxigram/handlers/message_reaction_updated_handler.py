from __future__ import annotations

from .handler import Handler


class MessageReactionUpdatedHandler(Handler):
    """A handler for users changing their reactions to a message.

    The callback is called as ``async def callback(client, update)`` with a
    :class:`~oxigram.types.MessageReactionUpdated`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_message_reaction`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import MessageReactionUpdatedHandler


        async def reacted(client, update):
            print(update.old_reaction, update.new_reaction)


        app.add_handler(MessageReactionUpdatedHandler(reacted))
        ```
    """
