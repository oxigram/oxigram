from __future__ import annotations

from .handler import Handler


class SharedWidgetQueryHandler(Handler):
    """A handler for queries from the bot's shared widgets in forwarded messages.

    The callback is called as ``async def callback(client, query)`` with
    a :class:`~oxigram.types.SharedWidgetQuery`, which the bot answers
    within 15 seconds with :meth:`~oxigram.types.SharedWidgetQuery.answer`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_shared_widget_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import SharedWidgetQueryHandler


        async def shared_query(client, query):
            await query.answer(query.widget_id)


        app.add_handler(SharedWidgetQueryHandler(shared_query))
        ```
    """
