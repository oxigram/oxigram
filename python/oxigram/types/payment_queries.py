"""What a bot taking payments receives and answers (past Pyrogram
2.0.106): `PreCheckoutQuery` and `ShippingQuery` with the `ShippingOption`
and `LabeledPrice` answers, and `PaidMediaPurchased`."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .object import Object
from .payments import OrderInfo, ShippingAddress
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class LabeledPrice(Object):
    """One portion of a price, such as the product, a tax or a discount.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        label (str): What the portion is for.
        amount (int): The portion's price in the currency's smallest units
            (cents for USD, for example); negative for a discount.
    """

    def __init__(self, label: str, amount: int) -> None:
        self.label = label
        self.amount = amount

    def _to_native(self) -> dict[str, Any]:
        return {"label": self.label, "amount": self.amount}


class ShippingOption(Object):
    """A way to ship an order, offered in answer to a
    :class:`~oxigram.types.ShippingQuery`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The option's id, which the order's
            ``PreCheckoutQuery.shipping_option_id`` carries when the user picks
            it.
        title (str): The option's title.
        prices (list[LabeledPrice]): The option's price portions.
    """

    def __init__(self, id: str, title: str, prices: list[LabeledPrice]) -> None:
        self.id = id
        self.title = title
        self.prices = prices

    def _to_native(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "prices": [price._to_native() for price in self.prices],
        }


class _BotQuery(Update):
    """The client binding shared by the payment queries."""

    _client: Client | None = None

    @property
    def client(self) -> Client:
        """The client this query is bound to.

        Raises:
            ConnectionError: When the query was built by hand, not received.
        """
        if self._client is None:
            raise ConnectionError("this query is not bound to a client")
        return self._client


class PreCheckoutQuery(_BotQuery):
    """A user confirmed a payment; the bot must answer within 10 seconds
    whether it goes through (:meth:`answer`) before the user is charged.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The query's unique id.
        from_user (User): The user paying.
        currency (str): The three-letter ISO 4217 currency code, or ``XTR``
            for Telegram Stars.
        total_amount (int): The total price in the currency's smallest units
            (cents for USD, for example).
        invoice_payload (str): The bot's payload for the invoice.
        shipping_option_id (str): The id of the shipping option the user
            picked. ``None`` without one.
        order_info (OrderInfo): What the user filled in. ``None`` when the
            invoice asked for nothing.
    """

    def __init__(
        self,
        *,
        id: str,
        from_user: User | None,
        currency: str,
        total_amount: int,
        invoice_payload: str,
        shipping_option_id: str | None = None,
        order_info: OrderInfo | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.id = id
        self.from_user = from_user
        self.currency = currency
        self.total_amount = total_amount
        self.invoice_payload = invoice_payload
        self.shipping_option_id = shipping_option_id
        self.order_info = order_info

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> PreCheckoutQuery:
        return cls(
            id=data["id"],
            from_user=User._parse(client, data.get("from_user")),
            currency=data.get("currency") or "",
            total_amount=data.get("total_amount") or 0,
            invoice_payload=data.get("invoice_payload") or "",
            shipping_option_id=data.get("shipping_option_id"),
            order_info=OrderInfo._from_dict(data.get("order_info")),
            client=client,
        )

    async def answer(self, ok: bool, error_message: str | None = None) -> bool:
        """Let this payment go through, or refuse it.

        A shortcut for :meth:`Client.answer_pre_checkout_query` with
        ``pre_checkout_query_id`` filled in.

        Args:
            ok: ``True`` to go on with the payment, ``False`` to refuse it.
            error_message: Why the payment was refused, shown to the user;
                required when ``ok`` is ``False``.

        Returns:
            ``True`` on success.

        Example:
            ```python
            @app.on_pre_checkout_query()
            async def checkout(client, query):
                await query.answer(True)
            ```
        """
        return await self.client.answer_pre_checkout_query(
            pre_checkout_query_id=self.id, ok=ok, error_message=error_message
        )


class ShippingQuery(_BotQuery):
    """A user entered a shipping address for an invoice with a flexible
    price; the bot answers with the ways it can ship there
    (:meth:`answer`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The query's unique id.
        from_user (User): The user ordering.
        invoice_payload (str): The bot's payload for the invoice.
        shipping_address (ShippingAddress): Where to ship the order.
    """

    def __init__(
        self,
        *,
        id: str,
        from_user: User | None,
        invoice_payload: str,
        shipping_address: ShippingAddress | None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.id = id
        self.from_user = from_user
        self.invoice_payload = invoice_payload
        self.shipping_address = shipping_address

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ShippingQuery:
        return cls(
            id=data["id"],
            from_user=User._parse(client, data.get("from_user")),
            invoice_payload=data.get("invoice_payload") or "",
            shipping_address=ShippingAddress._from_dict(data.get("shipping_address")),
            client=client,
        )

    async def answer(
        self,
        ok: bool,
        shipping_options: list[ShippingOption] | None = None,
        error_message: str | None = None,
    ) -> bool:
        """Offer ways to ship to this address, or refuse it.

        A shortcut for :meth:`Client.answer_shipping_query` with
        ``shipping_query_id`` filled in.

        Args:
            ok: ``True`` when the order can be shipped there, ``False`` when it
                can't.
            shipping_options: The ways to ship the order; required when
                ``ok`` is ``True``.
            error_message: Why the order can't be shipped there, shown to the
                user; required when ``ok`` is ``False``.

        Returns:
            ``True`` on success.

        Example:
            ```python
            from oxigram.types import LabeledPrice, ShippingOption


            @app.on_shipping_query()
            async def shipping(client, query):
                await query.answer(
                    True, [ShippingOption("post", "Post", [LabeledPrice("Post", 500)])]
                )
            ```
        """
        return await self.client.answer_shipping_query(
            shipping_query_id=self.id,
            ok=ok,
            shipping_options=shipping_options,
            error_message=error_message,
        )


class PaidMediaPurchased(Update):
    """A user bought paid media the bot sent with a payload, outside
    channels.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        from_user (User): The user who bought the media.
        paid_media_payload (str): The bot's payload for the paid media.
    """

    def __init__(
        self,
        *,
        from_user: User | None,
        paid_media_payload: str,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.from_user = from_user
        self.paid_media_payload = paid_media_payload

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> PaidMediaPurchased:
        return cls(
            from_user=User._parse(client, data.get("from_user")),
            paid_media_payload=data.get("paid_media_payload") or "",
            client=client,
        )
