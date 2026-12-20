"""`Client.answer_shipping_query` — offer ways to ship an order."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import ShippingOption
    from .. import Client


async def answer_shipping_query(
    self: Client,
    shipping_query_id: str,
    ok: bool,
    shipping_options: list[ShippingOption] | None = None,
    error_message: str | None = None,
) -> bool:
    """Answer a shipping query with the ways to ship an order, or refuse it.

    For bots, for invoices with a flexible price, which send a
    :class:`~oxigram.types.ShippingQuery` once the user enters an address.
    :meth:`ShippingQuery.answer <oxigram.types.ShippingQuery.answer>` is a
    shortcut for this method. New in oxigram (not in Pyrogram 2.0.106).

    Args:
        shipping_query_id: The id of the query to answer, from
            :attr:`~oxigram.types.ShippingQuery.id`.
        ok: ``True`` when the order can be shipped to the address, ``False``
            when it can't.
        shipping_options: The ways to ship the order, as
            :class:`~oxigram.types.ShippingOption`; required when ``ok`` is
            ``True``.
        error_message: Why the order can't be shipped there, shown to the
            user; required when ``ok`` is ``False``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import LabeledPrice, ShippingOption


        @app.on_shipping_query()
        async def shipping(client, query):
            options = [
                ShippingOption("post", "Post", [LabeledPrice("Post", 500)]),
                ShippingOption("courier", "Courier", [LabeledPrice("Courier", 1500)]),
            ]
            await client.answer_shipping_query(query.id, True, options)
        ```
    """
    return await self._call(
        self._require_client().answer_shipping_query,
        int(shipping_query_id),
        ok,
        [option._to_native() for option in shipping_options]
        if shipping_options is not None
        else None,
        error_message,
    )
