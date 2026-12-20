from __future__ import annotations

from .handler import Handler


class BusinessConnectionHandler(Handler):
    """A handler for business accounts connecting or disconnecting the bot.

    The callback is called as ``async def callback(client, connection)`` with
    a :class:`~oxigram.types.BusinessConnection`; ``is_enabled`` is
    ``False`` once the account disconnected the bot.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_business_connection`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import BusinessConnectionHandler


        async def connected(client, connection):
            print(connection.id, connection.rights)


        app.add_handler(BusinessConnectionHandler(connected))
        ```
    """
