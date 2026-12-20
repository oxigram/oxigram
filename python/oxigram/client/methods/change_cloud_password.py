"""`Client.change_cloud_password` — change the two-step password."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import srp

if TYPE_CHECKING:
    from .. import Client


async def change_cloud_password(
    self: Client, current_password: str, new_password: str, new_hint: str = ""
) -> bool:
    """Change the two-step verification password.

    User accounts only.

    Args:
        current_password: The password in use now.
        new_password: The password to use from now on.
        new_hint: A hint shown when the new password is asked for.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When the account has no password; use
            :meth:`Client.enable_cloud_password` instead.
        PasswordHashInvalid: When ``current_password`` is wrong (from
            :mod:`oxigram.errors`).

    Example:
        ```python
        await app.change_cloud_password("old password", "new password", new_hint="the new one")
        ```
    """
    from ... import raw

    current = await self.invoke(raw.functions.account.GetPassword())
    if not current.has_password:
        raise ValueError("There is no cloud password to change")
    algo, verifier = srp.new_password_settings(current.new_algo, new_password)
    await self.invoke(
        raw.functions.account.UpdatePasswordSettings(
            password=srp.check_password(current, current_password),
            new_settings=raw.types.account.PasswordInputSettings(
                new_algo=algo, new_password_hash=verifier, hint=new_hint
            ),
        )
    )
    return True
