"""`Client.import_contacts` — import contacts by phone number."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def import_contacts(self: Client, contacts: list[Any]) -> Any:
    """Add contacts by phone number (``InputPhoneContact`` objects).
    Returns the raw ``contacts.ImportedContacts``, as Pyrogram does."""
    from ... import raw

    return await self.invoke(raw.functions.contacts.ImportContacts(contacts=contacts))
