from __future__ import annotations

from .handler import Handler


class WidgetQueryHandler(Handler):
    """A handler for queries from widgets in messages sent by or through the bot.

    The callback is called as ``async def callback(client, query)`` with
    a :class:`~oxigram.types.WidgetQuery`, which the bot answers within 15
    seconds with :meth:`~oxigram.types.WidgetQuery.answer`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_widget_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import WidgetQueryHandler


        async def query(client, query):
            await query.answer('{"ok": true}')


        app.add_handler(WidgetQueryHandler(query))
        ```
    """
