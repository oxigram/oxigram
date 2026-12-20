from __future__ import annotations

from .handler import Handler


class MessageReactionCountUpdatedHandler(Handler):
    """A handler for changes to the anonymous reaction counts of a message.

    The callback is called as ``async def callback(client, update)`` with a
    :class:`~oxigram.types.MessageReactionCountUpdated`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_message_reaction_count`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import MessageReactionCountUpdatedHandler


        async def counts(client, update):
            print(update.reactions)


        app.add_handler(MessageReactionCountUpdatedHandler(counts))
        ```
    """
