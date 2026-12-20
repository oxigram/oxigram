from __future__ import annotations

from .handler import Handler


class SubscriptionHandler(Handler):
    """A handler for changes to users' paid subscriptions to the bot.

    The callback is called as ``async def callback(client, update)`` with
    a :class:`~oxigram.types.BotSubscriptionUpdated` with the subscription's
    new ``state``.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_subscription`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import SubscriptionHandler


        async def subscription(client, update):
            print(update.invoice_payload, update.state)


        app.add_handler(SubscriptionHandler(subscription))
        ```
    """
