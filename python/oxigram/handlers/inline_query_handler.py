from __future__ import annotations

from .handler import Handler


class InlineQueryHandler(Handler):
    """A handler for inline queries (``@your_bot query``).

    The callback is called as ``async def callback(client, inline_query)``
    with an :class:`~oxigram.types.InlineQuery`.

    The decorator form is :attr:`~oxigram.Client.on_inline_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import InlineQueryHandler


        async def search(client, inline_query):
            await inline_query.answer([...])


        app.add_handler(InlineQueryHandler(search))
        ```
    """
