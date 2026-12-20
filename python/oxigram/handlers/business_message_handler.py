from __future__ import annotations

from .handler import Handler


class BusinessMessageHandler(Handler):
    """A handler for new messages in a connected business account's chats.

    The callback is called as ``async def callback(client, message)`` with
    the :class:`~oxigram.types.Message`, whose ``business_connection_id``
    names the connection. Business messages reach only this handler, never
    :attr:`~oxigram.Client.on_message`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_business_message`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import BusinessMessageHandler


        async def business_message(client, message):
            print(message.chat.id, message.text)


        app.add_handler(BusinessMessageHandler(business_message))
        ```
    """
