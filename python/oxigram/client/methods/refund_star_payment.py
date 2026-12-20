"""`Client.refund_star_payment` — refund a payment in Telegram Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def refund_star_payment(
    self: Client,
    user_id: int | str,
    telegram_payment_charge_id: str,
) -> bool:
    """Give a user back the Telegram Stars they paid the bot.

    Bots only. The user gets a message with
    :attr:`~oxigram.types.Message.refunded_payment`. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        user_id: The user who paid: a numeric user id or a username (with or
            without ``@``).
        telegram_payment_charge_id: The payment's id, as
            :attr:`~oxigram.types.SuccessfulPayment.telegram_payment_charge_id`
            holds it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        payment = message.successful_payment
        await app.refund_star_payment(message.from_user.id, payment.telegram_payment_charge_id)
        ```
    """
    await self._call(
        self._require_client().refund_star_payment,
        await self._resolve_chat_id(user_id),
        telegram_payment_charge_id,
    )
    return True
