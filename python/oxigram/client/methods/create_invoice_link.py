"""`Client.create_invoice_link` — make a link to an invoice."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._invoice import _invoice

if TYPE_CHECKING:
    from ...types import LabeledPrice
    from .. import Client


async def create_invoice_link(
    self: Client,
    title: str,
    description: str,
    payload: str | bytes,
    currency: str,
    prices: list[LabeledPrice],
    *,
    provider_token: str | None = None,
    subscription_period: int | None = None,
    max_tip_amount: int | None = None,
    suggested_tip_amounts: list[int] | None = None,
    provider_data: str | None = None,
    photo_url: str | None = None,
    photo_size: int | None = None,
    photo_width: int | None = None,
    photo_height: int | None = None,
    need_name: bool | None = None,
    need_phone_number: bool | None = None,
    need_email: bool | None = None,
    need_shipping_address: bool | None = None,
    send_phone_number_to_provider: bool | None = None,
    send_email_to_provider: bool | None = None,
    is_flexible: bool | None = None,
    business_connection_id: str | None = None,
) -> str:
    """Make a link to an invoice, which users open to pay it.

    Bots only. The link works like a message sent with
    :meth:`Client.send_invoice`: share it anywhere, or open it from a Web App.
    An invoice in Telegram Stars has the currency ``"XTR"``, a single price and
    no ``provider_token``; with a ``subscription_period`` it charges the price
    again every period. New in oxigram, past Pyrogram 2.0.106.

    Args:
        title: The product's name, 1 to 32 characters.
        description: The product's description, 1 to 255 characters.
        payload: Data of your own, 1 to 128 bytes, that the payment updates
            carry back to the bot; users never see it.
        currency: The three-letter ISO 4217 code of the currency, or ``"XTR"``
            for Telegram Stars.
        prices: The price, in portions such as the product, a tax or a
            discount. An invoice in Telegram Stars takes exactly one.
        provider_token: The payment provider's token, from @BotFather. Left
            out (or empty) for an invoice in Telegram Stars.
        subscription_period: Make the invoice a subscription, charged again
            every this many seconds; Telegram takes only 2592000 (30 days), and
            a price of at most 10000 Telegram Stars. Telegram Stars only.
        max_tip_amount: The largest tip the user may add, in the currency's
            smallest units (cents for USD, for example). Not for Telegram Stars.
        suggested_tip_amounts: Up to 4 tips to suggest, in the currency's
            smallest units, in increasing order and none above
            ``max_tip_amount``.
        provider_data: Data for the payment provider, as a JSON string.
        photo_url: The URL of a photo of the product.
        photo_size: The photo's size in bytes.
        photo_width: The photo's width in pixels.
        photo_height: The photo's height in pixels.
        need_name: Ask the user for their full name. Not for Telegram Stars.
        need_phone_number: Ask the user for their phone number. Not for
            Telegram Stars.
        need_email: Ask the user for their email address. Not for Telegram
            Stars.
        need_shipping_address: Ask the user for a shipping address. Not for
            Telegram Stars.
        send_phone_number_to_provider: Share the user's phone number with the
            payment provider. Not for Telegram Stars.
        send_email_to_provider: Share the user's email address with the payment
            provider. Not for Telegram Stars.
        is_flexible: The final price depends on the shipping address: the bot
            gets a :class:`~oxigram.types.ShippingQuery` to answer with
            :meth:`Client.answer_shipping_query`. Not for Telegram Stars.
        business_connection_id: The id of the business connection to make the
            link through, on behalf of the business account it connects, which
            then gets the payments. Subscriptions only.

    Returns:
        The link, ``https://t.me/$...``.

    Example:
        ```python
        from oxigram.types import LabeledPrice

        # 100 Telegram Stars every 30 days
        link = await app.create_invoice_link(
            "Club membership",
            "Monthly access to the club",
            payload="club-monthly",
            currency="XTR",
            prices=[LabeledPrice("Membership", 100)],
            subscription_period=2592000,
        )
        ```
    """
    return await self._call(
        self._require_client().create_invoice_link,
        _invoice(
            title,
            description,
            payload,
            currency,
            prices,
            provider_token=provider_token,
            subscription_period=subscription_period,
            max_tip_amount=max_tip_amount,
            suggested_tip_amounts=suggested_tip_amounts,
            provider_data=provider_data,
            photo_url=photo_url,
            photo_size=photo_size,
            photo_width=photo_width,
            photo_height=photo_height,
            need_name=need_name,
            need_phone_number=need_phone_number,
            need_email=need_email,
            need_shipping_address=need_shipping_address,
            send_phone_number_to_provider=send_phone_number_to_provider,
            send_email_to_provider=send_email_to_provider,
            is_flexible=is_flexible,
        ),
        business_connection_id,
    )
