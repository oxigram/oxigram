"""`Client.recover_password` — sign in with a 2FA recovery code."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def recover_password(self: Client, recovery_code: str) -> User:
    """Sign in with the recovery code :meth:`send_recovery_code` e-mailed,
    which turns two-step verification off."""
    payload = await self._call(self._require_client().recover_password, recovery_code)
    return User._parse(self, json.loads(payload)) or User()
