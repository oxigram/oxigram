"""`Client.import_contacts` — import contacts by phone number."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def import_contacts(self: Client, contacts: list[Any]) -> Any:
    """Add contacts to your account by phone number.

    Args:
        contacts: The contacts to add, each an
            :class:`~oxigram.types.InputPhoneContact` with a phone number and a
            name.

    Returns:
        Telegram's raw ``contacts.ImportedContacts`` reply, as Pyrogram returns
        it: the contacts that were imported, and the users they belong to.

    Example:
        ```python
        from oxigram.types import InputPhoneContact

        await app.import_contacts(
            [
                InputPhoneContact("+15550100", "Ada"),
                InputPhoneContact("+15550101", "Alan", "Turing"),
            ]
        )
        ```
    """
    from ... import raw

    return await self.invoke(raw.functions.contacts.ImportContacts(contacts=contacts))
