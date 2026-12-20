"""`Client.enable_cloud_password` — turn on two-step verification."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import srp

if TYPE_CHECKING:
    from .. import Client


async def enable_cloud_password(
    self: Client, password: str, hint: str = "", email: str | None = None
) -> bool:
    """Turn on two-step verification with a new password.

    From then on, signing in to the account asks for this password after the
    login code. User accounts only.

    Args:
        password: The new password.
        hint: A hint shown when the password is asked for.
        email: A recovery e-mail address, to reset the password if it's
            forgotten.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When the account already has a password; use
            :meth:`Client.change_cloud_password` instead.

    Example:
        ```python
        await app.enable_cloud_password("password", hint="the usual", email="me@example.com")
        ```
    """
    from ... import raw

    current = await self.invoke(raw.functions.account.GetPassword())
    if current.has_password:
        raise ValueError("There is already a cloud password enabled")
    algo, verifier = srp.new_password_settings(current.new_algo, password)
    await self.invoke(
        raw.functions.account.UpdatePasswordSettings(
            password=raw.types.InputCheckPasswordEmpty(),
            new_settings=raw.types.account.PasswordInputSettings(
                new_algo=algo, new_password_hash=verifier, hint=hint, email=email
            ),
        )
    )
    return True
