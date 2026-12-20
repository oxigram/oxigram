"""`Client.set_business_account_gift_settings` — which gifts a business account takes."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import AcceptedGiftTypes
    from .. import Client


async def set_business_account_gift_settings(
    self: Client,
    business_connection_id: str,
    show_gift_button: bool,
    accepted_gift_types: AcceptedGiftTypes,
) -> bool:
    """Change which gifts a business account the bot manages accepts, and
    whether a gift button always shows in its chats.

    Needs the connection's ``can_change_gift_settings`` right. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        show_gift_button: Always show a button to send a gift to or from the
            account in the message field.
        accepted_gift_types: The kinds of gifts the account accepts.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import AcceptedGiftTypes

        await app.set_business_account_gift_settings(
            connection_id,
            show_gift_button=True,
            accepted_gift_types=AcceptedGiftTypes(
                unlimited_gifts=True,
                limited_gifts=True,
                unique_gifts=True,
                premium_subscription=True,
                gifts_from_channels=False,
            ),
        )
        ```
    """
    accepted = {
        "unlimited_gifts": accepted_gift_types.unlimited_gifts,
        "limited_gifts": accepted_gift_types.limited_gifts,
        "unique_gifts": accepted_gift_types.unique_gifts,
        "premium_subscription": accepted_gift_types.premium_subscription,
        "gifts_from_channels": accepted_gift_types.gifts_from_channels,
    }
    return bool(
        await self._call(
            self._require_client().set_business_account_gift_settings,
            business_connection_id,
            show_gift_button,
            accepted,
        )
    )
