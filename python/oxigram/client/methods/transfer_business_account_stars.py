"""`Client.transfer_business_account_stars` — move a business account's Stars to the bot."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def transfer_business_account_stars(
    self: Client, business_connection_id: str, star_count: int
) -> bool:
    """Move Telegram Stars from a business account the bot manages to the
    bot's own balance.

    Needs the connection's ``can_transfer_stars`` right. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        star_count: How many Stars to move, 1-10000.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.transfer_business_account_stars(connection_id, 100)
        ```
    """
    return bool(
        await self._call(
            self._require_client().transfer_business_account_stars,
            business_connection_id,
            star_count,
        )
    )
