"""`Client.get_password_hint` — the hint of the pending 2FA password."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_password_hint(self: Client) -> str | None:
    """Get the hint of the account's two-step verification password.

    Useful while signing in, after :meth:`Client.sign_in` raised
    :class:`~oxigram.errors.SessionPasswordNeeded`, to remind the user of the
    password :meth:`Client.check_password` needs. User accounts only.

    Returns:
        The hint, or ``None`` if the password has none.

    Example:
        ```python
        hint = await app.get_password_hint()
        ```
    """
    return await self._call(self._require_client().get_password_hint)
