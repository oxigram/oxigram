"""`Client.get_password_hint` — the hint of the pending 2FA password."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_password_hint(self: Client) -> str | None:
    """The hint of the pending 2FA password, if any."""
    return await self._call(self._require_client().get_password_hint)
