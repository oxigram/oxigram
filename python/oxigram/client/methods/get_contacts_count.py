"""`Client.get_contacts_count` — how many contacts the account has."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_contacts_count(self: Client) -> int:
    """How many contacts the account has."""
    return len(await self.get_contacts())
