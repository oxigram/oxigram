"""`Client.remove_cloud_password` — turn off two-step verification."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import srp

if TYPE_CHECKING:
    from .. import Client


async def remove_cloud_password(self: Client, password: str) -> bool:
    """Turn off two-step verification (user accounts).

    Raises:
        ValueError: no cloud password is set.
        PasswordHashInvalid: ``password`` is wrong.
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
