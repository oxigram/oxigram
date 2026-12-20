from __future__ import annotations

from .handler import Handler


class StoppedMessageGenerationHandler(Handler):
    """A handler for users asking the bot to stop generating a message.

    The callback is called as ``async def callback(client, update)`` with
    a :class:`~oxigram.types.MessageGenerationStopped` naming the chat and
    the draft to stop streaming.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_stopped_message_generation`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import StoppedMessageGenerationHandler


        async def stop(client, update):
            print(update.draft_id)


        app.add_handler(StoppedMessageGenerationHandler(stop))
        ```
    """
