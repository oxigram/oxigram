"""`Client.send_invoice` — send an invoice."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup
from ._invoice import _invoice

if TYPE_CHECKING:
    from ...types import LabeledPrice, ReplyParameters, SuggestedPostParameters
    from .. import Client


async def send_invoice(
    self: Client,
    chat_id: int | str,
    title: str,
    description: str,
    payload: str | bytes,
    currency: str,
    prices: list[LabeledPrice],
    *,
    provider_token: str | None = None,
    max_tip_amount: int | None = None,
    suggested_tip_amounts: list[int] | None = None,
    start_parameter: str | None = None,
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
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
) -> Message:
    """Send an invoice, a message the user pays for with its Pay button.

    Bots only. An invoice in Telegram Stars has the currency ``"XTR"``, a
    single price and no ``provider_token``; any other currency needs the token
    of a payment provider connected with @BotFather. Users who pay send a
    :class:`~oxigram.types.PreCheckoutQuery` first (answer it with
    :meth:`Client.answer_pre_checkout_query`), then the bot gets a message
    with :attr:`~oxigram.types.Message.successful_payment`. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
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
        max_tip_amount: The largest tip the user may add, in the currency's
            smallest units (cents for USD, for example). Not for Telegram Stars.
        suggested_tip_amounts: Up to 4 tips to suggest, in the currency's
            smallest units, in increasing order and none above
            ``max_tip_amount``.
        start_parameter: A deep-linking parameter. Left out, forwarded copies of
            the invoice keep their Pay button, so anyone can pay the same invoice
            from them; given, they get a button that starts the bot with it
            instead.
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
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the message, instead of now. Telegram
            holds it in the chat's scheduled messages until then.
        protect_content: Keep the message from being forwarded or saved.
        reply_markup: An inline keyboard. Its first button must be a Pay
            button (an :class:`~oxigram.types.InlineKeyboardButton` with
            ``pay=True``); left out, the invoice gets just that button.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
        message_effect_id: The id of a message effect (an animation played
            when the message is shown), in private chats only.
        business_connection_id: The id of the business connection to send the message
            through, on behalf of the business account it connects; bots only. A
            business message's :attr:`~oxigram.types.Message.business_connection_id`
            names it.
        allow_paid_broadcast: Pay to send the message past the broadcast limit of 30
            messages a second, 0.1 Telegram Stars a message from the bot's balance; bots
            only.
        paid_message_star_count: The Telegram Stars to pay for sending the message, in a
            chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        direct_messages_topic_id: The topic of a channel's direct messages chat to send
            to, by the id of the user it is with
            (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's admins
            must name one there.
        suggested_post_parameters: Send the message as a post suggested to the channel,
            on these terms; in a channel's direct messages chat only.

    Returns:
        The sent message; its :attr:`~oxigram.types.Message.invoice` describes
        the invoice.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given.

    Example:
        ```python
        from oxigram.types import LabeledPrice

        # 50 Telegram Stars
        await app.send_invoice(
            chat_id,
            "Premium plan",
            "A month of premium features",
            payload="plan-premium-1m",
            currency="XTR",
            prices=[LabeledPrice("Premium plan", 50)],
        )
        ```
    """
    return await self._send(
        self._require_client().send_invoice,
        chat_id,
        _invoice(
            title,
            description,
            payload,
            currency,
            prices,
            provider_token=provider_token,
            max_tip_amount=max_tip_amount,
            suggested_tip_amounts=suggested_tip_amounts,
            start_parameter=start_parameter,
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
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            business_connection_id=business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            direct_messages_topic_id=direct_messages_topic_id,
            suggested_post_parameters=suggested_post_parameters,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
    )
