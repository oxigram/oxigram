"""`Client.edit_user_star_subscription` — cancel a user's subscription."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def edit_user_star_subscription(
    self: Client,
    user_id: int | str,
    telegram_payment_charge_id: str,
    is_canceled: bool,
) -> bool:
    """Cancel a user's subscription paid in Telegram Stars, or take the
    cancellation back.

    Bots only. A canceled subscription stays active until the end of the period
    already paid for, and isn't charged again. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        user_id: The subscribed user: a numeric user id or a username (with or
            without ``@``).
        telegram_payment_charge_id: The id of the subscription's payment, as
            :attr:`~oxigram.types.SuccessfulPayment.telegram_payment_charge_id`
            holds it.
        is_canceled: ``True`` to cancel the subscription; ``False`` to let it
            renew again, when the bot canceled it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        payment = message.successful_payment
        await app.edit_user_star_subscription(
            message.from_user.id, payment.telegram_payment_charge_id, is_canceled=True
        )
        ```
    """
    return await self._call(
        self._require_client().edit_user_star_subscription,
        await self._resolve_chat_id(user_id),
        telegram_payment_charge_id,
        is_canceled,
    )
