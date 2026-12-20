"""`Client.send_recovery_code` — e-mail a 2FA recovery code."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def send_recovery_code(self: Client) -> str:
    """E-mail a recovery code for a forgotten two-step verification password.

    Telegram sends the code to the recovery e-mail address set with the
    password; pass it to :meth:`Client.recover_password`. Use it while signing
    in, after :meth:`Client.sign_in` raised
    :class:`~oxigram.errors.SessionPasswordNeeded`. User accounts only.

    Returns:
        The address the code went to, partly masked.

    Example:
        ```python
        pattern = await app.send_recovery_code()
        user = await app.recover_password(input(f"Code sent to {pattern}: "))
        ```
    """
    return await self._call(self._require_client().send_recovery_code)
