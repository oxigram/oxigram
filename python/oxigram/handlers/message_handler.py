from __future__ import annotations

from .handler import Handler


class MessageHandler(Handler):
    """A handler for new messages.

    The callback is called as ``async def callback(client, message)`` with
    each new :class:`~oxigram.types.Message` that passes the filters.

    The decorator form is :attr:`~oxigram.Client.on_message`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram import filters
        from oxigram.handlers import MessageHandler


        async def echo(client, message):
            await message.reply_text(message.text)


        app.add_handler(MessageHandler(echo, filters.text))
        ```
    """
