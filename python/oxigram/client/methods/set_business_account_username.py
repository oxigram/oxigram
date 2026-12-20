"""`Client.set_business_account_username` — change a business account's username."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_business_account_username(
    self: Client, business_connection_id: str, username: str | None = None
) -> bool:
    """Change the username of a business account the bot manages.

    Needs the connection's ``can_edit_username`` right. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        username: The new username, 0-32 characters. ``None`` removes it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_business_account_username(connection_id, "ann_shop")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_business_account_username,
            business_connection_id,
            (username or "").lstrip("@"),
        )
    )
