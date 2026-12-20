"""`Client.get_contacts_count` — how many contacts the account has."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_contacts_count(self: Client) -> int:
    """Count your contacts.

    This fetches the whole contact list, as :meth:`Client.get_contacts` does,
    and counts it.

    Returns:
        How many contacts you have.

    Example:
        ```python
        count = await app.get_contacts_count()
        print(f"You have {count} contacts")
        ```
    """
    return len(await self.get_contacts())
