"""Contact message media.

Pyrogram's ``Contact`` — built from the native schema dicts, the fields
Pyrogram's ``Contact._parse`` sets.
"""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict
from .object import Object


class Contact(FromDict):
    """A phone contact.

    Parameters:
        phone_number (``str``):
            Contact's phone number.

        first_name (``str``):
            Contact's first name.

        last_name (``str``, *optional*):
            Contact's last name.

        user_id (``int``, *optional*):
            Contact's user identifier in Telegram.

        vcard (``str``, *optional*):
            Additional data about the contact in the form of a vCard.
    """

    def __init__(
        self,
        *,
        phone_number: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        user_id: int | None = None,
        vcard: str | None = None,
        **_extra: Any,
    ) -> None:
        self.phone_number = phone_number
        self.first_name = first_name
        self.last_name = last_name
        self.user_id = user_id
        self.vcard = vcard

    def json(self) -> dict[str, Any]:
        return {
            "phone_number": self.phone_number,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "user_id": self.user_id,
            "vcard": self.vcard,
        }

    def __repr__(self) -> str:
        return f"Contact(phone_number={self.phone_number!r}, first_name={self.first_name!r})"


__all__ = ["Contact"]


class InputPhoneContact(Object):
    """A phone contact for :meth:`Client.import_contacts`. Like Pyrogram's,
    constructing one gives the raw ``InputPhoneContact`` it describes."""

    def __new__(cls, phone: str, first_name: str, last_name: str = "") -> Any:  # type: ignore[misc]
        from .. import raw
        from ..client.base import random_id

        return raw.types.InputPhoneContact(
            client_id=random_id(),
            phone="+" + phone.strip("+"),
            first_name=first_name,
            last_name=last_name,
        )
