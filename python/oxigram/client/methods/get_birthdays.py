"""`Client.get_birthdays` — contacts with a birthday today or soon."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import CloseBirthdayUser

if TYPE_CHECKING:
    from .. import Client


async def get_birthdays(self: Client) -> list[CloseBirthdayUser]:
    """Get your contacts whose birthday is today or in the next few days.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The contacts, each with their date of birth.

    Example:
        ```python
        for contact in await app.get_birthdays():
            print(contact.user.first_name, contact.birthdate.day, contact.birthdate.month)
        ```
    """
    payload = await self._call(self._require_client().get_birthdays)
    return [CloseBirthdayUser._parse(self, data) for data in payload]
