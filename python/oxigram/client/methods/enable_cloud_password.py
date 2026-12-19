"""`Client.enable_cloud_password` — turn on two-step verification."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import srp

if TYPE_CHECKING:
    from .. import Client


async def enable_cloud_password(
    self: Client, password: str, hint: str = "", email: str | None = None
) -> bool:
    """Turn on two-step verification with ``password`` (user accounts),
    with an optional ``hint`` and recovery ``email``.

    Raises:
        ValueError: a cloud password is already set.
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
