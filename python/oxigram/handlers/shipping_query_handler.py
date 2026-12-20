from __future__ import annotations

from .handler import Handler


class ShippingQueryHandler(Handler):
    """A handler for shipping addresses entered for invoices with a flexible price.

    The callback is called as ``async def callback(client, query)`` with
    a :class:`~oxigram.types.ShippingQuery`, which the bot answers with the
    ways to ship there through :meth:`~oxigram.types.ShippingQuery.answer`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_shipping_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ShippingQueryHandler


        async def shipping(client, query):
            print(query.shipping_address.country_code)


        app.add_handler(ShippingQueryHandler(shipping))
        ```
    """
