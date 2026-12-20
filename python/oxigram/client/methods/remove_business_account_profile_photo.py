"""`Client.remove_business_account_profile_photo` — remove a business account's photo."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def remove_business_account_profile_photo(
    self: Client, business_connection_id: str, is_public: bool = False
) -> bool:
    """Remove the current profile photo of a business account the bot
    manages; the previous one, if any, becomes the current.

    Needs the connection's ``can_edit_profile_photo`` right. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        is_public: Remove the public photo instead, the one shown to those
            the account's privacy settings hide the main photo from.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.remove_business_account_profile_photo(connection_id)
        ```
    """
    return bool(
        await self._call(
            self._require_client().remove_business_account_profile_photo,
            business_connection_id,
            is_public,
        )
    )
