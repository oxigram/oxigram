"""`Client.set_business_account_bio` — change a business account's bio."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_business_account_bio(
    self: Client, business_connection_id: str, bio: str | None = None
) -> bool:
    """Change the bio of a business account the bot manages.

    Needs the connection's ``can_edit_bio`` right. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        bio: The new bio, 0-140 characters. ``None`` removes it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_business_account_bio(connection_id, "Open 9 to 5")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_business_account_bio, business_connection_id, bio or ""
        )
    )
