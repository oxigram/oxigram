"""`Client.set_username` — set the account's username."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_username(self: Client, username: str | None) -> bool:
    """Set or remove your account's username.

    Args:
        username: The new username, without ``@``. ``None`` (or an empty
            string) removes the current one.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_username("new_username")

        # Remove it
        await app.set_username(None)
        ```
    """
    await self._call(self._require_client().set_username, username or "")
    return True
