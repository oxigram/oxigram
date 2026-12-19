"""`Client.send_recovery_code` — e-mail a 2FA recovery code."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def send_recovery_code(self: Client) -> str:
    """E-mail a two-step verification recovery code to the account's
    recovery address; returns that address's pattern."""
    return await self._call(self._require_client().send_recovery_code)
