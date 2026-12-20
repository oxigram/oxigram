"""`Client.sign_in` — submit the login code."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ... import errors
from ...types import TermsOfService, User

if TYPE_CHECKING:
    from .. import Client


async def sign_in(
    self: Client,
    phone_number: str,
    phone_code_hash: str,
    phone_code: str,
) -> User | TermsOfService | bool:
    """Sign in to a user account with the login code.

    The second step after :meth:`Client.send_code`. If the account has
    two-step verification, this raises
    :class:`~oxigram.errors.SessionPasswordNeeded`: continue with
    :meth:`Client.check_password`. If no account uses the phone number yet,
    this returns the terms of service to accept instead: register with
    :meth:`Client.sign_up` (or sign up in an official Telegram app first).

    Args:
        phone_number: The phone number the code was sent to. Spaces and ``+``
            are ignored.
        phone_code_hash: The ``phone_code_hash`` from :meth:`Client.send_code`.
        phone_code: The login code the user received.

    Returns:
        The signed-in user. For a phone number with no account yet, the
        :class:`~oxigram.types.TermsOfService` a new account must accept, or
        ``False`` when Telegram sent none.

    Raises:
        SessionPasswordNeeded: When the account has two-step verification
            (from :mod:`oxigram.errors`).

    Example:
        ```python
        from oxigram.errors import SessionPasswordNeeded

        sent = await app.send_code(phone_number)
        try:
            user = await app.sign_in(phone_number, sent.phone_code_hash, input("Code: "))
        except SessionPasswordNeeded:
            user = await app.check_password(input("Password: "))
        ```
    """
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    data = await self._call(
        self._require_client().sign_in_user,
        phone_number,
        phone_code_hash,
        phone_code,
    )
    status = data.get("status")
    if status == "signed_in":
        user = User._from_dict(data.get("user"))
        assert user is not None
        return user
    if status == "sign_up_required":
        terms = data.get("terms")
        if not terms:
            return False
        parsed = TermsOfService._from_dict(terms)
        assert parsed is not None
        return parsed
    raise errors.OxigramError(f"unexpected sign-in status {status!r}")
