"""`Client.check_password` — answer the 2FA password."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import errors
from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def check_password(self: Client, password: str) -> User:
    """Finish signing in with the account's two-step verification password.

    Call it after :meth:`Client.sign_in` raised
    :class:`~oxigram.errors.SessionPasswordNeeded`. User accounts only.
    :meth:`Client.get_password_hint` gives the password's hint to show.

    Args:
        password: The two-step verification password.

    Returns:
        The signed-in user.

    Raises:
        PasswordHashInvalid: When the password is wrong (from
            :mod:`oxigram.errors`).

    Example:
        ```python
        try:
            user = await app.sign_in(phone_number, sent.phone_code_hash, code)
        except SessionPasswordNeeded:
            hint = await app.get_password_hint()
            user = await app.check_password(input(f"Password ({hint}): "))
        ```
    """
    payload = await self._call(self._require_client().check_password, password)
    user = User._from_dict(payload)
    if user is None:
        raise errors.OxigramError("the native core returned an empty user")
    return user
