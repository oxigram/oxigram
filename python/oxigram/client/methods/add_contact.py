"""`Client.add_contact` — add a user to the contacts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def add_contact(
    self: Client,
    user_id: int | str,
    first_name: str,
    last_name: str = "",
    phone_number: str = "",
    share_phone_number: bool = False,
) -> User:
    """Add a user to your contacts, or edit an existing contact.

    Args:
        user_id: The user to add: a numeric user id or a username (with or
            without ``@``).
        first_name: The first name to save the contact under.
        last_name: The last name to save the contact under.
        phone_number: The contact's phone number.
        share_phone_number: Let the user see your phone number, as an exception
            to your privacy settings.

    Returns:
        The user you added.

    Example:
        ```python
        await app.add_contact(user_id, "Ada", "Lovelace")

        # Also show them your phone number
        await app.add_contact("username", "Ada", share_phone_number=True)
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    payload = await self._call(
        self._require_client().add_contact,
        resolved,
        first_name,
        last_name,
        phone_number,
        share_phone_number,
    )
    return User._parse(self, payload) or User()
