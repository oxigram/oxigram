"""`Client.sign_up` — register a new account."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def sign_up(
    self: Client,
    phone_number: str,
    phone_code_hash: str,
    first_name: str,
    last_name: str = "",
) -> User:
    """Register a new user account for a phone number.

    Use it when :meth:`Client.sign_in` reported that no account uses the
    phone number yet, then accept the terms it returned with
    :meth:`Client.accept_terms_of_service`.

    Args:
        phone_number: The phone number the code was sent to. Spaces and ``+``
            are ignored.
        phone_code_hash: The ``phone_code_hash`` from :meth:`Client.send_code`.
        first_name: The new account's first name.
        last_name: The new account's last name, if any.

    Returns:
        The new account's user.

    Example:
        ```python
        from oxigram.types import User

        result = await app.sign_in(phone_number, sent.phone_code_hash, code)
        if not isinstance(result, User):
            user = await app.sign_up(phone_number, sent.phone_code_hash, "Alice")
            if result:
                await app.accept_terms_of_service(result.id)
        ```
    """
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    payload = await self._call(
        self._require_client().sign_up, phone_number, phone_code_hash, first_name, last_name
    )
    return User._parse(self, payload) or User()
