"""`Client.remove_cloud_password` — turn off two-step verification."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import srp

if TYPE_CHECKING:
    from .. import Client


async def remove_cloud_password(self: Client, password: str) -> bool:
    """Turn off two-step verification.

    Signing in then needs only the login code. User accounts only.

    Args:
        password: The password in use now.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When the account has no password.
        PasswordHashInvalid: When ``password`` is wrong (from
            :mod:`oxigram.errors`).

    Example:
        ```python
        await app.remove_cloud_password("password")
        ```
    """
    from ... import raw

    current = await self.invoke(raw.functions.account.GetPassword())
    if not current.has_password:
        raise ValueError("There is no cloud password to remove")
    await self.invoke(
        raw.functions.account.UpdatePasswordSettings(
            password=srp.check_password(current, password),
            new_settings=raw.types.account.PasswordInputSettings(
                new_algo=raw.types.PasswordKdfAlgoUnknown(), new_password_hash=b"", hint=""
            ),
        )
    )
    return True
