"""`Client.edit_star_subscription` — cancel or renew a Stars subscription."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def edit_star_subscription(self: Client, subscription_id: str, is_canceled: bool) -> bool:
    """Cancel one of your Telegram Stars subscriptions, or renew a canceled one.

    A canceled subscription runs until its current period ends; renewing it
    before then keeps it going. User accounts only (bots cancel their users'
    subscriptions with :meth:`Client.edit_user_star_subscription`). New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        subscription_id: The subscription, as
            :attr:`~oxigram.types.StarSubscription.id` holds it (see
            :meth:`Client.get_star_subscriptions`).
        is_canceled: ``True`` to cancel it, ``False`` to renew it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        async for subscription in app.get_star_subscriptions():
            await app.edit_star_subscription(subscription.id, is_canceled=True)
        ```
    """
    return bool(
        await self._call(
            self._require_client().edit_star_subscription, subscription_id, is_canceled
        )
    )
