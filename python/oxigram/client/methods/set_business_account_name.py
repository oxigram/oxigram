"""`Client.set_business_account_name` — rename a business account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_business_account_name(
    self: Client, business_connection_id: str, first_name: str, last_name: str | None = None
) -> bool:
    """Change the first and last name of a business account the bot manages.

    Needs the connection's ``can_edit_name`` right. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        first_name: The new first name, 1-64 characters.
        last_name: The new last name, 0-64 characters. ``None`` removes it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_business_account_name(connection_id, "Ann", "Example")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_business_account_name,
            business_connection_id,
            first_name,
            last_name or "",
        )
    )
