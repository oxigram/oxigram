"""`Client.upgrade_gift` — upgrade a regular gift to a unique one."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def upgrade_gift(
    self: Client,
    business_connection_id: str | None = None,
    owned_gift_id: str | None = None,
    keep_original_details: bool = False,
    star_count: int | None = None,
) -> bool:
    """Upgrade a regular gift to a unique one: one a business account the bot
    manages owns, or (as a user account) one you or a channel you manage
    own.

    Through a connection, needs its ``can_transfer_and_upgrade_gifts`` right,
    and ``can_transfer_stars`` too when the upgrade is paid. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it. ``None``,
            the default, for a user account's own gifts (pass
            ``owned_gift_id`` by keyword).
        owned_gift_id: The gift, as :attr:`~oxigram.types.OwnedGiftRegular.owned_gift_id`
            holds it (see :meth:`Client.get_business_account_gifts`, or
            :meth:`Client.get_chat_gifts` for a user account).
        keep_original_details: Keep the gift's text, sender and receiver on
            the unique gift.
        star_count: How many Telegram Stars to pay for the upgrade from the
            paying account's balance: the gift's
            :attr:`~oxigram.types.Gift.upgrade_star_count`. Leave it out (or
            pass 0) when the upgrade was prepaid
            (:attr:`~oxigram.types.OwnedGiftRegular.prepaid_upgrade_star_count`).
            A higher price is refused.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: ``owned_gift_id`` is missing.

    Example:
        ```python
        await app.upgrade_gift(
            connection_id, gift.owned_gift_id, star_count=gift.gift.upgrade_star_count
        )

        # As a user account
        await app.upgrade_gift(owned_gift_id=gift.owned_gift_id)
        ```
    """
    if owned_gift_id is None:
        raise TypeError("upgrade_gift() needs owned_gift_id")
    return bool(
        await self._call(
            self._require_client().upgrade_gift,
            business_connection_id,
            owned_gift_id,
            keep_original_details,
            star_count,
        )
    )
