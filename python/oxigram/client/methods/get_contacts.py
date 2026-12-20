"""`Client.get_contacts` — the account's contacts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def get_contacts(self: Client) -> list[User]:
    """Get your contacts.

    Returns:
        The users in your contact list.

    Example:
        ```python
        contacts = await app.get_contacts()
        for user in contacts:
            print(user.id, user.first_name, user.phone_number)
        ```
    """
    payload = await self._call(self._require_client().get_contacts)
    return [user for data in payload if (user := User._parse(self, data))]
