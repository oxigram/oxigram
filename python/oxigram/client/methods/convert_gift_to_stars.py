"""`Client.convert_gift_to_stars` — trade a regular gift for Telegram Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def convert_gift_to_stars(
    self: Client, business_connection_id: str | None = None, owned_gift_id: str | None = None
) -> bool:
    """Convert a regular gift to Telegram Stars: one a business account the
    bot manages received, for the account, or (as a user account) one you
    or a channel you manage received.

    Through a connection, needs its ``can_convert_gifts_to_stars`` right. New
    in oxigram, past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it. ``None``,
            the default, for a user account's own gifts (pass
            ``owned_gift_id`` by keyword).
        owned_gift_id: The gift, as :attr:`~oxigram.types.OwnedGiftRegular.owned_gift_id`
            holds it (see :meth:`Client.get_business_account_gifts`, or
            :meth:`Client.get_chat_gifts` for a user account).

    Returns:
        ``True`` on success.

    Raises:
        TypeError: ``owned_gift_id`` is missing.

    Example:
        ```python
        await app.convert_gift_to_stars(connection_id, gift.owned_gift_id)

        # As a user account
        await app.convert_gift_to_stars(owned_gift_id=gift.owned_gift_id)
        ```
    """
    if owned_gift_id is None:
        raise TypeError("convert_gift_to_stars() needs owned_gift_id")
    return bool(
        await self._call(
            self._require_client().convert_gift_to_stars, business_connection_id, owned_gift_id
        )
    )
