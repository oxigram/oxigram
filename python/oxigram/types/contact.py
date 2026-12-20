"""Contact message media, and the contacts `Client.import_contacts` takes."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict
from .object import Object


class Contact(FromDict):
    """A phone contact shared in a message (``Message.contact``).

    Attributes:
        phone_number (str): The contact's phone number.
        first_name (str): The contact's first name.
        last_name (str): The contact's last name. ``None`` when it is empty.
        user_id (int): The contact's Telegram user id, when the number
            belongs to a Telegram account. ``None`` otherwise.
        vcard (str): Extra details about the contact, as a vCard. ``None``
            when there are none.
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
        """This contact as a plain dict.

        Returns:
            A dict with every attribute.
        """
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
    """A phone contact to add with :meth:`Client.import_contacts`.

    Like Pyrogram's, constructing one gives the raw
    ``raw.types.InputPhoneContact`` it describes, with a random
    ``client_id``, rather than an instance of this class.

    It takes ``phone``, the contact's phone number (with or without a
    leading ``+``), then ``first_name`` and, optionally, ``last_name``.

    Example:
        ```python
        from oxigram.types import InputPhoneContact

        await app.import_contacts([InputPhoneContact("+15551234567", "Alice")])
        ```
    """

    def __new__(cls, phone: str, first_name: str, last_name: str = "") -> Any:  # type: ignore[misc]
        from .. import raw
        from ..client.base import random_id

        return raw.types.InputPhoneContact(
            client_id=random_id(),
            phone="+" + phone.strip("+"),
            first_name=first_name,
            last_name=last_name,
        )
