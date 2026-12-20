from __future__ import annotations

from .handler import Handler


class PurchasedPaidMediaHandler(Handler):
    """A handler for users buying paid media the bot sent with a payload.

    The callback is called as ``async def callback(client, purchase)`` with
    a :class:`~oxigram.types.PaidMediaPurchased` naming the buyer and the
    payload.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_purchased_paid_media`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import PurchasedPaidMediaHandler


        async def purchased(client, purchase):
            print(purchase.paid_media_payload)


        app.add_handler(PurchasedPaidMediaHandler(purchased))
        ```
    """
