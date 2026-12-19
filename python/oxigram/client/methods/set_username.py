"""`Client.set_username` — set the account's username."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_username(self: Client, username: str | None) -> bool:
    """Set the account's username; ``None`` removes it."""
    await self._call(self._require_client().set_username, username or "")
    return True
