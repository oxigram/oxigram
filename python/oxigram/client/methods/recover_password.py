"""`Client.recover_password` — sign in with a 2FA recovery code."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def recover_password(self: Client, recovery_code: str) -> User:
    """Finish signing in with a password recovery code.

    Use the code :meth:`Client.send_recovery_code` e-mailed, instead of the
    forgotten password. This turns two-step verification off for the account.
    User accounts only.

    Args:
        recovery_code: The code from the recovery e-mail.

    Returns:
        The signed-in user.

    Example:
        ```python
        pattern = await app.send_recovery_code()
        user = await app.recover_password(input(f"Code sent to {pattern}: "))
        ```
    """
    payload = await self._call(self._require_client().recover_password, recovery_code)
    return User._parse(self, payload) or User()
