"""`Client.transfer_gift` — give a unique gift away."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def transfer_gift(
    self: Client,
    business_connection_id: str | None = None,
    owned_gift_id: str | None = None,
    new_owner_chat_id: int | str | None = None,
    star_count: int | None = None,
) -> bool:
    """Transfer a unique gift to another owner: one a business account the bot
    manages owns, or (as a user account) one you or a channel you manage
    own.

    Through a connection, needs its ``can_transfer_and_upgrade_gifts`` right,
    and ``can_transfer_stars`` too when the transfer is paid. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it. ``None``,
            the default, for a user account's own gifts (pass the others by
            keyword).
        owned_gift_id: The unique gift, as
            :attr:`~oxigram.types.OwnedGiftUnique.owned_gift_id` holds it (see
            :meth:`Client.get_business_account_gifts`, or
            :meth:`Client.get_chat_gifts` for a user account).
        new_owner_chat_id: The chat that gets the gift: a numeric chat id or a
            username (with or without ``@``). It must have been active in the
            last 24 hours.
        star_count: How many Telegram Stars to pay for the transfer from the
            account's balance: the gift's
            :attr:`~oxigram.types.OwnedGiftUnique.transfer_star_count`. Leave
            it out for a free transfer. A higher price is refused.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: ``owned_gift_id`` or ``new_owner_chat_id`` is missing.

    Example:
        ```python
        await app.transfer_gift(
            connection_id, gift.owned_gift_id, user_id, star_count=gift.transfer_star_count
        )

        # As a user account
        await app.transfer_gift(owned_gift_id=gift.owned_gift_id, new_owner_chat_id="durov")
        ```
    """
    if owned_gift_id is None or new_owner_chat_id is None:
        raise TypeError("transfer_gift() needs owned_gift_id and new_owner_chat_id")
    return bool(
        await self._call(
            self._require_client().transfer_gift,
            business_connection_id,
            owned_gift_id,
            await self._resolve_chat_id(new_owner_chat_id),
            star_count,
        )
    )
