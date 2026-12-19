"""`Client.update_profile` — change the account's name and bio."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def update_profile(
    self: Client,
    first_name: str | None = None,
    last_name: str | None = None,
    bio: str | None = None,
) -> bool:
    """Change the account's first and last name and bio; arguments left out
    keep their value."""
    await self._call(self._require_client().update_profile, first_name, last_name, bio)
    return True
