from __future__ import annotations

from .handler import Handler


class PreCheckoutQueryHandler(Handler):
    """A handler for payments awaiting the bot's confirmation.

    The callback is called as ``async def callback(client, query)`` with
    a :class:`~oxigram.types.PreCheckoutQuery`, which the bot must answer
    within 10 seconds with :meth:`~oxigram.types.PreCheckoutQuery.answer`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_pre_checkout_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import PreCheckoutQueryHandler


        async def checkout(client, query):
            await query.answer(True)


        app.add_handler(PreCheckoutQueryHandler(checkout))
        ```
    """
